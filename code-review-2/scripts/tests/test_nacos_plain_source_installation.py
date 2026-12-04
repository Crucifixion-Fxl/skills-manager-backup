"""Real local installer boundary tests; synthetic scope, no API or credentials."""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
HEAD = "8536a38701471f7cce92ca941a85625c43503b95"
INSTALLER = "install_nacos_archive_witness.cjs"
ARCHIVE_HELPER = "nacos_archive_witness.cjs"
PLAIN_HELPER = "nacos_plain_source_witness.cjs"
ARCHIVE_CALLER = "verify_nacos_runner_archive.ts"
PLAIN_CALLER = "verify_nacos_runner_plain_source.ts"


def digest(data):
    return hashlib.sha256(data).hexdigest()


@unittest.skipUnless(NODE, "requires Node")
class PlainSourceInstallationTests(unittest.TestCase):
    def prepare(self, temporary):
        project = Path(temporary).resolve()
        work = project / ".code-review/work"
        source = work / "home/.opencode/skills/quality/code-review/scripts"
        source.mkdir(parents=True)
        for name in [
            INSTALLER,
            ARCHIVE_HELPER,
            ARCHIVE_CALLER,
            PLAIN_HELPER,
            PLAIN_CALLER,
        ]:
            # The baseline has no plain tool. Never invent a stand-in helper.
            if (SCRIPTS / name).is_file():
                shutil.copyfile(SCRIPTS / name, source / name)
                (source / name).chmod(0o600)
        skills_sha = work / "skills.sha"
        skills_sha.write_text("a" * 40 + "\n")
        skills_sha.chmod(0o600)
        env = {
            "PATH": os.environ["PATH"],
            "CI_PROJECT_ID": "1055",
            "CI_PROJECT_PATH": "engineering/ci-templates",
            "CI_PROJECT_DIR": str(project),
            "CI_MERGE_REQUEST_IID": "424",
            "CI_COMMIT_SHA": HEAD,
            "CI_PIPELINE_SOURCE": "merge_request_event",
            "CI_MERGE_REQUEST_EVENT_TYPE": "detached",
            "CODE_REVIEW_WORKSPACE": str(work),
            "XDG_CONFIG_HOME": str(work / "home/.config"),
        }
        return source, work / "home/.config/opencode/tools", env

    def install(self, source, env):
        return subprocess.run(
            [NODE, str(source / INSTALLER)],
            env=env,
            text=True,
            capture_output=True,
            timeout=5,
            check=False,
        )

    def test_fixed_scope_installs_both_noargs_tools(self):
        with tempfile.TemporaryDirectory() as temporary:
            source, tools, env = self.prepare(temporary)
            result = self.install(source, env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(result.stderr)
            self.assertTrue((tools / ARCHIVE_CALLER).is_file())
            self.assertTrue(
                (tools / PLAIN_CALLER).is_file(), "second no-args tool missing"
            )
            expected = {
                ARCHIVE_CALLER: (ARCHIVE_HELPER, "nacos-archive-witness/v1"),
                PLAIN_CALLER: (PLAIN_HELPER, "nacos-plain-source-witness/v1"),
            }
            before = {}
            for caller, (helper, capability) in expected.items():
                target = tools / caller
                text = target.read_text()
                self.assertIn("args: {}", text)
                self.assertIn(capability, text)
                self.assertIn(digest((source / helper).read_bytes()), text)
                self.assertNotIn("__WITNESS_", text)
                self.assertEqual(target.stat().st_mode & 0o777, 0o444)
                before[caller] = target.read_bytes()
            self.assertEqual(len(result.stdout.splitlines()), 2)
            repeated = self.install(source, env)
            self.assertEqual(repeated.returncode, 0, repeated.stderr)
            self.assertEqual(
                {name: (tools / name).read_bytes() for name in expected}, before
            )

    def test_tampered_archive_dependency_rejected_before_require(self):
        with tempfile.TemporaryDirectory() as temporary:
            source, tools, env = self.prepare(temporary)
            sentinel = Path(temporary) / "public-module-side-effect"
            (source / ARCHIVE_HELPER).write_text(
                "require('node:fs').writeFileSync("
                + json.dumps(str(sentinel))
                + ",'public sentinel'); module.exports={LIMITS:{}};\n"
            )
            result = self.install(source, env)
            self.assertFalse(
                sentinel.exists(), "dependency executed before fixed hash check"
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stderr.strip(), "WITNESS_INSTALLATION_UNAVAILABLE")
            self.assertFalse(result.stdout)
            self.assertFalse(tools.exists())

    def test_other_scope_cannot_install_either_tool(self):
        for key, value in [
            ("CI_PROJECT_ID", "1146"),
            ("CI_PROJECT_PATH", "other/project"),
            ("CI_MERGE_REQUEST_IID", "425"),
            ("CI_COMMIT_SHA", "b" * 40),
            ("CI_PIPELINE_SOURCE", "push"),
            ("CI_MERGE_REQUEST_EVENT_TYPE", "merged_result"),
        ]:
            with self.subTest(key=key), tempfile.TemporaryDirectory() as temporary:
                source, tools, env = self.prepare(temporary)
                env[key] = value
                result = self.install(source, env)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(result.stdout)
                self.assertFalse(tools.exists())

    def test_missing_dependency_does_not_install_a_partial_toolset(self):
        for missing in [ARCHIVE_HELPER, ARCHIVE_CALLER, PLAIN_HELPER, PLAIN_CALLER]:
            with (
                self.subTest(missing=missing),
                tempfile.TemporaryDirectory() as temporary,
            ):
                source, tools, env = self.prepare(temporary)
                self.assertTrue(
                    all(
                        (source / name).is_file()
                        for name in [
                            ARCHIVE_HELPER,
                            ARCHIVE_CALLER,
                            PLAIN_HELPER,
                            PLAIN_CALLER,
                        ]
                    ),
                    "real complete source dependency set required",
                )
                (source / missing).unlink()
                result = self.install(source, env)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(
                    result.stderr.strip(), "WITNESS_INSTALLATION_UNAVAILABLE"
                )
                self.assertFalse(result.stdout)
                self.assertFalse(tools.exists())

    def test_untrusted_file_shape_rejected_before_tool_writes(self):
        for name, mutation in [
            (ARCHIVE_HELPER, "symlink"),
            (ARCHIVE_HELPER, "writable"),
            (PLAIN_HELPER, "oversize"),
            (PLAIN_CALLER, "symlink"),
            (ARCHIVE_CALLER, "altered"),
        ]:
            with (
                self.subTest(name=name, mutation=mutation),
                tempfile.TemporaryDirectory() as temporary,
            ):
                source, tools, env = self.prepare(temporary)
                target = source / name
                self.assertTrue(target.is_file(), "real source dependency required")
                if mutation == "symlink":
                    actual = source / "public-copy"
                    target.rename(actual)
                    target.symlink_to(actual)
                elif mutation == "writable":
                    target.chmod(0o666)
                elif mutation == "oversize":
                    target.write_bytes(b"x" * 65537)
                else:
                    target.write_bytes(target.read_bytes() + b"\n")
                result = self.install(source, env)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(
                    result.stderr.strip(), "WITNESS_INSTALLATION_UNAVAILABLE"
                )
                self.assertFalse(result.stdout)
                self.assertFalse(tools.exists())

    def caller(self, payload):
        # Execute the new actual caller function, with fake child output only.
        # The already fixed old helper supplies LIMITS/local bytes; it is not a
        # fake replacement for normal installation or the new proof helper.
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
let logs=[],calls=0,child;
const safeFs={...fs,writeSync(fd,line){if(fd!==2)throw Error('bad fd');
 if(p.log_failure)throw Error('PRIVATE-TEXT stderr failed');logs.push(line);return Buffer.byteLength(line);}};
const spawnSync=(node,args,options)=>{calls++;child={node,args,options};
 if(p.spawn_error){const e=new Error('PRIVATE-TEXT test-secret /private/path');e.code='EACCES';throw e;}
 return {status:0,stdout:p.bad_json?'PRIVATE-TEXT':JSON.stringify(p.output),stderr:'',error:undefined};};
const ctx={fs:safeFs,crypto,spawnSync,Buffer,Date,tool:v=>v,process:{env:{
 CI_JOB_TOKEN:'public-test-token',NODE_OPTIONS:'--require=/private/path',HTTP_PROXY:'http://private.invalid'}}};
vm.runInNewContext(text,ctx);
(async()=>{const output=await ctx.definition.execute(p.input||{});
 console.log(JSON.stringify({output:JSON.parse(output),logs,calls,child}));})()
 .catch(()=>{process.stderr.write('CALLER_TEST_FAILED');process.exitCode=1;});
"""
        result = subprocess.run(
            [
                NODE,
                "-e",
                code,
                str(SCRIPTS / ARCHIVE_HELPER),
                str(SCRIPTS / PLAIN_CALLER),
            ],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            timeout=5,
            env={"PATH": os.environ["PATH"]},
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(result.stderr)
        return json.loads(result.stdout)

    def test_plain_caller_own_diagnostics_metering_and_clean_child_environment(self):
        limits = json.loads(
            subprocess.check_output(
                [
                    NODE,
                    "-e",
                    "console.log(JSON.stringify(require(process.argv[1]).LIMITS))",
                    str(SCRIPTS / ARCHIVE_HELPER),
                ],
                text=True,
                env={"PATH": os.environ["PATH"]},
            )
        )
        output = {
            "status": "unknown",
            "capability": "nacos-plain-source-witness/v1",
            "reason": "PLAIN_SOURCE_MISMATCH",
            "diagnostic": {
                "phase": "reconstruct_scopes",
                "error_class": "Error",
                "error_code": "ENOENT",
            },
            "budget": {
                "limits": limits,
                "usage": {
                    "requests": 17,
                    "http_bytes": 150000,
                    "input_bytes": 300000,
                    "milliseconds": 10,
                },
            },
        }
        record = self.caller({"output": output})
        self.assertEqual(record["output"], output)
        self.assertEqual(record["calls"], 1)
        line = record["logs"][0]
        self.assertLessEqual(len(line.encode()), 1024)
        self.assertTrue(line.startswith("[nacos-plain-source] "))
        summary = json.loads(line.removeprefix("[nacos-plain-source] "))
        self.assertEqual(summary["schema"], "nacos-plain-source-witness-diagnostic/v1")
        self.assertEqual(summary["phase"], "reconstruct_scopes")
        self.assertEqual(summary["requests"], 17)
        self.assertEqual(summary["metering"], "handler_reported")
        self.assertNotIn("public-test-token", line)
        child = record["child"]
        self.assertEqual(child["options"]["timeout"], 48000)
        self.assertEqual(
            child["options"]["env"]["NACOS_WITNESS_HELPER_SHA"],
            digest((SCRIPTS / ARCHIVE_HELPER).read_bytes()),
        )
        self.assertNotIn("NODE_OPTIONS", child["options"]["env"])
        self.assertNotIn("HTTP_PROXY", child["options"]["env"])
        self.assertEqual(
            self.caller({"output": output, "log_failure": True})["output"], output
        )

    def test_plain_caller_rejects_old_capability_and_never_logs_raw_failure(self):
        for payload, phase, calls in [
            ({"input": {"unexpected": "PRIVATE-TEXT"}}, "caller_validation", 0),
            ({"spawn_error": True}, "handler_execution", 1),
            ({"bad_json": True}, "caller_result_validation", 1),
            (
                {"output": {"status": "ok", "capability": "nacos-archive-witness/v1"}},
                "caller_result_validation",
                1,
            ),
            (
                {
                    "output": {
                        "status": "unknown",
                        "capability": "nacos-plain-source-witness/v1",
                        "reason": "PRIVATE-TEXT",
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
                self.assertEqual(
                    record["output"]["capability"], "nacos-plain-source-witness/v1"
                )
                self.assertEqual(record["output"]["diagnostic"]["phase"], phase)
                self.assertEqual(
                    record["output"]["budget"]["usage"]["requests"],
                    0 if calls == 0 else None,
                )
                safe = json.dumps({"output": record["output"], "logs": record["logs"]})
                for private in [
                    "PRIVATE-TEXT",
                    "test-secret",
                    "/private/path",
                    "public-test-token",
                ]:
                    self.assertNotIn(private, safe)


if __name__ == "__main__":
    unittest.main()
