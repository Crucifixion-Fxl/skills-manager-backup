"""Checkpointed employee-to-machine provisioning; no worker is started here."""

import argparse, fcntl, hashlib, json, os, re, shlex, sys, uuid
from pathlib import Path

SECURITY = Path(__file__).resolve().parents[3] / "security"
sys.path.insert(0, str(SECURITY / "agent-identity/scripts"))
from agent_platform import connect, write_credentials
from session_client import (
    CLI,
    Failure,
    private_dir,
    private_read,
    private_write,
    read_private_bytes,
    write_private_bytes,
)


class Machine:
    def __init__(self, cli, directory, config_mode="managed"):
        directory = private_dir(directory)
        root = private_dir(directory / "runtime")
        env = {
            k: os.environ[k]
            for k in ("HOME", "PATH", "LANG", "SSL_CERT_FILE", "SSL_CERT_DIR")
            if k in os.environ
        }
        for key, name in [
            ("XDG_CONFIG_HOME", "config"),
            ("XDG_STATE_HOME", "state"),
            ("XDG_DATA_HOME", "data"),
        ]:
            env[key] = str(private_dir(root / name))
        if config_mode == "custom":
            env["SAAS_ACCESS_CONFIG"] = os.environ.get("SAAS_ACCESS_CONFIG", "")
        self.env = env
        self.cli = CLI(cli, config_mode=config_mode, env=env)

    def add(self, name, realm, source):
        return self.cli.run(
            [
                "profile",
                "add",
                "--name",
                name,
                "--kind",
                "agent",
                "--realm",
                realm,
                "--credentials-file",
                str(source),
            ],
            select=False,
        )["profile"]

    def verify(self, b):
        cli = CLI(
            self.cli.path, b["profile_name"], b["profile_id"], self.cli.mode, self.env
        )
        p = cli.show()
        if (
            p.get("kind") != "agent"
            or p.get("realm") != b["realm"]
            or p.get("credentials_file") != b["credentials_file"]
        ):
            raise Failure("machine_profile_mismatch", 6)
        p = cli.run(["login"])["profile"]
        self.check(p, b)
        p = cli.run(["apps"])["profile"]
        self.check(p, b)
        return True

    def lookup(self, name, profile_id):
        return CLI(self.cli.path, name, profile_id, self.cli.mode, self.env).show()

    @staticmethod
    def check(p, b):
        if (
            p.get("profile_id") != b["profile_id"]
            or p.get("kind") != "agent"
            or p.get("subject_uid") != b["authentik_user_uid"]
            or p.get("agent_id") != b["agent_id"]
            or p.get("identity_version") != b["identity_version"]
            or p.get("credential_version") != b["credential_version"]
        ):
            raise Failure("machine_identity_mismatch", 6)


class Provisioner:
    def __init__(self, platform, machine, directory, profile_name, buzz_pubkey, realm):
        self.platform, self.machine = platform, machine
        self.root = private_dir(directory)
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,63}", profile_name) or not re.fullmatch(
            r"[0-9a-f]{64}", buzz_pubkey
        ):
            raise Failure("binding_input_invalid", 2)
        self.profile_name, self.buzz_pubkey, self.realm = (
            profile_name,
            buzz_pubkey,
            realm,
        )
        self.checkpoint = self.root / "checkpoint.json"

    def save(self, s):
        private_write(self.checkpoint, s)

    def run(self, mode, name, existing_id=None):
        # One process owns all checkpoints, API calls and profile registration.
        lock = self.root / ".setup.lock"
        prior_attempt = lock.exists() or lock.is_symlink()
        fd = os.open(lock, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            if (
                os.fstat(fd).st_uid != os.getuid()
                or os.fstat(fd).st_mode & 0o777 != 0o600
            ):
                raise Failure("setup_lock_invalid")
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Failure("setup_in_progress", 7) from None
            if prior_attempt and not self.checkpoint.exists():
                raise Failure("setup_checkpoint_missing", 7)
            return self._run(mode, name, existing_id)
        finally:
            os.close(fd)

    def _run(self, mode, name, existing_id):
        if mode not in ("create", "link") or mode == "link" and not existing_id:
            raise Failure("setup_mode_invalid", 2)
        expected = {
            "mode": mode,
            "name": name,
            "existing_id": existing_id,
            "profile_name": self.profile_name,
            "buzz_pubkey": self.buzz_pubkey,
            "realm": self.realm,
            "employee_uid": self.platform.employee_uid,
        }
        if self.checkpoint.exists():
            s = private_read(self.checkpoint)
            if s.get("intent") != expected:
                raise Failure("setup_intent_changed", 7)
        else:
            s = {
                "schema_version": 1,
                "intent": expected,
                "deployment_id": str(uuid.uuid4()),
                "runtime_instance_id": str(uuid.uuid4()),
                "idempotency_key": str(uuid.uuid4()),
                "phase": "prepared",
            }
            self.save(s)
        # A resume is not ready until the current claim and current machine login pass.
        s["phase"] = "resuming"
        self.save(s)
        if not s.get("agent_id"):
            if mode == "create":
                result = self.platform.create(
                    name, s["idempotency_key"], self.buzz_pubkey
                )
                s.update(
                    agent_id=result["account"]["agent_id"],
                    operation_id=result["operation"]["operation_id"],
                )
            else:
                s["agent_id"] = existing_id
            self.save(s)
        value = (
            self.platform.wait(s["agent_id"], s["operation_id"])
            if s.get("operation_id")
            else self.platform.describe(s["agent_id"])
        )
        a = value["account"]
        if (
            a.get("status") != "active"
            or not a.get("authentik_user_uid")
            or a.get("authentik_realm") != self.realm
        ):
            raise Failure("agent_not_ready", 7)
        identity = {
            k: a[k]
            for k in (
                "agent_id",
                "authentik_user_uid",
                "identity_version",
                "current_credential_version",
            )
        }
        if s.get("identity") and s["identity"] != identity:
            raise Failure("binding_identity_changed", 8)
        s["identity"] = identity
        self.save(s)
        # Re-authorize every resume, even if the private source already exists.
        credentials = self.platform.claim(
            a, s["deployment_id"], s["runtime_instance_id"]
        )
        source = self.root / "credentials.json"
        write_credentials(source, credentials)
        s["phase"] = "credential_saved"
        self.save(s)
        if not s.get("profile_id"):
            if s.get("registration") == "started":
                raise Failure("profile_registration_outcome_unknown", 7)
            s["registration"] = "started"
            self.save(s)
            p = self.machine.add(self.profile_name, self.realm, source)
            if not isinstance(p.get("profile_id"), str):
                raise Failure("profile_registration_outcome_unknown", 7)
            s["profile_id"] = p["profile_id"]
            s["registration"] = "confirmed"
            self.save(s)
        binding = {
            "schema_version": 1,
            "checkpoint_file": str(self.checkpoint),
            "agent_id": a["agent_id"],
            "authentik_user_uid": a["authentik_user_uid"],
            "identity_version": a["identity_version"],
            "credential_version": a["current_credential_version"],
            "profile_id": s["profile_id"],
            "profile_name": self.profile_name,
            "realm": self.realm,
            "buzz_pubkey": self.buzz_pubkey,
            "credentials_file": str(source),
            "credentials_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "expires_at": credentials["expires_at"],
        }
        self.machine.verify(binding)
        s["phase"] = "verified"
        self.save(s)
        private_write(self.root / "binding.json", binding)
        # Only the outer entry marks ready after the worker env is published.
        self.save(s)
        return binding

    def reconcile(self, profile_id):
        s = private_read(self.checkpoint)
        if s.get("registration") != "started" or s.get("profile_id"):
            raise Failure("reconciliation_not_required", 2)
        cli = CLI(
            self.machine.cli.path,
            self.profile_name,
            profile_id,
            self.machine.cli.mode,
            self.machine.env,
        )
        p = cli.show()
        if (
            p.get("profile_id") != profile_id
            or p.get("kind") != "agent"
            or p.get("realm") != self.realm
            or p.get("credentials_file") != str(self.root / "credentials.json")
        ):
            raise Failure("machine_profile_mismatch", 6)
        s["profile_id"] = profile_id
        s["registration"] = "confirmed"
        self.save(s)


def declare_worker(env_file, buzz_pubkey, binding_file=None):
    env_file = Path(env_file)
    try:
        text = read_private_bytes(env_file).decode()
        lines = text.splitlines()
        values = {}
        for line in lines:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            match = re.fullmatch(
                r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)", line
            )
            if match is None:
                raise ValueError()
            key, raw = match.groups()
            parts = shlex.split(raw.strip())
            if len(parts) > 1 or key in values:
                raise ValueError()
            values[key] = parts[0] if parts else ""
        key = values.get("BUZZ_PRIVATE_KEY", "")
        sys.path.insert(
            0, str(Path(__file__).resolve().parents[1] / "references/scripts")
        )
        import nostrkit

        secret = (
            nostrkit.bech32_decode(key, "nsec")
            if key.startswith("nsec1")
            else bytes.fromhex(key)
        )
        if nostrkit.pubkey_xonly(secret).hex() != buzz_pubkey:
            raise Failure("buzz_identity_mismatch", 6)
    except (ValueError, KeyError, TypeError, AssertionError):
        raise Failure("worker_env_invalid") from None
    if (
        binding_file is not None
        and "BUZZ_SAAS_BINDING" in values
        and (
            not values["BUZZ_SAAS_BINDING"]
            or Path(values["BUZZ_SAAS_BINDING"]).resolve()
            != Path(binding_file).resolve()
        )
    ):
        raise Failure("worker_binding_conflict", 7)
    # Declare intent before login/API calls: all later failures remain fail-closed.
    write_private_bytes(
        env_file.with_suffix(".saas-required"),
        bytes([114, 101, 113, 117, 105, 114, 101, 100, 10]),
    )
    return lines, key


def attach_worker(env_file, binding, machine, root):
    env_file = Path(env_file)
    lines, key = declare_worker(
        env_file, binding["buzz_pubkey"], Path(root) / "binding.json"
    )
    binding.update(
        buzz_key_sha256=hashlib.sha256(key.encode()).hexdigest(),
        cli=machine.cli.path,
        config_mode=machine.cli.mode,
        runtime_environment=machine.env,
    )
    # Never persist the generic PATH/HOME environment in the binding.
    binding["runtime_environment"] = {
        k: v
        for k, v in machine.env.items()
        if k.startswith("XDG_") or k == "SAAS_ACCESS_CONFIG"
    }
    private_write(Path(root) / "binding.json", binding)
    marker = env_file.with_suffix(".saas-required")
    write_private_bytes(marker, b"required\n")
    updates = {
        **binding["runtime_environment"],
        "BUZZ_SAAS_BINDING": str(Path(root) / "binding.json"),
        "SAAS_ACCESS_CLI": machine.cli.path,
        "SAAS_ACCESS_PROFILE": binding["profile_name"],
        "SAAS_ACCESS_EXPECT_PROFILE_ID": binding["profile_id"],
    }
    lines = [
        line
        for line in lines
        if line.split("=", 1)[0].strip().removeprefix("export ").strip() not in updates
    ]
    write_private_bytes(
        env_file,
        (
            "\n".join(lines + [k + "=" + shlex.quote(v) for k, v in updates.items()])
            + "\n"
        ).encode(),
    )


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "prepare":
        from saas_prepare import run_prepare

        return run_prepare(argv[1:])
    if argv and argv[0] in ("export", "receive", "recover"):
        from saas_delivery import run_delivery

        return run_delivery(argv)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cli")
    p.add_argument("--profile")
    p.add_argument("--expect-profile-id")
    p.add_argument("--config-mode", choices=("managed", "custom"), default="managed")
    p.add_argument("--application")
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--profile-name", required=True)
    p.add_argument("--buzz-pubkey", required=True)
    p.add_argument("--realm", required=True)
    p.add_argument("--mode", choices=("create", "link"), required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--agent-id")
    p.add_argument("--agent-env", type=Path, required=True)
    p.add_argument("--reconcile-profile-id")
    a = p.parse_args(argv)
    try:
        declare_worker(a.agent_env, a.buzz_pubkey, a.directory / "binding.json")
        platform = connect(a)
        machine = Machine(a.cli, a.directory, a.config_mode)
        worker = Provisioner(
            platform, machine, a.directory, a.profile_name, a.buzz_pubkey, a.realm
        )
        if a.reconcile_profile_id:
            worker.reconcile(a.reconcile_profile_id)
        binding = worker.run(a.mode, a.name, a.agent_id)
        state = private_read(worker.checkpoint)
        state["phase"] = "binding_worker"
        worker.save(state)
        attach_worker(a.agent_env, binding, machine, worker.root)
        state["phase"] = "ready"
        worker.save(state)
        print(
            json.dumps(
                {
                    "status": "ready",
                    "agent_id": binding["agent_id"],
                    "profile_id": binding["profile_id"],
                    "binding_file": str(worker.root / "binding.json"),
                }
            )
        )
        return 0
    except Failure as e:
        print(json.dumps({"error": {"code": e.code}}))
        return e.exit_code
    except (ValueError, KeyError, TypeError, OSError):
        print('{"error":{"code":"setup_failed"}}')
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
