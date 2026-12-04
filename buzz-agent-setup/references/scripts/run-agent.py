#!/usr/bin/python3
"""Canonical clean launcher for persistent Buzz ACP agents."""

from __future__ import annotations

import hashlib
import importlib.machinery
import json
import os
from pathlib import Path
import pwd
import re
import shlex
import stat
import struct
import subprocess
import time
import sys
from typing import NoReturn


MAX_ENV_BYTES = 4 * 1024 * 1024
MAX_BINARY_BYTES = 128 * 1024 * 1024
# Native buzz-acp formats: ELF on Linux, thin 64-bit arm64 Mach-O on macOS.
ELF_MAGIC = b"\x7fELF"
MACHO_MAGIC_64 = b"\xcf\xfa\xed\xfe"
MACHO_CPU_TYPE_ARM64 = 0x0100000C
MACHO_MH_EXECUTE = 2
MACHO_LC_THREAD = 0x4
MACHO_LC_UNIXTHREAD = 0x5
MACHO_LC_LOAD_DYLINKER = 0xE
MACHO_LC_SEGMENT_64 = 0x19
MACHO_LC_MAIN = 0x80000028
MACHO_VM_PROT_EXECUTE = 0x4
MACHO_DYLINKER = "/usr/lib/dyld"
AGENT_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
ASSIGNMENT = re.compile(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)")
SHA256 = re.compile(r"[0-9a-f]{64}")
REQUIRED = frozenset(
    {
        "BUZZ_RELAY_URL",
        "BUZZ_PRIVATE_KEY",
        "BUZZ_ACP_AGENT_OWNER",
        "BUZZ_ACP_AGENT_COMMAND",
        "BUZZ_ACP_BINARY",
        "BUZZ_ACP_BINARY_SHA256",
        "BUZZ_ACP_RECOVERY_REVISION",
        "BUZZ_ACP_SYSTEM_PROMPT_FILE",
        "BUZZ_RESPONSIBLE_CONFIG",
    }
)
FORBIDDEN = frozenset(
    {
        "BASH_ENV",
        "BASHOPTS",
        "CDPATH",
        "ENV",
        "GCONV_PATH",
        "GLIBC_TUNABLES",
        "GLOBIGNORE",
        "HOME",
        "HOSTALIASES",
        "IFS",
        "LD_PRELOAD",
        "LOGNAME",
        "LOCPATH",
        "MALLOC_TRACE",
        "NLSPATH",
        "NODE_OPTIONS",
        "OLDPWD",
        "PATH",
        "PERL5OPT",
        "PWD",
        "PYTHONHOME",
        "PYTHONPATH",
        "RUBYOPT",
        "RES_OPTIONS",
        "RUN_HOME",
        "RUN_LANG",
        "RUN_LOGNAME",
        "RUN_PATH",
        "RUN_USER",
        "SHELL",
        "SHELLOPTS",
        "SHLVL",
        "USER",
        "TZDIR",
        "_",
    }
)
FORBIDDEN_PREFIXES = ("BASH_FUNC_", "DYLD_", "LD_AUDIT", "LD_LIBRARY_PATH")


# The helper is a required companion file with a fixed import path.
CLAUDE_ADMISSION_SOURCE_SHA256 = "6af1063beec57a89c98a91629e79d26bf5fb300ef68ef897534f0489c769a981"
_HELPER = Path(__file__).parent / "buzz_claude_runtime.py"
_HELPER = _HELPER.absolute()
try:
    if _HELPER.resolve(strict=True) != _HELPER:
        raise OSError("noncanonical runtime helper")
    _parent_meta = _HELPER.parent.lstat()
    if (not stat.S_ISDIR(_parent_meta.st_mode)
            or _parent_meta.st_uid not in {0, os.geteuid()}
            or stat.S_IMODE(_parent_meta.st_mode) & 0o022):
        raise OSError("runtime helper parent must not be writable by others")
    for _entry in (_HELPER, *_HELPER.parents):
        _meta = _entry.lstat()
        if (_meta.st_uid not in {0, os.geteuid()}
                or (stat.S_IMODE(_meta.st_mode) & 0o022
                    and not (stat.S_ISDIR(_meta.st_mode) and _meta.st_mode & stat.S_ISVTX))):
            raise OSError("untrusted runtime helper path")
    if not stat.S_ISREG(_HELPER.lstat().st_mode) or _HELPER.stat().st_size > 65536:
        raise OSError("invalid runtime helper")
    _fd = os.open(_HELPER, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        _before = os.fstat(_fd)
        _body = b""
        while len(_body) <= 65536:
            _chunk = os.read(_fd, min(65536, 65537 - len(_body)))
            if not _chunk:
                break
            _body += _chunk
        _after = os.fstat(_fd)
        _current = _HELPER.lstat()
        _identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
        if (not stat.S_ISREG(_before.st_mode) or _before.st_uid not in {0, os.geteuid()}
                or stat.S_IMODE(_before.st_mode) & 0o022
                or len(_body) > 65536 or len(_body) != _before.st_size
                or _identity(_before) != _identity(_after) or _identity(_after) != _identity(_current)
                or hashlib.sha256(_body).hexdigest() != CLAUDE_ADMISSION_SOURCE_SHA256):
            raise OSError("runtime helper digest or metadata mismatch")
    finally:
        os.close(_fd)
    _reserved = {"buzz_claude_runtime", "buzz_claude_runtime.pyc"} | {
        "buzz_claude_runtime" + suffix for suffix in importlib.machinery.EXTENSION_SUFFIXES
    }
    if ("buzz_claude_runtime" in sys.modules
            or any((_HELPER.parent / name).exists() or (_HELPER.parent / name).is_symlink()
                   for name in _reserved)
            or (_HELPER.parent / "__pycache__").is_symlink()
            or any((_HELPER.parent / "__pycache__").glob("buzz_claude_runtime.*.pyc"))):
        raise OSError("runtime helper import shadow")
except OSError as error:
    raise RuntimeError("runtime helper unavailable or untrusted") from error
sys.dont_write_bytecode = True
sys.path.insert(0, str(_HELPER.parent))
try:
    import buzz_claude_runtime
finally:
    sys.path.pop(0)
if Path(buzz_claude_runtime.__file__) != _HELPER:
    raise RuntimeError("runtime helper import origin mismatch")

LauncherError = buzz_claude_runtime.LauncherError
_trusted_directory_chain = buzz_claude_runtime._trusted_directory_chain
_trusted_path = buzz_claude_runtime._trusted_path
admit_claude_runtime = buzz_claude_runtime.admit_claude_runtime


def _literal(raw: str) -> str:
    if "\x00" in raw or "`" in raw or "$(" in raw or "${" in raw:
        raise LauncherError("env values must be literal")
    lexer = shlex.shlex(raw, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        values = list(lexer)
    except ValueError as error:
        raise LauncherError("env value has invalid quoting") from error
    if not raw and not values:
        return ""
    if len(values) != 1:
        raise LauncherError("env values must contain one literal shell word")
    if "\x00" in values[0]:
        raise LauncherError("env values cannot contain NUL")
    return values[0]


def _read_env(path: Path, uid: int) -> dict[str, str]:
    descriptor: int | None = None
    try:
        if (
            path.resolve(strict=True) != path
            or not _trusted_directory_chain(path.parent, uid)
        ):
            raise LauncherError("env path must be canonical")
        descriptor = os.open(
            path,
            os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0),
        )
        before = os.fstat(descriptor)
        if (
            not stat.S_ISREG(before.st_mode)
            or before.st_uid != uid
            or stat.S_IMODE(before.st_mode) != 0o600
            or before.st_size > MAX_ENV_BYTES
        ):
            raise LauncherError("env must be an owner-only 0600 regular file")
        current = path.lstat()
        if (current.st_dev, current.st_ino) != (before.st_dev, before.st_ino):
            raise LauncherError("env changed while opening")
        chunks: list[bytes] = []
        total = 0
        while total <= MAX_ENV_BYTES:
            chunk = os.read(descriptor, min(1024 * 1024, MAX_ENV_BYTES + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        after = os.fstat(descriptor)
        if (
            total > MAX_ENV_BYTES
            or before.st_dev != after.st_dev
            or before.st_ino != after.st_ino
            or before.st_size != after.st_size
            or after.st_size != total
            or before.st_mtime_ns != after.st_mtime_ns
            or before.st_ctime_ns != after.st_ctime_ns
        ):
            raise LauncherError("env changed or exceeded the size limit")
        current = path.lstat()
        if (current.st_dev, current.st_ino) != (after.st_dev, after.st_ino):
            raise LauncherError("env path changed while reading")
        try:
            text = b"".join(chunks).decode("utf-8")
        except UnicodeDecodeError as error:
            raise LauncherError("env must be UTF-8") from error
    except OSError as error:
        raise LauncherError("env is unavailable or unsafe") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)

    values: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = ASSIGNMENT.fullmatch(line)
        if match is None:
            raise LauncherError("env contains unsupported syntax")
        key, raw = match.groups()
        if (
            key in values
            or key in FORBIDDEN
            or key.startswith(FORBIDDEN_PREFIXES)
            or key.startswith("buzz_")
        ):
            raise LauncherError("env contains a duplicate or forbidden key")
        values[key] = _literal(raw)
    missing = REQUIRED - set(values)
    if missing:
        raise LauncherError("env is missing required keys")
    return values


def _safe_path(raw: str, uid: int) -> str:
    parts: list[str] = []
    for item in raw.split(":"):
        if not item:
            raise LauncherError("safe PATH contains an empty entry")
        resolved = str(_trusted_path(item, uid, directory=True))
        if resolved not in parts:
            parts.append(resolved)
    return ":".join(parts)



def _saas_private_bytes(raw: str, uid: int) -> bytes:
    path = _trusted_path(raw, uid, canonical=True)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_uid != uid or stat.S_IMODE(before.st_mode) != 0o600 or before.st_size > 131072:
            raise LauncherError("SaaS binding/source must be owner-only")
        data = os.read(fd, 131073)
        after = os.fstat(fd)
        if (before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns) or len(data) > 131072:
            raise LauncherError("SaaS binding/source changed")
        return data
    finally:
        os.close(fd)


def verify_saas_binding(env: dict[str, str], home: Path, agent: str, uid: int) -> None:
    """Opt-in identity admission before canonical worker exec; never a new launcher."""
    marker = home / ".config/buzz/agents" / (agent + ".saas-required")
    opted = bool(env.get("BUZZ_SAAS_BINDING"))
    if marker.exists() or marker.is_symlink():
        if _saas_private_bytes(str(marker), uid) != b"required\n" or not opted:
            raise LauncherError("SaaS opt-in requires its registered binding")
    if not opted:
        return
    try:
        b = json.loads(_saas_private_bytes(env["BUZZ_SAAS_BINDING"], uid))
        if b.get("schema_version") != 1 or b.get("profile_id") != env.get("SAAS_ACCESS_EXPECT_PROFILE_ID") or b.get("profile_name") != env.get("SAAS_ACCESS_PROFILE") or b.get("cli") != env.get("SAAS_ACCESS_CLI"):
            raise LauncherError("SaaS profile binding mismatch")
        if hashlib.sha256(env.get("BUZZ_PRIVATE_KEY", "").encode()).hexdigest() != b.get("buzz_key_sha256"):
            raise LauncherError("Buzz identity does not match its SaaS binding")
        checkpoint = json.loads(_saas_private_bytes(b["checkpoint_file"], uid))
        if checkpoint.get("phase") != "ready" or checkpoint.get("agent_id") != b["agent_id"] or checkpoint.get("profile_id") != b["profile_id"]:
            raise LauncherError("SaaS setup is incomplete")
        source_bytes = _saas_private_bytes(b["credentials_file"], uid)
        if hashlib.sha256(source_bytes).hexdigest() != b.get("credentials_sha256"):
            raise LauncherError("SaaS credential source changed")
        source = json.loads(source_bytes)
        if source.get("expires_at", 0) <= time.time():
            raise LauncherError("SaaS machine credential expired")
        for key in ("agent_id", "authentik_user_uid", "identity_version", "credential_version"):
            if source.get(key) != b.get(key):
                raise LauncherError("SaaS source identity mismatch")
        if source.get("realm") != b.get("realm"):
            raise LauncherError("SaaS source realm mismatch")
        binary = _trusted_path(b["cli"], uid, executable=True, canonical=True)
        mode = b.get("config_mode")
        if mode not in ("managed", "custom"):
            raise LauncherError("SaaS runtime mode invalid")
        runtime = b["runtime_environment"]
        if not isinstance(runtime, dict) or any(k not in {"XDG_CONFIG_HOME", "XDG_STATE_HOME", "XDG_DATA_HOME", "SAAS_ACCESS_CONFIG"} for k in runtime):
            raise LauncherError("SaaS runtime environment invalid")
        for key, value in runtime.items():
            if value != env.get(key):
                raise LauncherError("SaaS runtime environment mismatch")
            if key.startswith("XDG_"):
                path = _trusted_path(value, uid, directory=True, canonical=True)
                if stat.S_IMODE(path.stat().st_mode) != 0o700:
                    raise LauncherError("SaaS runtime state must be private")
        process_env = {"HOME": str(home), "PATH": env.get("BUZZ_AGENT_SAFE_PATH", "/usr/bin:/bin"), **runtime}
        base = [str(binary), "--config-mode", mode, "--profile", b["profile_name"], "--expect-profile-id", b["profile_id"]]
        for operation in (["profile", "show"], ["login"], ["apps"]):
            result = subprocess.run(base + operation, env=process_env, capture_output=True, timeout=120)
            if result.returncode or len(result.stdout) > 131072:
                raise LauncherError("SaaS machine authentication failed")
            p = json.loads(result.stdout)["profile"]
            if p.get("profile_id") != b["profile_id"] or p.get("kind") != "agent" or p.get("credentials_file") != b["credentials_file"] or p.get("realm") != b["realm"]:
                raise LauncherError("SaaS machine profile changed")
            if operation != ["profile", "show"]:
                if p.get("subject_uid") != b["authentik_user_uid"] or p.get("agent_id") != b["agent_id"] or p.get("identity_version") != b["identity_version"] or p.get("credential_version") != b["credential_version"]:
                    raise LauncherError("SaaS machine principal changed")
    except LauncherError:
        raise
    except (KeyError, ValueError, TypeError, OSError, subprocess.SubprocessError) as error:
        raise LauncherError("SaaS identity admission failed") from error


def prepare_launch(
    agent: str,
    *,
    home: Path,
    uid: int,
    username: str,
) -> tuple[Path, Path, tuple[str, ...], dict[str, str], str | None]:
    if AGENT_NAME.fullmatch(agent) is None:
        raise LauncherError("invalid agent name")
    home = _trusted_path(str(home), uid, directory=True)
    env = _read_env(home / ".config/buzz/agents" / f"{agent}.env", uid)

    work_root = _trusted_path(str(home / "buzz-agent-work"), uid, directory=True)
    raw_workdir = env.get("AGENT_WORKDIR", str(work_root / agent))
    workdir = _trusted_path(raw_workdir, uid, directory=True)
    if not workdir.is_relative_to(work_root):
        raise LauncherError("agent workdir must stay below the owner work root")
    legacy = workdir / "naturehood"
    if "AGENT_WORKDIR" not in env and (legacy / ".git").exists():
        workdir = _trusted_path(str(legacy), uid, directory=True)
    if not (workdir / ".git").exists():
        raise LauncherError("agent workdir must be a Git checkout")

    raw_path = env.get(
        "BUZZ_AGENT_SAFE_PATH",
        f"{home}/.local/bin:/usr/local/bin:/usr/bin:/bin",
    )
    safe_path = _safe_path(raw_path, uid)

    proxy = _trusted_path(env["BUZZ_ACP_AGENT_COMMAND"], uid, executable=True)
    raw_adapter = env.get("BUZZ_ACP_MEDIA_ADAPTER_COMMAND")
    raw_media_cli = env.get("BUZZ_ACP_MEDIA_BUZZ_CLI")
    media_mode = env.get("BUZZ_ACP_MEDIA_MODE")
    if bool(raw_adapter) != bool(raw_media_cli):
        raise LauncherError("media adapter and Buzz CLI must be configured together")
    if raw_adapter is None and media_mode != "stock_text_only":
        raise LauncherError("stock text-only mode must be explicit")
    if raw_adapter is not None and media_mode is not None:
        raise LauncherError("media mode conflicts with the configured proxy")
    adapter = (
        _trusted_path(raw_adapter, uid, executable=True)
        if raw_adapter is not None
        else proxy
    )
    env["BUZZ_ACP_AGENT_COMMAND"] = str(proxy)
    if raw_adapter is not None and raw_media_cli is not None:
        media_cli = _trusted_path(raw_media_cli, uid, executable=True)
        env["BUZZ_ACP_MEDIA_ADAPTER_COMMAND"] = str(adapter)
        env["BUZZ_ACP_MEDIA_BUZZ_CLI"] = str(media_cli)
    if adapter.name == "claude-agent-acp":
        wrapper_raw = env.get("HARNESS_CLAUDE_WRAPPER")
        config_raw = env.get("CLAUDE_CONFIG_DIR")
        if not wrapper_raw or not config_raw:
            raise LauncherError(
                "Claude adapter requires HARNESS_CLAUDE_WRAPPER and CLAUDE_CONFIG_DIR"
            )
        wrapper, config = admit_claude_runtime(agent, home, uid, wrapper_raw, config_raw)
        configured = env.get("CLAUDE_CODE_EXECUTABLE")
        if configured and _trusted_path(configured, uid, executable=True) != wrapper:
            raise LauncherError("Claude executable and wrapper disagree")
        env["HARNESS_CLAUDE_WRAPPER"] = str(wrapper)
        env["CLAUDE_CODE_EXECUTABLE"] = str(wrapper)
        env["CLAUDE_CONFIG_DIR"] = str(config)
    elif adapter.name == "codex-acp":
        raw_codex_home = env.get("CODEX_HOME")
        raw_codex_path = env.get("CODEX_PATH")
        if not raw_codex_home or not raw_codex_path:
            raise LauncherError("Codex adapter requires CODEX_HOME and CODEX_PATH")
        codex_home = _trusted_path(raw_codex_home, uid, directory=True)
        codex_path = _trusted_path(
            raw_codex_path,
            uid,
            executable=True,
            canonical=True,
        )
        env["CODEX_HOME"] = str(codex_home)
        env["CODEX_PATH"] = str(codex_path)

    configured_binary = env["BUZZ_ACP_BINARY"]
    expected_digest = env["BUZZ_ACP_BINARY_SHA256"]
    if SHA256.fullmatch(expected_digest) is None:
        raise LauncherError("pinned buzz-acp requires a SHA-256")
    binary = _trusted_path(configured_binary, uid, executable=True, canonical=True)

    # Recovery is mandatory for the canonical launcher, not an opt-in feature.
    # The upgrade installs the matching controller/revision; missing migration
    # fails visibly rather than starting an apparently upgraded, unrecoverable Agent.
    if re.fullmatch(r"[0-9a-f]{40}", env["BUZZ_ACP_RECOVERY_REVISION"]) is None:
        raise LauncherError("recovery requires the full loaded release revision")
    recovery_root = home / ".local/state/buzz-recovery"
    recovery_dir = recovery_root / agent / "runtime"
    if env.get("BUZZ_ACP_RECOVERY_DIR", str(recovery_dir)) != str(recovery_dir):
        raise LauncherError("recovery directory must be the canonical per-Agent path")
    for path in (home / ".local", home / ".local/state", recovery_root, recovery_root / agent, recovery_dir):
        if not _trusted_directory_chain(path.parent, uid):
            raise LauncherError("recovery directory ancestor is unsafe")
        path.mkdir(mode=0o700, exist_ok=True)
        _trusted_path(str(path), uid, directory=True, canonical=True)
        if path.is_relative_to(recovery_root):
            info = path.stat()
            if info.st_uid != uid or stat.S_IMODE(info.st_mode) != 0o700:
                raise LauncherError("recovery directory must be owner-only 0700")
    env["BUZZ_ACP_RECOVERY_DIR"] = str(recovery_dir)

    verify_saas_binding(env, home, agent, uid)

    launch_env = dict(env)
    launch_env.update(
        {
            "HOME": str(home),
            "USER": username,
            "LOGNAME": username,
            "SHELL": "/bin/bash",
            "PATH": safe_path,
            "LANG": env.get("LANG", "C.UTF-8"),
            "TERM": "dumb",
            "PWD": str(workdir),
        }
    )
    argv = (str(binary), "--relay-url", env["BUZZ_RELAY_URL"])
    return workdir, binary, argv, launch_env, expected_digest


def _host_binary_format(system: str | None = None) -> str:
    host = os.uname().sysname if system is None else system
    if host == "Linux":
        return "elf"
    if host == "Darwin":
        return "macho"
    raise LauncherError("buzz-acp host platform is unsupported")


def _open_binary(
    path: Path,
    uid: int,
    expected_digest: str | None,
    *,
    system: str | None = None,
    machine: str | None = None,
) -> int:
    binary_format = _host_binary_format(system)
    expected_magic = ELF_MAGIC if binary_format == "elf" else MACHO_MAGIC_64
    descriptor = os.open(
        path,
        os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0),
    )
    try:
        before = os.fstat(descriptor)
        if (
            not stat.S_ISREG(before.st_mode)
            or before.st_uid not in {0, uid}
            or bool(stat.S_IMODE(before.st_mode) & 0o022)
            or not bool(stat.S_IMODE(before.st_mode) & 0o111)
            or before.st_size > MAX_BINARY_BYTES
        ):
            raise LauncherError("buzz-acp binary is unsafe")
        digest = hashlib.sha256()
        total = 0
        magic = b""
        while total <= MAX_BINARY_BYTES:
            chunk = os.read(descriptor, min(1024 * 1024, MAX_BINARY_BYTES + 1 - total))
            if not chunk:
                break
            if not magic:
                magic = chunk[:4]
            digest.update(chunk)
            total += len(chunk)
        after = os.fstat(descriptor)
        if (
            total > MAX_BINARY_BYTES
            or before.st_dev != after.st_dev
            or before.st_ino != after.st_ino
            or before.st_size != after.st_size
            or after.st_size != total
            or before.st_mtime_ns != after.st_mtime_ns
            or before.st_ctime_ns != after.st_ctime_ns
            or (expected_digest is not None and digest.hexdigest() != expected_digest)
        ):
            raise LauncherError("buzz-acp binary changed or failed its digest")
        if magic != expected_magic:
            raise LauncherError("buzz-acp is not a native executable for this host")
        if binary_format == "elf":
            _validate_elf(descriptor, after.st_size, uid, machine=machine)
        else:
            _validate_macho(descriptor, after.st_size, uid, machine=machine)
        os.lseek(descriptor, 0, os.SEEK_SET)
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def _validate_elf(
    descriptor: int, size: int, uid: int, *, machine: str | None = None
) -> None:
    host_machine = os.uname().machine if machine is None else machine
    header = os.pread(descriptor, 64, 0)
    if len(header) != 64 or header[:7] != b"\x7fELF\x02\x01\x01":
        raise LauncherError("buzz-acp must be a 64-bit little-endian ELF")
    try:
        (
            file_type,
            machine,
            version,
            entry_point,
            program_offset,
            _section_offset,
            _flags,
            header_size,
            program_entry_size,
            program_count,
            _section_entry_size,
            _section_count,
            _section_names,
        ) = struct.unpack("<HHIQQQIHHHHHH", header[16:])
    except struct.error as error:
        raise LauncherError("buzz-acp ELF header is invalid") from error
    machine_by_host = {"x86_64": 62, "aarch64": 183}
    expected_machine = machine_by_host.get(host_machine)
    if (
        file_type not in {2, 3}
        or expected_machine is None
        or machine != expected_machine
        or version != 1
        or header_size != 64
        or program_entry_size != 56
        or not 0 < program_count <= 1024
        or program_offset > size
        or program_count * program_entry_size > size - program_offset
    ):
        raise LauncherError("buzz-acp ELF architecture or program table is invalid")
    interpreter: str | None = None
    has_load_segment = False
    entry_in_executable_load = False
    for index in range(program_count):
        entry = os.pread(
            descriptor,
            56,
            program_offset + index * program_entry_size,
        )
        if len(entry) != 56:
            raise LauncherError("buzz-acp ELF program table is truncated")
        kind, flags, offset, virtual, _physical, file_size, memory_size, alignment = (
            struct.unpack("<IIQQQQQQ", entry)
        )
        if kind == 1:
            has_load_segment = True
            if (
                file_size > memory_size
                or offset > size - file_size
                or (
                    alignment not in {0, 1}
                    and (
                        alignment & (alignment - 1)
                        or (offset - virtual) % alignment
                    )
                )
            ):
                raise LauncherError("buzz-acp ELF load segment is invalid")
            if flags & 0x1 and virtual <= entry_point < virtual + memory_size:
                entry_in_executable_load = True
        if kind != 3:
            continue
        if interpreter is not None or file_size < 2 or file_size > 4096 or offset > size - file_size:
            raise LauncherError("buzz-acp ELF interpreter is invalid")
        raw = os.pread(descriptor, file_size, offset)
        if len(raw) != file_size or not raw.endswith(b"\x00") or b"\x00" in raw[:-1]:
            raise LauncherError("buzz-acp ELF interpreter is invalid")
        try:
            interpreter = raw[:-1].decode("utf-8")
        except UnicodeDecodeError as error:
            raise LauncherError("buzz-acp ELF interpreter is invalid") from error
    if interpreter is not None:
        _trusted_path(interpreter, uid, executable=True, root_owned=True)
    if not has_load_segment or not entry_in_executable_load:
        raise LauncherError("buzz-acp ELF entry point is not executable")


def _validate_macho(
    descriptor: int, size: int, uid: int, *, machine: str | None = None
) -> None:
    # Only a thin arm64 MH_EXECUTE with LC_MAIN and the system dyld is admitted;
    # universal (fat) files, x86_64 slices and legacy thread entries are rejected.
    header = os.pread(descriptor, 32, 0)
    if len(header) != 32 or header[:4] != MACHO_MAGIC_64:
        raise LauncherError("buzz-acp must be a thin 64-bit Mach-O")
    cpu_type, _cpu_subtype, file_type, command_count, commands_size, _flags, _reserved = (
        struct.unpack("<IIIIIII", header[4:])
    )
    host_machine = os.uname().machine if machine is None else machine
    if (
        host_machine != "arm64"
        or cpu_type != MACHO_CPU_TYPE_ARM64
        or file_type != MACHO_MH_EXECUTE
        or not 0 < command_count <= 4096
        or commands_size < command_count * 8
        or commands_size > size - 32
    ):
        raise LauncherError("buzz-acp Mach-O architecture or load commands are invalid")
    commands = os.pread(descriptor, commands_size, 32)
    if len(commands) != commands_size:
        raise LauncherError("buzz-acp Mach-O load commands are truncated")
    offset = 0
    entry_offset: int | None = None
    dylinker: str | None = None
    executable_ranges: list[tuple[int, int]] = []
    for _index in range(command_count):
        if offset > commands_size - 8:
            raise LauncherError("buzz-acp Mach-O load commands are truncated")
        command, command_size = struct.unpack_from("<II", commands, offset)
        if command_size < 8 or command_size % 8 or command_size > commands_size - offset:
            raise LauncherError("buzz-acp Mach-O load command size is invalid")
        body = commands[offset:offset + command_size]
        if command == MACHO_LC_SEGMENT_64:
            if command_size < 72:
                raise LauncherError("buzz-acp Mach-O segment is invalid")
            (
                _name, _address, memory_size, file_offset, file_size,
                _max_protection, initial_protection, section_count, _segment_flags,
            ) = struct.unpack_from("<16sQQQQIIII", body, 8)
            if (
                72 + section_count * 80 != command_size
                or file_size > memory_size
                or file_offset > size
                or file_size > size - file_offset
            ):
                raise LauncherError("buzz-acp Mach-O segment is invalid")
            if initial_protection & MACHO_VM_PROT_EXECUTE and file_size:
                executable_ranges.append((file_offset, file_offset + file_size))
        elif command == MACHO_LC_MAIN:
            if entry_offset is not None or command_size < 24:
                raise LauncherError("buzz-acp Mach-O entry point is invalid")
            entry_offset = struct.unpack_from("<Q", body, 8)[0]
        elif command == MACHO_LC_LOAD_DYLINKER:
            if dylinker is not None or command_size < 16:
                raise LauncherError("buzz-acp Mach-O dynamic linker is invalid")
            name_offset = struct.unpack_from("<I", body, 8)[0]
            raw = body[name_offset:] if 12 <= name_offset < command_size else b""
            end = raw.find(b"\x00")
            if end <= 0 or raw[end:].strip(b"\x00"):
                raise LauncherError("buzz-acp Mach-O dynamic linker is invalid")
            try:
                dylinker = raw[:end].decode("utf-8")
            except UnicodeDecodeError as error:
                raise LauncherError("buzz-acp Mach-O dynamic linker is invalid") from error
        elif command in {MACHO_LC_THREAD, MACHO_LC_UNIXTHREAD}:
            raise LauncherError("buzz-acp Mach-O must use LC_MAIN")
        offset += command_size
    if offset != commands_size:
        raise LauncherError("buzz-acp Mach-O load commands size is inconsistent")
    if dylinker != MACHO_DYLINKER:
        raise LauncherError("buzz-acp Mach-O dynamic linker is invalid")
    if entry_offset is None or not any(
        start <= entry_offset < end for start, end in executable_ranges
    ):
        raise LauncherError("buzz-acp Mach-O entry point is not executable")
    _trusted_path(MACHO_DYLINKER, uid, executable=True, root_owned=True)


def _exec_binary(
    descriptor: int,
    argv: tuple[str, ...],
    environment: dict[str, str],
    path: Path | None = None,
    *,
    fd_exec: bool | None = None,
) -> NoReturn:
    if fd_exec is None:
        fd_exec = os.execve in os.supports_fd
    if fd_exec:
        # Keep validation and execution bound to the same verified inode.
        os.execve(descriptor, list(argv), environment)
    else:
        # macOS has no fexecve. Exec the canonical path only while it still names
        # the verified inode. The path and its ancestors already passed the trusted
        # owner/mode checks, so only this uid or root could swap it in between.
        if path is None:
            raise LauncherError("path exec requires the verified buzz-acp path")
        verified = os.fstat(descriptor)
        try:
            current = os.stat(path, follow_symlinks=False)
        except OSError as error:
            raise LauncherError("buzz-acp changed before exec") from error
        identity = lambda value: (
            value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns
        )
        if not stat.S_ISREG(current.st_mode) or identity(current) != identity(verified):
            raise LauncherError("buzz-acp changed before exec")
        os.execve(path, list(argv), environment)
    raise LauncherError("buzz-acp exec unexpectedly returned")


def launch(agent: str) -> NoReturn:
    account = pwd.getpwuid(os.geteuid())
    # CLI activation requires the reviewed read-only companion installation.
    if stat.S_IMODE(_HELPER.lstat().st_mode) != 0o400:
        raise LauncherError("runtime helper must be installed with mode 0400")
    workdir, binary, argv, environment, expected_digest = prepare_launch(
        agent,
        home=Path(account.pw_dir),
        uid=account.pw_uid,
        username=account.pw_name,
    )
    descriptor = _open_binary(binary, account.pw_uid, expected_digest)
    try:
        os.chdir(workdir)
        _exec_binary(descriptor, argv, environment, binary)
    finally:
        os.close(descriptor)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("run-agent: usage: run-agent.py <agent-name>", file=sys.stderr)
        return 2
    try:
        launch(args[0])
    except (LauncherError, OSError):
        print("run-agent: launch contract failed", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
