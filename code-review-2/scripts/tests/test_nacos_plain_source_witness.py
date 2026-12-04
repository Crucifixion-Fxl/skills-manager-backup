"""Synthetic thirteen-body/Git oracles; no private source bodies or network API."""

import copy
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import urllib.parse
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
HELPER = SCRIPTS / "nacos_plain_source_witness.cjs"
NODE = shutil.which("node")
_spec = importlib.util.spec_from_file_location(
    "plain_shared_transport_oracles", SCRIPTS / "tests/test_nacos_archive_witness.py"
)
_archive = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_archive)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def git_oid(kind, value):
    return (
        subprocess.run(
            ["git", "hash-object", "-t", kind, "--stdin"],
            input=value,
            capture_output=True,
            check=True,
            env={"PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1"},
        )
        .stdout.decode()
        .strip()
    )


def git_tree(records, prefix):
    """Git mktree is an independent canonical ordering and encoding oracle."""
    root = {}
    for record in records:
        if not record["path"].startswith(prefix + "/"):
            continue
        parts = record["path"][len(prefix) + 1 :].split("/")
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = record["oid"]
    with tempfile.TemporaryDirectory() as temp:
        subprocess.run(["git", "init", "--object-format=sha1", "-q", temp], check=True)

        def encode(node):
            lines = []
            for name, value in node.items():
                if isinstance(value, dict):
                    lines.append(f"040000 tree {encode(value)}\t{name}\n")
                else:
                    lines.append(f"100644 blob {value}\t{name}\n")
            return subprocess.run(
                ["git", "mktree", "--missing"],
                cwd=temp,
                input="".join(lines),
                capture_output=True,
                check=True,
                text=True,
                env={"PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1"},
            ).stdout.strip()

        return encode(root)


@unittest.skipUnless(NODE and shutil.which("git"), "requires Node and Git")
class PlainSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Git checkouts may be writable by the job group. Model the protected
        # installed bundle without changing the checkout or the runtime guard.
        temporary = tempfile.TemporaryDirectory(prefix="plain-witness-tests-")
        cls.addClassCleanup(temporary.cleanup)
        cls.bundle = Path(temporary.name).resolve()
        cls.bundle.chmod(0o700)
        for name in [HELPER.name, "nacos_archive_witness.cjs"]:
            target = cls.bundle / name
            target.write_bytes((SCRIPTS / name).read_bytes())
            target.chmod(0o600)
        cls.helper = cls.bundle / HELPER.name

    def node(self, action, payload=None, prelude=""):
        code = (
            prelude
            + "\nconst w=require(process.argv[1]); const p=JSON.parse(require('node:fs').readFileSync(0,'utf8'));\n"
        )
        code += (
            "try {const v=(()=>{"
            + action
            + "})();console.log(JSON.stringify({ok:true,value:v}));}catch(e){console.log(JSON.stringify({ok:false,reason:e.reason||e.message}));}"
        )
        result = subprocess.run(
            [NODE, "-e", code, str(self.helper)],
            input=json.dumps(payload or {}),
            capture_output=True,
            text=True,
            timeout=15,
            env={"PATH": os.environ["PATH"]},
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(result.stderr, result.stderr)
        return json.loads(result.stdout)

    def synthetic(self):
        pins = self.node("return w.PLAIN_PINS;")["value"]
        records = self.node("return w.SCOPE_RECORDS;")["value"]
        bodies = {}
        for index, (name, pin) in enumerate(pins.items()):
            body = f"synthetic-value: {index}\n".encode()
            bodies[name] = body.decode()
            pin.update(oid=git_oid("blob", body), size=len(body), sha256=digest(body))
        for index, record in enumerate(records):
            record["oid"] = (
                pins[record["path"]]["oid"]
                if record["path"] in pins
                else git_oid("blob", f"opaque-public-metadata-{index}".encode())
            )
        prefixes = self.node("return Object.keys(w.SCOPES);")["value"]
        scopes = {prefix: git_tree(records, prefix) for prefix in prefixes}
        return {"pins": pins, "records": records, "bodies": bodies, "scopes": scopes}

    def reconstruct(self, payload):
        return self.node(
            "const bodies=new Map(Object.entries(p.bodies).map(([k,v])=>[k,Buffer.from(v)]));"
            "return w.reconstruct(bodies,new w.Budget(),p.pins,p.records,p.scopes);",
            payload,
        )

    def test_fixed_13_contract_matches_accepted_private_scope(self):
        value = self.node(
            "return {pins:w.PLAIN_PINS,records:w.SCOPE_RECORDS,trees:w.TREE_CHAIN,scopes:w.SCOPES};"
        )["value"]
        artifact = json.loads(
            (
                SCRIPTS.parents[3]
                / "docs/requirements/7/plain-source-requirements.json"
            ).read_text()
        )
        expected = {}
        for text in artifact["content"]["scope"]:
            match = re.fullmatch(
                r"固定对象\d+：源路径 (.+)；Root路径 (.+)；mode=100644、type=blob、OID=([a-f0-9]{40})、字节数=(\d+)、SHA256=([a-f0-9]{64})。",
                text,
            )
            if match:
                source, root, oid, size, sha = match.groups()
                expected[source] = {
                    "root_path": root,
                    "oid": oid,
                    "size": int(size),
                    "sha256": sha,
                }
        self.assertEqual(value["pins"], expected)
        self.assertEqual(len(expected), 13)
        self.assertEqual(sum(pin["size"] for pin in expected.values()), 24551)
        self.assertEqual(len(value["records"]), 19)
        self.assertEqual(len(value["trees"]), 7)
        self.assertEqual(len({row[0] for row in value["trees"]}), 7)
        self.assertEqual(len(value["trees"][0][2]), 2)
        self.assertEqual(len(value["trees"][4][2]), 2)

    def test_dependency_and_archive_template_remain_exact(self):
        self.assertEqual(
            digest((SCRIPTS / "nacos_archive_witness.cjs").read_bytes()),
            "ceb1789d4139db0b3f19ed8c16adb34794aa768c8c2e41a278245dce0ff7a4ad",
        )
        self.assertEqual(
            digest((SCRIPTS / "verify_nacos_runner_archive.ts").read_bytes()),
            "acda2e0aad983af77fd10aea6e59ef3d168f454491463c38fbb522ea1bd21059",
        )

    def test_all_thirteen_synthetic_bodies_match_real_git_forest(self):
        payload = self.synthetic()
        result = self.reconstruct(payload)
        self.assertTrue(result["ok"], result)
        value = result["value"]
        self.assertEqual(len(value["objects"]), 13)
        self.assertEqual(
            {row["path"]: row["oid"] for row in value["scopes"]}, payload["scopes"]
        )
        for row in value["objects"]:
            self.assertEqual(
                row["root_blob_oid"], payload["pins"][row["source_path"]]["oid"]
            )
            self.assertEqual(row["mode"], "100644")

    def test_every_body_mutation_and_missing_or_extra_input_is_rejected(self):
        payload = self.synthetic()
        for name in payload["bodies"]:
            changed = copy.deepcopy(payload)
            changed["bodies"][name] += "changed"
            with self.subTest(path=name):
                self.assertFalse(self.reconstruct(changed)["ok"])
        for extra in (False, True):
            changed = copy.deepcopy(payload)
            if extra:
                changed["bodies"]["outside/body"] = "not authorised"
            else:
                del changed["bodies"][next(iter(changed["bodies"]))]
            self.assertFalse(self.reconstruct(changed)["ok"])

    def test_metadata_only_records_cannot_be_mutated_to_bypass_merkle(self):
        payload = self.synthetic()
        for index, record in enumerate(payload["records"]):
            if record["path"] in payload["pins"]:
                continue
            changed = copy.deepcopy(payload)
            changed["records"][index]["oid"] = "a" * 40
            with self.subTest(path=record["path"]):
                self.assertFalse(self.reconstruct(changed)["ok"])

    def test_duplicate_mode_traversal_and_tree_file_conflict_are_rejected(self):
        payload = self.synthetic()
        for kind in ["duplicate", "symlink", "traversal", "file-directory"]:
            changed = copy.deepcopy(payload)
            if kind == "duplicate":
                changed["records"].append(changed["records"][0])
            elif kind == "symlink":
                changed["records"][0]["mode"] = "120000"
            elif kind == "traversal":
                changed["records"][0]["path"] = "cicd/apps/gitlab-runner/../escape"
            else:
                changed["records"].append(
                    {
                        "path": "cicd/apps/gitlab-runner/templates",
                        "mode": "100644",
                        "oid": "a" * 40,
                    }
                )
            with self.subTest(kind=kind):
                self.assertFalse(self.reconstruct(changed)["ok"])

    def make_data(self, base, payload):
        data = Path(base).resolve() / "review-data"
        (data / "diffs").mkdir(parents=True)
        files = []
        for index, (source, pin) in enumerate(payload["pins"].items(), 1):
            name = pin["root_path"]
            body = payload["bodies"][source]
            lines = body.splitlines()
            raw = (
                f"@@ -0,0 +1,{len(lines)} @@\n"
                + "".join("+" + line + "\n" for line in lines)
            ).encode()
            safe = re.sub(r"[^a-zA-Z0-9._-]", "_", name.replace("/", "-"))
            file = {
                "id": index,
                "path": name,
                "old_path": name,
                "status": "new",
                "content_status": "available",
                "truncated": False,
                "diff_file": f"diffs/{index:06d}-{safe}.diff",
                "diff_bytes": len(raw),
                "diff_sha256": digest(raw),
            }
            (data / file["diff_file"]).write_bytes(raw)
            files.append(file)
        for index in range(14, 56):
            files.append({"id": index, "path": f"padding/{index}.txt"})
        return data, {"file_count": 55, "files": files}

    def root_data(self, data, meta, pins):
        return self.node(
            "return [...w.rootData(p.data,p.meta,new w.Budget(),p.pins)].map(([k,b])=>({path:k,oid:w.oid('blob',b),size:b.length}));",
            {"data": str(data), "meta": meta, "pins": pins},
        )

    def test_root_materialization_is_complete_and_bound_to_diff_and_blob(self):
        payload = self.synthetic()
        with tempfile.TemporaryDirectory() as temp:
            data, meta = self.make_data(temp, payload)
            result = self.root_data(data, meta, payload["pins"])
            self.assertTrue(result["ok"], result)
            self.assertEqual(len(result["value"]), 13)
            for field, changed in [
                ("diff_bytes", 1),
                ("diff_sha256", "0" * 64),
                ("truncated", True),
                ("status", "modified"),
                ("diff_file", "../outside"),
            ]:
                bad = copy.deepcopy(meta)
                bad["files"][0][field] = changed
                with self.subTest(field=field):
                    self.assertFalse(self.root_data(data, bad, payload["pins"])["ok"])
            bad = copy.deepcopy(meta)
            bad["files"][1]["path"] = bad["files"][0]["path"]
            self.assertFalse(self.root_data(data, bad, payload["pins"])["ok"])
            path = data / meta["files"][0]["diff_file"]
            path.write_bytes(path.read_bytes().replace(b"synthetic", b"mutation!"))
            self.assertFalse(self.root_data(data, meta, payload["pins"])["ok"])

    def test_root_symlink_and_missing_file_are_rejected(self):
        payload = self.synthetic()
        with tempfile.TemporaryDirectory() as temp:
            data, meta = self.make_data(temp, payload)
            alias = Path(temp).resolve() / "linked-data"
            alias.symlink_to(data, target_is_directory=True)
            self.assertFalse(self.root_data(alias, meta, payload["pins"])["ok"])
            file = data / meta["files"][0]["diff_file"]
            original = file.read_bytes()
            file.unlink()
            self.assertFalse(self.root_data(data, meta, payload["pins"])["ok"])
            target = Path(temp) / "outside"
            target.write_bytes(original)
            file.symlink_to(target)
            self.assertFalse(self.root_data(data, meta, payload["pins"])["ok"])

    def test_only_seven_fixed_metadata_tree_endpoints_can_reach_transport(self):
        prelude = "const child=require('node:child_process');let calls=0;child.spawnSync=()=>{calls++;return {status:0,stdout:Buffer.from('HTTP/2 200\\r\\nContent-Type: application/json\\r\\n\\r\\n[]\\n200'),stderr:Buffer.alloc(0)}};"
        paths = self.node("return w.TREE_CHAIN.map(x=>x[0]);")["value"]
        for prefix in paths:
            endpoint = (
                "/projects/419/repository/tree?ref=85beb2a4186b554af3ef9a12a59b74b57ac34b89&path="
                + urllib.parse.quote(prefix, safe="")
                + "&per_page=100&page=1"
            )
            result = self.node(
                "w.nativeGet(p.endpoint,'read',{MR_USER_TOKEN:'SYNTHETIC'},new w.Budget());return calls;",
                {"endpoint": endpoint},
                prelude,
            )
            self.assertTrue(result["ok"], result)
            self.assertEqual(result["value"], 1)
        forbidden = [
            "/projects/419/repository/blobs/" + "a" * 40,
            "/projects/419/repository/archive.tar.gz?sha=85beb2a4186b554af3ef9a12a59b74b57ac34b89",
            "/projects/419/repository/files/foo/raw?ref=main",
            "https://evil.invalid/",
            "/projects/419/repository/tree?ref=main&path=&per_page=100&page=1",
            "/projects/419/repository/tree?ref=85beb2a4186b554af3ef9a12a59b74b57ac34b89&path=cicd%2Fapps%2Fgitlab-runner&per_page=100&page=1",
        ]
        for endpoint in forbidden:
            result = self.node(
                "try{w.nativeGet(p.endpoint,'read',{MR_USER_TOKEN:'SYNTHETIC'},new w.Budget());return {denied:false,calls};}catch(e){return {denied:true,calls};}",
                {"endpoint": endpoint},
                prelude,
            )
            self.assertEqual(result["value"], {"denied": True, "calls": 0}, endpoint)

    def test_request_cap_refuses_seventeenth_before_launch(self):
        prelude = "const child=require('node:child_process');let calls=0;child.spawnSync=()=>{calls++;return {status:0,stdout:Buffer.from('HTTP/2 200\\r\\nContent-Type: application/json\\r\\n\\r\\n{}\\n200'),stderr:Buffer.alloc(0)}};"
        result = self.node(
            "const b=new w.Budget();let reason;try{for(let n=0;n<17;n++)w.nativeGet('/job','job',{CI_JOB_TOKEN:'SYNTHETIC'},b);}catch(e){reason=e.reason;}return {calls,reason,usage:b.receipt().usage};",
            prelude=prelude,
        )
        self.assertEqual(result["value"]["calls"], 16)
        self.assertEqual(result["value"]["reason"], "BUDGET_EXCEEDED")

    def test_diagnostic_reads_each_getter_once_and_never_returns_unlisted_fields(self):
        result = self.node(
            "let names=0,codes=0;const e={get name(){return ++names===1?'Error':'PUBLIC_NAME_OUTSIDE_ALLOWLIST'},"
            "get code(){return ++codes===1?'ENOENT':'PUBLIC_CODE_OUTSIDE_ALLOWLIST'}};"
            "return {d:w.diagnostic('installation',e),names,codes};"
        )
        self.assertEqual(
            result["value"],
            {
                "d": {
                    "phase": "installation",
                    "error_class": "Error",
                    "error_code": "ENOENT",
                },
                "names": 1,
                "codes": 1,
            },
        )
        result = self.node(
            "return w.diagnostic('PUBLIC_PHASE',{name:'PUBLIC_NAME',code:'PUBLIC_CODE',message:'PUBLIC_BODY'});"
        )
        self.assertEqual(
            result["value"],
            {"phase": "UNKNOWN", "error_class": "UNKNOWN", "error_code": "UNKNOWN"},
        )

    def test_actual_main_keeps_dependency_cost_when_startup_exceeds_deadline(self):
        with tempfile.TemporaryDirectory() as temp:
            preload = Path(temp) / "public-clock.cjs"
            preload.write_text(
                "const fs=require('node:fs'),{performance}=require('node:perf_hooks');"
                "let now=0;const fds=new Set(),open=fs.openSync,read=fs.readFileSync;"
                "Object.defineProperty(performance,'now',{value:()=>now});"
                "fs.openSync=(name,...args)=>{const fd=open(name,...args);"
                "if(typeof name==='string'&&name.endsWith('/nacos_archive_witness.cjs'))fds.add(fd);return fd;};"
                "fs.readFileSync=(name,...args)=>{const b=read(name,...args);if(fds.has(name))now=45001;return b;};"
            )
            result = subprocess.run(
                [NODE, "--require", str(preload), str(self.helper)],
                capture_output=True,
                text=True,
                timeout=15,
                env={"PATH": os.environ["PATH"]},
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(result.stderr)
            value = json.loads(result.stdout)
            self.assertEqual(value["status"], "unknown")
            self.assertEqual(value["reason"], "BUDGET_EXCEEDED")
            self.assertEqual(value["budget"]["usage"]["requests"], 0)
            self.assertEqual(value["budget"]["usage"]["http_bytes"], 0)
            self.assertGreaterEqual(
                value["budget"]["usage"]["input_bytes"],
                (SCRIPTS / "nacos_archive_witness.cjs").stat().st_size,
            )

    def test_actual_main_rejects_dependency_hash_before_module_side_effect(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp).resolve()
            helper = directory / HELPER.name
            helper.write_bytes(HELPER.read_bytes())
            helper.chmod(0o600)
            sentinel = directory / "public-sentinel"
            dependency = directory / "nacos_archive_witness.cjs"
            dependency.write_text(
                "require('node:fs').writeFileSync(process.env.PUBLIC_SENTINEL,'should-not-run');"
            )
            dependency.chmod(0o600)
            result = subprocess.run(
                [NODE, str(helper)],
                capture_output=True,
                text=True,
                timeout=15,
                env={"PATH": os.environ["PATH"], "PUBLIC_SENTINEL": str(sentinel)},
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(result.stderr)
            value = json.loads(result.stdout)
            self.assertEqual(value["status"], "unknown")
            self.assertEqual(value["reason"], "DEPENDENCY_UNAVAILABLE")
            self.assertEqual(
                value["budget"]["usage"]["input_bytes"], dependency.stat().st_size
            )
            self.assertEqual(value["budget"]["usage"]["requests"], 0)
            self.assertFalse(sentinel.exists())

    def test_actual_main_rejects_writable_valid_dependency_before_read(self):
        for mode in [0o660, 0o602, 0o666]:
            with self.subTest(mode=oct(mode)), tempfile.TemporaryDirectory() as temp:
                directory = Path(temp).resolve()
                helper = directory / HELPER.name
                helper.write_bytes(self.helper.read_bytes())
                helper.chmod(0o600)
                dependency = directory / "nacos_archive_witness.cjs"
                dependency.write_bytes((SCRIPTS / dependency.name).read_bytes())
                dependency.chmod(mode)
                result = subprocess.run(
                    [NODE, str(helper)],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    env={"PATH": os.environ["PATH"]},
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(result.stderr)
                value = json.loads(result.stdout)
                self.assertEqual(value["status"], "unknown")
                self.assertEqual(value["reason"], "DEPENDENCY_UNAVAILABLE")
                self.assertEqual(value["budget"]["usage"]["input_bytes"], 0)
                self.assertEqual(value["budget"]["usage"]["requests"], 0)
                self.assertEqual(value["budget"]["usage"]["http_bytes"], 0)

    def test_actual_main_invalid_installation_never_echoes_environment(self):
        marker = "PUBLIC_SYNTHETIC_ENV_BODY_NEVER_PUBLISH"
        result = subprocess.run(
            [NODE, str(self.helper)],
            capture_output=True,
            text=True,
            timeout=15,
            env={"PATH": os.environ["PATH"], "MR_USER_TOKEN": marker},
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(result.stderr)
        value = json.loads(result.stdout)
        self.assertEqual(value["status"], "unknown")
        self.assertEqual(value["reason"], "INSTALLATION_UNAVAILABLE")
        self.assertEqual(value["budget"]["usage"]["requests"], 0)
        self.assertNotIn(marker, result.stdout + result.stderr)

    # Reuse independent transport oracles, but self.node always executes NEW HELPER.
    test_transport_fixed_get_tls_stdin_clean_env = _archive.WitnessTests.test_http_uses_fixed_get_tls_stdin_secret_and_clean_environment
    test_transport_real_node_buffer_roundtrip = _archive.WitnessTests.test_native_stdin_passes_real_node_normalization_and_exact_byte_roundtrip
    test_transport_real_curl_both_auth_loopback = _archive.WitnessTests.test_native_headers_and_body_pass_real_curl_loopback_response
    test_transport_combined_frames_and_rejections = (
        _archive.WitnessTests.test_native_combined_stream_frames_and_rejections
    )
    test_transport_finite_budget_boundaries = (
        _archive.WitnessTests.test_every_budget_is_finite_and_fails_before_widening
    )


if __name__ == "__main__":
    unittest.main()
