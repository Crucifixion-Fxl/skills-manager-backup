"""Offline independent Git/USTAR/API oracles; never loads real private bodies."""

import base64
import copy
import gzip
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import threading
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
HELPER = SCRIPTS / "nacos_archive_witness.cjs"
INSTALLER = SCRIPTS / "install_nacos_archive_witness.cjs"
NODE = shutil.which("node")
HEAD = "8536a38701471f7cce92ca941a85625c43503b95"
BASE = "cf113ae7b00bc63319ec923d0e12681f31ebb106"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git_oid(kind, data):
    # Real Git is the oracle; no repository/network/checkout is involved.
    return (
        subprocess.run(
            ["git", "hash-object", "-t", kind, "--stdin"],
            input=data,
            capture_output=True,
            check=True,
            env={"PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1"},
        )
        .stdout.decode()
        .strip()
    )


def tar_bytes(entries):
    out = bytearray()
    for name, body, mode, typ in entries:
        info = tarfile.TarInfo(name)
        info.size = len(body)
        info.mode = mode
        info.type = typ
        out += info.tobuf(format=tarfile.USTAR_FORMAT)
        out += body + b"\0" * (-len(body) % 512)
    return bytes(out) + b"\0" * 1024


@unittest.skipUnless(NODE and shutil.which("git"), "requires Node and Git")
class WitnessTests(unittest.TestCase):
    def node(self, action, payload=None, prelude=""):
        code = (
            prelude
            + "\nconst w=require(process.argv[1]); const p=JSON.parse(require('node:fs').readFileSync(0,'utf8'));\n"
        )
        code += (
            "try { const v=(()=>{"
            + action
            + "})(); console.log(JSON.stringify({ok:true,value:v})); } catch(e) { console.log(JSON.stringify({ok:false,reason:e.reason||e.message})); }"
        )
        proc = subprocess.run(
            [NODE, "-e", code, str(HELPER)],
            input=json.dumps(payload or {}),
            text=True,
            capture_output=True,
            timeout=15,
            env={"PATH": os.environ["PATH"]},
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(proc.stderr, proc.stderr)
        return json.loads(proc.stdout)

    def test_commit_is_bound_to_actual_git_bytes_not_api_id(self):
        root = "a" * 40
        value = {
            "parent_ids": ["b" * 40, "c" * 40],
            "author_name": "A",
            "author_email": "a@example.invalid",
            "committer_name": "B",
            "committer_email": "b@example.invalid",
            "authored_date": "2026-01-01T08:00:00.000+08:00",
            "committed_date": "2026-01-01T00:00:00.000+00:00",
            "message": "Synthetic merge\n",
        }
        raw = (
            f"tree {root}\nparent {'b' * 40}\nparent {'c' * 40}\n"
            "author A <a@example.invalid> 1767225600 +0800\n"
            "committer B <b@example.invalid> 1767225600 +0000\n\nSynthetic merge\n"
        ).encode()
        value["id"] = git_oid("commit", raw)
        payload = {"v": value, "root": root, "expected": value["id"]}
        call = "return w.commitObject(p.v,p.root,p.expected).toString('base64');"
        self.assertEqual(
            self.node(call, payload)["value"], base64.b64encode(raw).decode()
        )
        for key, replacement in [
            ("message", "Tamper\n"),
            ("parent_ids", ["c" * 40, "b" * 40]),
            ("author_name", "Injected\nauthor"),
            ("author_email", "other@example.invalid"),
            ("authored_date", "2026-01-01T08:00:01.000+08:00"),
            ("committed_date", "2026-01-01T00:00:00.123+00:00"),
        ]:
            with self.subTest(key=key):
                bad = copy.deepcopy(payload)
                bad["v"][key] = replacement
                self.assertFalse(self.node(call, bad)["ok"])

    def test_tree_completeness_modes_names_and_git_directory_order(self):
        rows = [
            {
                "name": "a.c",
                "path": "p/a.c",
                "mode": "100644",
                "type": "blob",
                "id": "1" * 40,
            },
            {
                "name": "a",
                "path": "p/a",
                "mode": "040000",
                "type": "tree",
                "id": "2" * 40,
            },
            {
                "name": "z",
                "path": "p/z",
                "mode": "100755",
                "type": "blob",
                "id": "3" * 40,
            },
        ]
        raw = (
            b"100644 a.c\0"
            + bytes.fromhex("1" * 40)
            + b"40000 a\0"
            + bytes.fromhex("2" * 40)
            + b"100755 z\0"
            + bytes.fromhex("3" * 40)
        )
        payload = {"rows": list(reversed(rows)), "expected": git_oid("tree", raw)}
        call = "return w.treeObject(p.rows,p.expected,'a','2'.repeat(40),true,'p').toString('base64');"
        self.assertEqual(
            self.node(call, payload)["value"], base64.b64encode(raw).decode()
        )
        cases = [
            rows[:-1],
            rows + [rows[0]],
            [dict(rows[0], mode="100755")] + rows[1:],
            [dict(rows[0], path="q/a.c")] + rows[1:],
            [dict(rows[0], type="tree")] + rows[1:],
        ]
        for case in cases:
            self.assertFalse(
                self.node(call, {"rows": case, "expected": payload["expected"]})["ok"]
            )

    def test_added_diff_recovers_all_bytes_and_requires_independent_oid(self):
        for body in [b"one\ntwo\n", b"last line", "多语言\n".encode(), b"\n"]:
            with self.subTest(body=body):
                lines = body.splitlines(keepends=True)
                diff = f"@@ -0,0 +1,{len(lines)} @@\n" + "".join(
                    "+" + x.decode().rstrip("\n") + "\n" for x in lines
                )
                if not body.endswith(b"\n"):
                    diff += "\\ No newline at end of file\n"
                expected = git_oid("blob", body)
                call = "return w.addedFile(Buffer.from(p.diff),'a.txt',p.oid).toString('base64');"
                self.assertEqual(
                    self.node(call, {"diff": diff, "oid": expected})["value"],
                    base64.b64encode(body).decode(),
                )
                self.assertFalse(
                    self.node(
                        call,
                        {"diff": diff.replace("+", "+changed", 1), "oid": expected},
                    )["ok"]
                )
        raw = "diff --git a/a.txt b/a.txt\nnew file mode 100644\nindex 0000000..123abcd\n--- /dev/null\n+++ b/a.txt\n@@ -0,0 +1 @@\n+one\n"
        call = "return w.addedFile(Buffer.from(p.diff),'a.txt',p.oid).toString();"
        expected = git_oid("blob", b"one\n")
        self.assertEqual(
            self.node(call, {"diff": raw, "oid": expected})["value"], "one\n"
        )
        for bad in [
            raw.replace("100644", "100755"),
            raw + "@@ -0,0 +2 @@\n+extra\n",
            raw.replace("--- /dev/null", "--- a/old.txt"),
            raw.replace("+one", " one"),
        ]:
            self.assertFalse(self.node(call, {"diff": bad, "oid": expected})["ok"])

    def package_case(self, entries, mirror=None, corrupt=None):
        tar = tar_bytes(entries)
        if corrupt:
            tar = corrupt(tar)
        packed = gzip.compress(tar, mtime=0)
        expected = {
            "size": len(packed),
            "sha256": digest(packed),
            "oid": git_oid("blob", packed),
            "tarSize": len(tar),
            "count": len(entries),
        }
        mirrors = (
            mirror
            if mirror is not None
            else {name: base64.b64encode(body).decode() for name, body, _, _ in entries}
        )
        payload = {
            "packed": base64.b64encode(packed).decode(),
            "expected": expected,
            "mirrors": mirrors,
        }
        code = "const mirrors=Object.fromEntries(Object.entries(p.mirrors).map(([n,b])=>[w.MIRRORS+n+'.fixture',Buffer.from(b,'base64')])); return w.archive(Buffer.from(p.packed,'base64'),mirrors,new w.Budget(),p.expected);"
        return self.node(code, payload)

    def test_independent_ustar_oracle_and_every_member_byte(self):
        entries = [
            (
                f"gitlab-runner/f{i}.txt",
                f"public {i}\n".encode(),
                0o644,
                tarfile.REGTYPE,
            )
            for i in range(29)
        ]
        good = self.package_case(entries)
        self.assertTrue(good["ok"], good)
        self.assertEqual(len(good["value"]), 29)
        self.assertEqual(good["value"][28]["sha256"], digest(b"public 28\n"))
        mirrors = {
            name: base64.b64encode(body).decode() for name, body, _, _ in entries
        }
        mirrors[entries[-1][0]] = base64.b64encode(b"wrong final member\n").decode()
        self.assertFalse(self.package_case(entries, mirrors)["ok"])

    def test_archive_rejects_unsafe_shapes_even_with_new_matching_container_hash(self):
        good = ("gitlab-runner/a", b"data\n", 0o644, tarfile.REGTYPE)
        for entries in [
            [good, good],
            [("gitlab-runner/../x", b"data\n", 0o644, tarfile.REGTYPE)],
            [(good[0], good[1], 0o755, tarfile.REGTYPE)],
            [(good[0], b"", 0o644, tarfile.SYMTYPE)],
            [(good[0], good[1], 0o644, tarfile.XHDTYPE)],
        ]:
            with self.subTest(entries=entries):
                self.assertFalse(self.package_case(entries)["ok"])
        for mutate in [
            lambda t: t[:-512],
            lambda t: t + b"\0" * 512,
            lambda t: t[:600] + b"x" + t[601:],
            lambda t: b"x" + t[1:],
        ]:
            self.assertFalse(self.package_case([good], corrupt=mutate)["ok"])

    def test_single_gzip_rejects_crc_trailing_empty_stream_and_bombs(self):
        packed = gzip.compress(b"public data", mtime=0)
        code = "return w.singleGzip(Buffer.from(p.bytes,'base64'),new w.Budget()).toString();"
        self.assertEqual(
            self.node(code, {"bytes": base64.b64encode(packed).decode()})["value"],
            "public data",
        )
        bad_crc = bytearray(packed)
        bad_crc[-8] ^= 1
        cases = [
            bytes(bad_crc),
            packed[:-1],
            packed + b"garbage",
            packed + gzip.compress(b"", mtime=0),
            gzip.compress(b"x" * (256 * 1024 + 1), mtime=0),
        ]
        for case in cases:
            self.assertFalse(
                self.node(code, {"bytes": base64.b64encode(case).decode()})["ok"]
            )

    def native(self):
        env = {
            "CI_PROJECT_ID": "1055",
            "CI_PROJECT_PATH": "engineering/ci-templates",
            "CI_PIPELINE_SOURCE": "merge_request_event",
            "CI_MERGE_REQUEST_EVENT_TYPE": "detached",
            "CI_MERGE_REQUEST_IID": "424",
            "CI_COMMIT_SHA": HEAD,
            "CI_JOB_ID": "900",
            "CI_PIPELINE_ID": "800",
        }
        context = {
            "status": "verified",
            "source": "gitlab-api",
            "project_id": 1055,
            "mr_iid": 424,
            "source_project_id": 1055,
            "target_project_id": 1055,
            "project_path": "engineering/ci-templates",
            "source_branch": "fix/nacos-runner-fixed-context",
            "target_branch": "main",
            "base_sha": BASE,
            "head_sha": HEAD,
        }
        meta = {
            "schema_version": 2,
            "project_id": 1055,
            "mr_iid": "424",
            "scope": {"status": "complete", "base_sha": BASE, "head_sha": HEAD},
            "mr_context": context,
        }
        job = {
            "id": 900,
            "name": "global:code-review",
            "status": "running",
            "tag": False,
            "ref": "refs/merge-requests/424/head",
            "commit": {"id": HEAD},
            "pipeline": {
                "id": 800,
                "project_id": 1055,
                "sha": HEAD,
                "ref": "refs/merge-requests/424/head",
            },
        }
        pipeline = {
            "id": 800,
            "project_id": 1055,
            "sha": HEAD,
            "source": "merge_request_event",
            "ref": job["ref"],
        }
        mr = dict(
            context,
            iid=424,
            state="opened",
            sha=HEAD,
            diff_refs={"head_sha": HEAD, "base_sha": BASE},
            web_url="https://gitlab.addx.ai/engineering/ci-templates/-/merge_requests/424",
        )
        return {"env": env, "meta": meta, "responses": [job, pipeline, mr]}

    def test_native_authentication_chain_cannot_be_replaced_by_environment(self):
        payload = self.native()
        call = "let n=0;const job=w.authenticate(p.meta,p.env,()=>({value:p.responses[n++]}));return {id:job.id,calls:n};"
        self.assertEqual(self.node(call, payload)["value"], {"id": 900, "calls": 3})
        for section, key, replacement in [
            ("env", "CI_PROJECT_ID", "419"),
            ("env", "CI_COMMIT_SHA", "a" * 40),
            ("env", "CI_MERGE_REQUEST_IID", "425"),
            ("env", "CI_JOB_ID", "901"),
            ("env", "CI_MERGE_REQUEST_EVENT_TYPE", "merged_result"),
        ]:
            bad = copy.deepcopy(payload)
            bad[section][key] = replacement
            self.assertFalse(self.node(call, bad)["ok"])
        for index, key, replacement in [
            (0, "status", "success"),
            (0, "ref", "refs/merge-requests/425/head"),
            (1, "project_id", 419),
            (1, "sha", "a" * 40),
            (2, "source_project_id", 999),
            (2, "sha", "a" * 40),
            (2, "state", "closed"),
        ]:
            bad = copy.deepcopy(payload)
            bad["responses"][index][key] = replacement
            self.assertFalse(self.node(call, bad)["ok"])

    def test_bad_native_identity_cannot_reach_private_source_metadata(self):
        payload = self.native()
        payload["responses"][0]["status"] = "success"
        code = "let n=0,seen=[];try {w.prove(p.meta,'/not-read',p.env,new w.Budget(),(endpoint)=>{seen.push(endpoint);return {value:p.responses[n++]};});}catch(e){return {reason:e.reason,seen};}throw Error('unexpected success');"
        value = self.node(code, payload)["value"]
        self.assertEqual(value["reason"], "NATIVE_IDENTITY_MISMATCH")
        self.assertEqual(value["seen"], ["/job"])

    def test_related_anchor_requires_complete_unique_native_records(self):
        issue = {
            "project_id": 1382,
            "iid": 7,
            "state": "opened",
            "web_url": "https://gitlab.addx.ai/DEV/nacos/-/issues/7",
            "assignees": [{"id": 277}],
        }
        rows = [
            {"id": 1, "project_id": 1055, "iid": 424, "sha": HEAD},
            {
                "id": 2,
                "project_id": 419,
                "iid": 3621,
                "state": "merged",
                "source_project_id": 419,
                "target_project_id": 419,
                "target_branch": "master",
                "sha": "db4fb778d24b90371a7194524161a0b8bc0f641b",
                "merge_commit_sha": "85beb2a4186b554af3ef9a12a59b74b57ac34b89",
            },
        ]
        h = {
            "x-page": "1",
            "x-per-page": "100",
            "x-total-pages": "1",
            "x-next-page": "",
            "x-total": "2",
        }
        payload = {"issue": issue, "rows": rows, "headers": h}
        call = "return w.relatedAnchor((url)=>url.endsWith('/7')?{value:p.issue}:{value:p.rows,headers:p.headers});"
        self.assertTrue(self.node(call, payload)["ok"])
        cases = []
        for key, replacement in [
            ("x-total-pages", "3"),
            ("x-next-page", "2"),
            ("x-page", "2"),
            ("x-total", "3"),
        ]:
            bad = copy.deepcopy(payload)
            bad["headers"][key] = replacement
            cases.append(bad)
        for records in [
            rows[:1],
            rows + [rows[1]],
            [rows[0], dict(rows[1], merge_commit_sha="a" * 40)],
            [rows[0], dict(rows[1], target_project_id=900)],
        ]:
            cases.append(dict(payload, rows=records))
        for bad in cases:
            self.assertFalse(self.node(call, bad)["ok"])
        partial = dict(
            payload,
            headers={
                "x-page": "1",
                "x-per-page": "100",
                "x-total-pages": "2",
                "x-next-page": "2",
                "x-total": "101",
            },
        )
        self.assertFalse(self.node(call, partial)["ok"])

    def test_every_budget_is_finite_and_fails_before_widening(self):
        for action in [
            "for(let i=0;i<17;i++)b.charge('request');",
            "b.charge('http',w.LIMITS.http_bytes+1);",
            "b.charge('file',w.LIMITS.input_bytes+1);",
            "t=w.LIMITS.milliseconds;b.charge('request');",
        ]:
            result = self.node(
                "let t=0;const b=new w.Budget(()=>t);" + action + "return true;"
            )
            self.assertEqual(result, {"ok": False, "reason": "BUDGET_EXCEEDED"})

    def test_http_uses_fixed_get_tls_stdin_secret_and_clean_environment(self):
        prelude = """
const child=require('node:child_process');let captured;
child.spawnSync=(cmd,args,options)=>{captured={cmd,args,env:options.env,input:options.input.toString('utf8'),input_is_buffer:Buffer.isBuffer(options.input)};return {status:0,stdout:Buffer.from('HTTP/2 200\\r\\ncontent-type: application/json\\r\\n\\r\\n{}\\n200'),stderr:Buffer.alloc(0)};};
"""
        result = self.node(
            "const b=new w.Budget();w.nativeGet('/job','job',{CI_JOB_TOKEN:'test-secret'},b);return {captured,budget:b.receipt()};",
            prelude=prelude,
        )["value"]
        captured = result["captured"]
        self.assertEqual(captured["cmd"], "/usr/bin/curl")
        self.assertNotIn("test-secret", json.dumps(captured["args"]))
        self.assertIn("test-secret", captured["input"])
        self.assertTrue(captured["input_is_buffer"])
        self.assertEqual(
            captured["env"],
            {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/nonexistent"},
        )
        self.assertIn("--max-redirs", captured["args"])
        self.assertEqual(
            captured["args"][captured["args"].index("--dump-header") + 1], "-"
        )
        self.assertEqual(result["budget"]["usage"]["requests"], 1)
        for endpoint in [
            "/projects/419/repository/blobs/x",
            "/projects/419/repository/archive",
            "https://evil.invalid",
            "/user",
        ]:
            bad = self.node(
                "return w.nativeGet(p.url,'job',{CI_JOB_TOKEN:'test-secret'},new w.Budget());",
                {"url": endpoint},
                prelude,
            )
            self.assertFalse(bad["ok"])
        for response in [
            "HTTP/2 302\r\ncontent-type: application/json\r\n\r\n",
            "HTTP/2 200\r\ncontent-type: application/json\r\nx-page: 1\r\nx-page: 2\r\n\r\n",
        ]:
            self.assertFalse(
                self.node("return w.headers(Buffer.from(p.text));", {"text": response})[
                    "ok"
                ]
            )

    def test_native_stdin_passes_real_node_normalization_and_exact_byte_roundtrip(self):
        cat = shutil.which("cat", path="/usr/bin:/bin")
        self.assertIsNotNone(cat, "requires the local standard cat executable")
        token = 'public-synthetic-\u00e9\\q"quoted'
        escaped = token.replace("\\", "\\\\").replace('"', '\\"')
        expected = f'header = "JOB-TOKEN: {escaped}"\n'.encode()
        prelude = r"""
const child=require('node:child_process'),realSpawn=child.spawnSync;let calls=0;
child.spawnSync=(cmd,args,options)=>{
 if(cmd!=='/usr/bin/curl'||args.includes(p.token))throw Error('transport boundary');calls++;
 // Only the executable/arguments are replaced: Node normalizes the real options,
 // writes stdin to local cat and returns actual binary stdout/stderr. No HTTP.
 const io=realSpawn(p.cat,[],options);
 if(io.error||io.status!==0||!Buffer.isBuffer(options.input)||!Buffer.isBuffer(io.stdout)
   ||!Buffer.isBuffer(io.stderr)||!io.stdout.equals(Buffer.from(p.expected,'base64')))
   throw Error('stdin byte roundtrip failed');
 return {status:0,stdout:Buffer.from('HTTP/2 200\r\ncontent-type: application/json\r\n\r\n{}\n200'),stderr:Buffer.alloc(0)};
};
"""
        result = self.node(
            "const b=new w.Budget();const r=w.nativeGet('/job','job',{CI_JOB_TOKEN:p.token},b);return {calls,requests:b.receipt().usage.requests,value:r.value};",
            {
                "cat": cat,
                "token": token,
                "expected": base64.b64encode(expected).decode(),
            },
            prelude,
        )
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["value"], {"calls": 1, "requests": 1, "value": {}})

    def test_native_headers_and_body_pass_real_curl_loopback_response(self):
        self.assertTrue(Path("/usr/bin/curl").is_file(), "requires standard curl")
        body = json.dumps(
            {"public_fixture": "\u00e9", "stream": "header-body"}, ensure_ascii=False
        ).encode()

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path != "/fixture":
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("X-Page", "1")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        prelude = r"""
const child=require('node:child_process'),realSpawn=child.spawnSync;let calls=0,transport;
child.spawnSync=(cmd,args,options)=>{
 if(cmd!=='/usr/bin/curl'||args.at(-1)!=='https://gitlab.addx.ai/api/v4/job'
   ||args[args.indexOf('--proto')+1]!=='=https'||!/^http:\/\/127\.0\.0\.1:[0-9]+\/fixture$/.test(p.url))
   throw Error('loopback test boundary');
 const local=[...args];local[local.indexOf('--proto')+1]='=http';local[local.length-1]=p.url;
 calls++;const io=realSpawn(cmd,local,options);
 transport={status:io.status,signal:io.signal||null,stdout_bytes:io.stdout?.length||0,
   stderr_bytes:io.stderr?.length||0,stdout_buffer:Buffer.isBuffer(io.stdout),stderr_buffer:Buffer.isBuffer(io.stderr)};
 return io;
};
"""
        action = """
const b=new w.Budget();try{const r=w.nativeGet('/job',p.auth,p.env,b);
 return {transport_ok:true,value:r.value,headers:r.headers,calls,transport,usage:b.receipt().usage};}
catch(e){return {transport_ok:false,reason:e.reason,calls,transport,usage:b.receipt().usage};}
"""
        try:
            for auth, key in [("job", "CI_JOB_TOKEN"), ("read", "MR_USER_TOKEN")]:
                with self.subTest(auth=auth):
                    result = self.node(
                        action,
                        {
                            "url": f"http://127.0.0.1:{server.server_port}/fixture",
                            "auth": auth,
                            "env": {key: "PUBLIC-SYNTHETIC-NOT-A-CREDENTIAL"},
                        },
                        prelude,
                    )
                    self.assertTrue(result["ok"], result)
                    value = result["value"]
                    self.assertEqual(value["calls"], 1, value)
                    self.assertTrue(value["transport_ok"], value)
                    self.assertEqual(value["value"], json.loads(body))
                    self.assertEqual(value["headers"]["x-page"], "1")
                    self.assertEqual(value["transport"]["status"], 0)
                    self.assertIsNone(value["transport"]["signal"])
                    self.assertTrue(value["transport"]["stdout_buffer"])
                    self.assertTrue(value["transport"]["stderr_buffer"])
                    self.assertEqual(value["transport"]["stderr_bytes"], 0)
                    self.assertEqual(value["usage"]["requests"], 1)
                    self.assertEqual(
                        value["usage"]["http_bytes"], value["transport"]["stdout_bytes"]
                    )
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_native_combined_stream_frames_and_rejections(self):
        header = b"HTTP/2 200\r\ncontent-type: application/json\r\nx-page: 1\r\n\r\n"
        prelude = r"""
const child=require('node:child_process');let calls=0;
child.spawnSync=()=>{calls++;return {status:p.status,stdout:Buffer.from(p.stdout,'base64'),
 stderr:p.stderr_kind==='string'?Buffer.from(p.stderr,'base64').toString('utf8'):
 p.stderr_kind==='null'?null:Buffer.from(p.stderr,'base64')};};
"""
        action = """
const b=new w.Budget();const r=w.nativeGet('/job','job',{CI_JOB_TOKEN:'PUBLIC-SYNTHETIC'},b);
return {value:r.value,headers:r.headers,calls,usage:b.receipt().usage};
"""

        def invoke(wire, stderr=b"", status=0):
            return self.node(
                action,
                {
                    "stdout": base64.b64encode(wire).decode(),
                    "stderr": base64.b64encode(stderr).decode(),
                    "status": status,
                },
                prelude,
            )

        for body in [b'  {"literal":"HTTP/2 200\\r\\n","number":7}\r\n', b"[]"]:
            wire = header + body + b"\n200"
            result = invoke(wire)
            self.assertTrue(result["ok"], result)
            self.assertEqual(result["value"]["value"], json.loads(body))
            self.assertEqual(result["value"]["usage"]["http_bytes"], len(wire))
            self.assertEqual(result["value"]["usage"]["input_bytes"], len(wire))
        valid = header + b"{}\n200"
        cases = [
            (b"{}\n200", b"", 0),
            (b"HTTP/2 200\r\ncontent-type: application/json\r\n{}\n200", b"", 0),
            (valid, b"PUBLIC-BAD-STDERR", 0),
            (valid, b"", 7),
            (header + b"{}\n201", b"", 0),
            (header + b"{}\n200trailing", b"", 0),
            (header + header + b"{}\n200", b"", 0),
            (header.replace(b"HTTP/2 200", b"HTTP/2 302") + b"{}\n200", b"", 0),
            (header.replace(b"application/json", b"text/plain") + b"{}\n200", b"", 0),
            (
                header.replace(b"x-page: 1", b"x-page: 1\r\nx-page: 2") + b"{}\n200",
                b"",
                0,
            ),
            (header + b"\xff\n200", b"", 0),
            (header + b'{"PUBLIC-BAD-BODY"\n200', b"", 0),
            (header + b"null\n200", b"", 0),
            (header + b"7\n200", b"", 0),
            (header + b"x" * (256 * 1024) + b"\n200", b"", 0),
        ]
        for index, (wire, stderr, status) in enumerate(cases):
            with self.subTest(case=index):
                result = invoke(wire, stderr, status)
                self.assertFalse(result["ok"], result)
                self.assertIn(
                    result["reason"], ["NATIVE_UNAVAILABLE", "BUDGET_EXCEEDED"]
                )
                self.assertNotIn("PUBLIC-BAD", json.dumps(result))

        for kind in ["string", "null"]:
            with self.subTest(stderr_kind=kind):
                result = self.node(
                    action,
                    {
                        "stdout": base64.b64encode(valid).decode(),
                        "stderr": base64.b64encode(b"PUBLIC-BAD-STDERR").decode(),
                        "stderr_kind": kind,
                        "status": 0,
                    },
                    prelude,
                )
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["reason"], "NATIVE_UNAVAILABLE")

    def test_no_symlink_or_arbitrary_path_read(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / "data").write_text("public")
            (root / "link").symlink_to(root / "data")
            code = "return w.safeRead(p.root,p.path,1024,new w.Budget()).toString();"
            self.assertEqual(
                self.node(code, {"root": str(root), "path": "data"})["value"], "public"
            )
            for bad in ["link", "../data", str(root / "data"), "./data"]:
                self.assertFalse(
                    self.node(code, {"root": str(root), "path": bad})["ok"]
                )

    def test_cli_errors_never_echo_environment_or_missing_path(self):
        env = {
            "PATH": os.environ["PATH"],
            "NACOS_WITNESS_SKILLS_SHA": "a" * 40,
            "NACOS_WITNESS_HELPER_SHA": digest(HELPER.read_bytes()),
            "CI_PROJECT_DIR": "/synthetic-private-missing",
            "CI_JOB_TOKEN": "test-secret-never-echo",
        }
        proc = subprocess.run(
            [NODE, str(HELPER)],
            text=True,
            capture_output=True,
            env=env,
            timeout=5,
            check=False,
        )
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "unknown")
        self.assertNotIn("synthetic-private", proc.stdout + proc.stderr)
        self.assertNotIn("test-secret", proc.stdout + proc.stderr)
        self.assertFalse(proc.stderr)

    def test_installer_with_actual_xdg_layout_and_fixed_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp).resolve()
            work = project / ".code-review/work"
            source = work / "home/.opencode/skills/quality/code-review/scripts"
            source.mkdir(parents=True)
            for name in [
                INSTALLER.name,
                HELPER.name,
                "verify_nacos_runner_archive.ts",
                "nacos_plain_source_witness.cjs",
                "verify_nacos_runner_plain_source.ts",
            ]:
                shutil.copyfile(SCRIPTS / name, source / name)
            (work / "skills.sha").write_text("a" * 40 + "\n")
            env = dict(
                self.native()["env"],
                CI_PROJECT_DIR=str(project),
                CODE_REVIEW_WORKSPACE=str(work),
                XDG_CONFIG_HOME=str(work / "home/.config"),
            )
            env["PATH"] = os.environ["PATH"]
            proc = subprocess.run(
                [NODE, str(source / INSTALLER.name)],
                env=env,
                text=True,
                capture_output=True,
                timeout=5,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            target = work / "home/.config/opencode/tools/verify_nacos_runner_archive.ts"
            text = target.read_text()
            self.assertNotIn("__WITNESS_", text)
            self.assertIn(digest((source / HELPER.name).read_bytes()), text)
            self.assertEqual(target.stat().st_mode & 0o777, 0o444)
            old = target.read_bytes()
            proc = subprocess.run(
                [NODE, str(source / INSTALLER.name)],
                env=env,
                text=True,
                capture_output=True,
                timeout=5,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(target.read_bytes(), old)
            bad_env = dict(env, CI_MERGE_REQUEST_IID="425")
            proc = subprocess.run(
                [NODE, str(source / INSTALLER.name)],
                env=bad_env,
                text=True,
                capture_output=True,
                timeout=5,
                check=False,
            )
            self.assertEqual(proc.returncode, 0)
            self.assertFalse(proc.stdout)

    def test_runtime_installer_startup_strips_node_preload(self):
        # Only runtime metadata attestation is stubbed; execute its real function
        # and child command to test environment flow, not production attestation.
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp).resolve()
            work = project / ".code-review/work"
            source = work / "home/.opencode/skills/quality/code-review/scripts"
            source.mkdir(parents=True)
            for name in [
                INSTALLER.name,
                HELPER.name,
                "verify_nacos_runner_archive.ts",
                "nacos_plain_source_witness.cjs",
                "verify_nacos_runner_plain_source.ts",
                "runtime_attestation.sh",
            ]:
                shutil.copyfile(SCRIPTS / name, source / name)
            (work / "skills.sha").write_text("a" * 40 + "\n")
            sentinel = project / "preload-ran"
            preload = project / "preload.cjs"
            preload.write_text(
                "require('node:fs').writeFileSync("
                + json.dumps(str(sentinel))
                + ", 'bad')"
            )
            env = dict(
                self.native()["env"],
                CI_PROJECT_DIR=str(project),
                CODE_REVIEW_WORKSPACE=str(work),
                XDG_CONFIG_HOME=str(work / "home/.config"),
                NODE_OPTIONS="--require=" + str(preload),
                NODE_TEST=NODE,
                PATH=os.environ["PATH"],
            )
            command = 'source "$1"; select_node_runtime() { NODE_BIN="$NODE_TEST"; node_expected=test; node_owner=0; node_uses_built_in_pin=0; }; verify_tool_metadata() { :; }; configure_code_review_runtime'
            proc = subprocess.run(
                [
                    "bash",
                    "-c",
                    command,
                    "runtime-test",
                    str(source / "runtime_attestation.sh"),
                ],
                env=env,
                text=True,
                capture_output=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertFalse(sentinel.exists())
            self.assertTrue(
                (
                    work / "home/.config/opencode/tools/verify_nacos_runner_archive.ts"
                ).is_file()
            )

    def test_other_reviews_do_not_require_the_new_installer(self):
        with tempfile.TemporaryDirectory() as temp:
            runtime = Path(temp) / "runtime_attestation.sh"
            shutil.copyfile(SCRIPTS / runtime.name, runtime)
            command = 'source "$1"; select_node_runtime() { NODE_BIN="$NODE_TEST"; node_expected=test; node_owner=0; node_uses_built_in_pin=0; }; verify_tool_metadata() { :; }; configure_code_review_runtime'
            proc = subprocess.run(
                ["bash", "-c", command, "runtime-test", str(runtime)],
                env={"PATH": os.environ["PATH"], "NODE_TEST": NODE},
                text=True,
                capture_output=True,
                timeout=5,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_actual_main_classifies_filesystem_json_and_spawn_failures(self):
        # Full current main/FS/hash/nativeGet path; the child interface is denied
        # rather than mocking prove(). No API, credential or private source read.
        code = r"""
const fs=require('node:fs'),vm=require('node:vm');
const p=JSON.parse(fs.readFileSync(0,'utf8'));let output='',calls=0,reads={};
const child={spawnSync(){calls++;const e=new Error('PRIVATE-TEXT test-secret /private/path');e.code='EACCES';
 if(p.case==='changing_getters')for(const [key,first]of Object.entries({name:'Error',code:'EACCES',reason:'NATIVE_UNAVAILABLE'}))
  Object.defineProperty(e,key,{get(){reads[key]=(reads[key]||0)+1;return reads[key]===1?first:'PRIVATE-TEXT test-secret /private/path';}});
 throw e;}};
const mod={exports:{}};const req=n=>n==='node:child_process'?child:require(n);req.main=mod;
vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8'),{
 require:req,module:mod,__filename:process.argv[1],Buffer,TextDecoder,
 process:{argv:['node',process.argv[1]],env:p.env,stdout:{write:s=>output+=s}}
});console.log(JSON.stringify({result:JSON.parse(output),calls,reads}));
"""
        for case, phase, error_code, error_class, requests in [
            ("bad_hash", "installation", "UNKNOWN", "Error", 0),
            ("missing_meta", "read_meta", "ENOENT", "Error", 0),
            ("bad_json", "read_meta", "UNKNOWN", "SyntaxError", 0),
            ("spawn_error", "native_identity", "EACCES", "Error", 1),
            ("changing_getters", "native_identity", "EACCES", "Error", 1),
        ]:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                project = Path(temp).resolve()
                data = project / ".code-review/work/review-data"
                data.mkdir(parents=True)
                if case == "bad_json":
                    (data / "meta.json").write_text("PRIVATE-TEXT invalid-json")
                elif case in {"spawn_error", "changing_getters"}:
                    (data / "meta.json").write_text(json.dumps(self.native()["meta"]))
                env = dict(
                    self.native()["env"],
                    CI_PROJECT_DIR=str(project),
                    REVIEW_DATA_DIR=str(data),
                    CI_JOB_TOKEN="test-secret",
                    NACOS_WITNESS_SKILLS_SHA="a" * 40,
                    NACOS_WITNESS_HELPER_SHA=digest(HELPER.read_bytes()),
                )
                if case == "bad_hash":
                    env["NACOS_WITNESS_HELPER_SHA"] = "0" * 64
                proc = subprocess.run(
                    [NODE, "-e", code, str(HELPER)],
                    input=json.dumps({"env": env, "case": case}),
                    text=True,
                    capture_output=True,
                    timeout=5,
                    check=True,
                )
                record = json.loads(proc.stdout)
                result = record["result"]
                self.assertEqual(result["status"], "unknown")
                self.assertEqual(
                    result["diagnostic"],
                    {
                        "phase": phase,
                        "error_class": error_class,
                        "error_code": error_code,
                    },
                )
                self.assertEqual(result["budget"]["usage"]["requests"], requests)
                self.assertEqual(record["calls"], requests)
                if case == "changing_getters":
                    self.assertEqual(
                        record["reads"], {"reason": 1, "name": 1, "code": 1}
                    )
                    self.assertEqual(result["reason"], "NATIVE_UNAVAILABLE")
                for private in [
                    "PRIVATE-TEXT",
                    "test-secret",
                    str(project),
                    "/private/path",
                ]:
                    self.assertNotIn(private, proc.stdout + proc.stderr)
                self.assertFalse(proc.stderr)

    def caller(self, payload):
        # Strip only known type syntax, asserting every replacement still exists.
        # Run the actual template function; fs fd2 is captured and spawn is fake.
        code = r"""
const fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
const p=JSON.parse(fs.readFileSync(0,'utf8')),helper=process.argv[1];
const limits=require(helper).LIMITS,hash=crypto.createHash('sha256').update(fs.readFileSync(helper)).digest('hex');
let text=fs.readFileSync(process.argv[2],'utf8').split('\n').filter(l=>!l.startsWith('import ')).join('\n');
const changes=[['export default tool({','globalThis.definition=tool({'],
 ['(value: unknown): Record<string, unknown>','(value)'],[' as Record<string, unknown>',''],
 ['(allowed: Set<string>, value: unknown)','(allowed, value)'],['(value: unknown, ceiling: number)','(value, ceiling)'],
 ['(error: unknown)','(error)'],['(error?: unknown)','(error)'],
 ['(value: Record<string, unknown>, origin: "caller" | "handler")','(value, origin)'],
 ['let bytes: Buffer','let bytes'],['const env: Record<string, string>','const env'],['process.env[key]!','process.env[key]']];
for(const [before,after]of changes){if(!text.includes(before))throw Error('type syntax changed');text=text.replace(before,after);}
text=text.replaceAll(' as string','');
for(const [k,v]of Object.entries({HELPER:helper,NODE:process.execPath,HELPER_SHA:hash,SKILLS_SHA:'a'.repeat(40),LIMITS:limits}))
 text=text.replace('__WITNESS_'+k+'_JSON__',JSON.stringify(v));
let logs=[],calls=0;
const safeFs={...fs,writeSync(fd,line){if(fd!==2)throw Error('bad fd');
 if(p.log_failure)throw Error('PRIVATE-TEXT stderr failed');logs.push(line);return Buffer.byteLength(line);}};
const spawnSync=()=>{calls++;if(p.spawn_error){const e=new Error('PRIVATE-TEXT test-secret /private/path');e.code='EACCES';throw e;}
 return {status:p.exit_code??0,stdout:p.bad_json?'PRIVATE-TEXT':JSON.stringify(p.output),stderr:'',error:undefined};};
const ctx={fs:safeFs,crypto,spawnSync,Buffer,Date,tool:v=>v,process:{env:{CI_JOB_TOKEN:'test-secret'}}};
vm.runInNewContext(text,ctx);
(async()=>{const output=await ctx.definition.execute(p.input||{});console.log(JSON.stringify({output:JSON.parse(output),logs,calls}));})()
 .catch(()=>{process.stderr.write('CALLER_TEST_FAILED');process.exitCode=1;});
"""
        proc = subprocess.run(
            [
                NODE,
                "-e",
                code,
                str(HELPER),
                str(SCRIPTS / "verify_nacos_runner_archive.ts"),
            ],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            timeout=5,
            check=False,
            env={"PATH": os.environ["PATH"]},
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(proc.stderr)
        return json.loads(proc.stdout)

    def test_caller_projects_unknown_diagnostics_and_keeps_real_metering(self):
        limits = self.node("return w.LIMITS;")["value"]
        output = {
            "status": "unknown",
            "capability": "nacos-archive-witness/v1",
            "reason": "WITNESS_UNAVAILABLE",
            "diagnostic": {
                "phase": "public_data",
                "error_class": "Error",
                "error_code": "ENOENT",
            },
            "budget": {
                "limits": limits,
                "usage": {
                    "requests": 11,
                    "http_bytes": 145000,
                    "input_bytes": 300000,
                    "milliseconds": 10,
                },
            },
        }
        record = self.caller({"output": output})
        self.assertEqual(record["output"], output)
        self.assertEqual(record["calls"], 1)
        self.assertEqual(len(record["logs"]), 1)
        line = record["logs"][0]
        self.assertLessEqual(len(line.encode()), 1024)
        self.assertTrue(line.startswith("[nacos-witness] "))
        summary = json.loads(line.removeprefix("[nacos-witness] "))
        self.assertEqual(summary["phase"], "public_data")
        self.assertEqual(summary["error_code"], "ENOENT")
        self.assertEqual(summary["requests"], 11)
        self.assertEqual(summary["metering"], "handler_reported")
        self.assertEqual(summary["expected_helper_sha256"], digest(HELPER.read_bytes()))
        self.assertNotIn("test-secret", line)
        self.assertEqual(
            self.caller({"output": output, "log_failure": True})["output"], output
        )
        # Budget exhaustion can report the real attempted count, never clamp to 16.
        output["budget"]["usage"]["requests"] = 17
        self.assertEqual(self.caller({"output": output})["output"], output)

    def test_caller_rejection_interruption_and_malformed_output_never_leak(self):
        for payload, phase, calls in [
            ({"input": {"unexpected": "PRIVATE-TEXT"}}, "caller_validation", 0),
            ({"spawn_error": True}, "handler_execution", 1),
            ({"bad_json": True}, "caller_result_validation", 1),
            (
                {
                    "output": {
                        "status": "unknown",
                        "capability": "nacos-archive-witness/v1",
                        "reason": "PRIVATE-TEXT",
                        "message": "test-secret /private/path",
                    }
                },
                "caller_result_validation",
                1,
            ),
        ]:
            with self.subTest(payload=list(payload)):
                record = self.caller(payload)
                self.assertEqual(record["calls"], calls)
                self.assertEqual(record["output"]["status"], "unknown")
                self.assertEqual(record["output"]["diagnostic"]["phase"], phase)
                usage = record["output"]["budget"]["usage"]
                self.assertEqual(usage["requests"], 0 if calls == 0 else None)
                summary = json.loads(record["logs"][0].removeprefix("[nacos-witness] "))
                self.assertEqual(summary["requests"], usage["requests"])
                self.assertEqual(
                    summary["metering"],
                    "caller_before_handler"
                    if calls == 0
                    else "handler_interrupted_usage_unknown",
                )
                if payload.get("spawn_error"):
                    self.assertEqual(summary["error_code"], "EACCES")
                for private in ["PRIVATE-TEXT", "test-secret", "/private/path"]:
                    self.assertNotIn(private, json.dumps(record))


if __name__ == "__main__":
    unittest.main()
