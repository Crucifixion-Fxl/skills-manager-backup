"""Native buzz-acp formats accepted by the canonical launcher (engineering/skills#503).

Linux keeps the ELF contract. macOS (Darwin) admits only a thin 64-bit arm64 Mach-O
MH_EXECUTE with exactly one LC_MAIN and the system dyld. Everything else is rejected:
Mach-O on Linux, ELF on Darwin, universal files, x86_64 slices, other operating systems.
The Mach-O cases run on Linux CI with synthetic fixtures and an injected host platform.
macOS has no fexecve, so the launcher execs the canonical path only after checking it
still names the verified inode; that fallback is exercised here with ``fd_exec=False``.
"""

from __future__ import annotations

import hashlib
import os
import plistlib
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_local_alignment_docs import RUN_AGENT, load_python


LC_SEGMENT_64 = 0x19
LC_LOAD_DYLINKER = 0xE
LC_MAIN = 0x80000028
LC_UNIXTHREAD = 0x5
CPU_TYPE_ARM64 = 0x0100000C
CPU_TYPE_X86_64 = 0x01000007
MH_EXECUTE = 2
MH_DYLIB = 6
FIXTURE_SIZE = 0x1000


def _segment(name: bytes, address: int, memory: int, offset: int, size: int, protection: int) -> bytes:
    return struct.pack(
        "<II16sQQQQIIII",
        LC_SEGMENT_64, 72, name.ljust(16, b"\x00"),
        address, memory, offset, size, protection, protection, 0, 0,
    )


def macho_fixture(
    *,
    cpu: int = CPU_TYPE_ARM64,
    file_type: int = MH_EXECUTE,
    dylinker: bytes | None = b"/usr/lib/dyld",
    entry: int | None = 0x400,
    text_protection: int = 0x5,
    extra_commands: tuple[bytes, ...] = (),
    commands_size_delta: int = 0,
) -> bytes:
    commands = [
        _segment(b"__PAGEZERO", 0, 0x100000000, 0, 0, 0),
        _segment(b"__TEXT", 0x100000000, FIXTURE_SIZE, 0, FIXTURE_SIZE, text_protection),
    ]
    if dylinker is not None:
        name = dylinker + b"\x00"
        size = (12 + len(name) + 7) // 8 * 8
        commands.append(struct.pack("<III", LC_LOAD_DYLINKER, size, 12) + name.ljust(size - 12, b"\x00"))
    if entry is not None:
        commands.append(struct.pack("<IIQQ", LC_MAIN, 24, entry, 0))
    commands.extend(extra_commands)
    blob = b"".join(commands)
    header = struct.pack(
        "<4sIIIIIII", b"\xcf\xfa\xed\xfe", cpu, 0, file_type,
        len(commands), len(blob) + commands_size_delta, 0, 0,
    )
    return (header + blob).ljust(FIXTURE_SIZE, b"\x00")


class NativeFormatCase(unittest.TestCase):
    def setUp(self) -> None:
        self.launcher = load_python(RUN_AGENT, f"run_agent_native_{self._testMethodName}")
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.dyld_checks: list[tuple[str, dict]] = []
        real_trusted = self.launcher._trusted_path

        def trusted(raw, uid, **kwargs):
            # /usr/lib/dyld does not exist on Linux CI; record the check instead.
            if raw == "/usr/lib/dyld":
                self.dyld_checks.append((raw, kwargs))
                return Path(raw)
            return real_trusted(raw, uid, **kwargs)

        self.launcher._trusted_path = trusted

    def write(self, name: str, data: bytes) -> Path:
        path = self.tmp / name
        path.write_bytes(data)
        path.chmod(0o500)
        return path

    def open(self, path: Path, **platform):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return self.launcher._open_binary(path, os.geteuid(), digest, **platform)

    def assert_rejected(self, path: Path, **platform) -> None:
        with self.assertRaises(self.launcher.LauncherError):
            descriptor = self.open(path, **platform)
            os.close(descriptor)


class MachOOnDarwinTest(NativeFormatCase):
    DARWIN = {"system": "Darwin", "machine": "arm64"}

    def test_accepts_thin_arm64_executable_and_checks_system_dyld(self) -> None:
        descriptor = self.open(self.write("buzz-acp", macho_fixture()), **self.DARWIN)
        self.assertEqual(0, os.lseek(descriptor, 0, os.SEEK_CUR))
        os.close(descriptor)
        self.assertEqual(
            [("/usr/lib/dyld", {"executable": True, "root_owned": True})], self.dyld_checks
        )

    def test_rejects_malformed_or_foreign_mach_o(self) -> None:
        cases = {
            "x86_64-slice": macho_fixture(cpu=CPU_TYPE_X86_64),
            "dylib": macho_fixture(file_type=MH_DYLIB),
            "no-lc-main": macho_fixture(entry=None),
            "no-dylinker": macho_fixture(dylinker=None),
            "foreign-dylinker": macho_fixture(dylinker=b"/tmp/dyld"),
            "entry-outside-text": macho_fixture(entry=FIXTURE_SIZE + 0x10),
            "text-not-executable": macho_fixture(text_protection=0x1),
            "legacy-unixthread": macho_fixture(extra_commands=(struct.pack("<II", LC_UNIXTHREAD, 8),)),
            "duplicate-lc-main": macho_fixture(extra_commands=(struct.pack("<IIQQ", LC_MAIN, 24, 0x400, 0),)),
            "commands-past-eof": macho_fixture(commands_size_delta=FIXTURE_SIZE),
            "commands-size-mismatch": macho_fixture(commands_size_delta=8),
            "universal": b"\xca\xfe\xba\xbe" + macho_fixture()[4:],
            "32-bit": b"\xce\xfa\xed\xfe" + macho_fixture()[4:],
            "script": b"#!/bin/sh\nexit 0\n",
        }
        for name, data in cases.items():
            with self.subTest(name):
                self.assert_rejected(self.write(name, data), **self.DARWIN)
        self.assertEqual([], self.dyld_checks)

    def test_rejects_arm64_mach_o_on_an_intel_mac(self) -> None:
        self.assert_rejected(self.write("buzz-acp", macho_fixture()), system="Darwin", machine="x86_64")

    def test_rejects_elf_on_darwin(self) -> None:
        self.assert_rejected(Path("/usr/bin/true"), **self.DARWIN)


class ElfOnLinuxTest(NativeFormatCase):
    def test_linux_keeps_accepting_the_host_elf(self) -> None:
        descriptor = self.open(Path("/usr/bin/true"), system="Linux")
        os.close(descriptor)

    def test_linux_rejects_elf_built_for_another_cpu(self) -> None:
        other = "x86_64" if os.uname().machine == "aarch64" else "aarch64"
        self.assert_rejected(Path("/usr/bin/true"), system="Linux", machine=other)

    def test_linux_rejects_mach_o(self) -> None:
        self.assert_rejected(self.write("buzz-acp", macho_fixture()), system="Linux", machine="arm64")

    def test_other_operating_systems_are_rejected(self) -> None:
        for system in ("FreeBSD", "Windows", ""):
            with self.subTest(system):
                self.assert_rejected(Path("/usr/bin/true"), system=system)


class PathExecFallbackTest(NativeFormatCase):
    def test_path_exec_requires_the_verified_path(self) -> None:
        descriptor = self.open(Path("/usr/bin/true"), system="Linux")
        self.addCleanup(os.close, descriptor)
        with self.assertRaises(self.launcher.LauncherError):
            self.launcher._exec_binary(descriptor, ("true",), {}, None, fd_exec=False)

    def test_path_exec_refuses_a_path_that_names_another_inode(self) -> None:
        original = self.write("buzz-acp", Path("/usr/bin/true").read_bytes())
        descriptor = self.open(original, system="Linux")
        self.addCleanup(os.close, descriptor)
        replacement = self.tmp / "replacement"
        shutil.copy2(original, replacement)
        os.replace(replacement, original)
        with self.assertRaises(self.launcher.LauncherError):
            self.launcher._exec_binary(descriptor, (str(original),), {}, original, fd_exec=False)

    def test_path_exec_runs_the_unchanged_verified_binary(self) -> None:
        code = (
            "import hashlib,importlib.util,os,sys; from pathlib import Path; "
            "s=importlib.util.spec_from_file_location('path_exec',sys.argv[1]); "
            "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); "
            "p=Path(sys.argv[2]); d=hashlib.sha256(p.read_bytes()).hexdigest(); "
            "f=m._open_binary(p,os.geteuid(),d); m._exec_binary(f,(str(p),),{},p,fd_exec=False)"
        )
        completed = subprocess.run(
            [sys.executable, "-I", "-c", code, str(RUN_AGENT), "/usr/bin/true"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=10,
            check=False,
        )
        self.assertEqual(0, completed.returncode, completed.stderr)


class LaunchDaemonTemplateTest(unittest.TestCase):
    DOC = RUN_AGENT.parents[1] / "launchd" / "agent-launchdaemon.md"

    def test_template_runs_the_canonical_launcher_without_secrets(self) -> None:
        text = self.DOC.read_text(encoding="utf-8")
        block = text.split("<!-- template:agent-launchdaemon-plist -->", 1)[1]
        xml = block.split("```xml\n", 1)[1].split("```", 1)[0]
        job = plistlib.loads(xml.encode("utf-8"))
        self.assertEqual(
            [
                "/usr/bin/python3",
                "-I",
                "/Users/<user>/.config/buzz/agents/run-agent.py",
                "<name>",
            ],
            job["ProgramArguments"],
        )
        self.assertEqual("<user>", job["UserName"])
        self.assertEqual({"SuccessfulExit": False}, job["KeepAlive"])
        self.assertEqual(0o077, job["Umask"])
        self.assertNotIn("EnvironmentVariables", job)
        self.assertNotIn("WorkingDirectory", job)
        runtime = (RUN_AGENT.parents[1] / "runtime-setup.md").read_text(encoding="utf-8")
        self.assertIn("(launchd/agent-launchdaemon.md)", runtime)


if __name__ == "__main__":
    unittest.main()
