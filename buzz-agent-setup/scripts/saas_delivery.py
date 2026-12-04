"""Agent-only cross-machine delivery; no employee session or new worker wrapper."""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import shlex
import stat
import sys
import time

import saas_setup as setup
from session_client import Failure, private_dir, private_read, private_write, read_private_bytes, write_private_bytes

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'references/scripts'))
import nostrkit

IDENTITY_KEYS = ('BUZZ_PRIVATE_KEY', 'BUZZ_ACP_AGENT_OWNER', 'BUZZ_AUTH_TAG')
FIELDS = ('agent_id', 'authentik_user_uid', 'identity_version', 'credential_version', 'realm')
UUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}')
MANIFEST_KEYS = {'schema_version', 'agent_name', 'buzz_pubkey', 'owner_pubkey', 'agent_id', 'authentik_user_uid', 'identity_version', 'credential_version', 'realm', 'deployment_id', 'runtime_instance_id', 'credentials_sha256', 'identity_sha256'}


def identity_values(path):
    values = {}
    for line in read_private_bytes(path).decode().splitlines():
        match = re.fullmatch(r'\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)', line)
        if not match or match[1] not in IDENTITY_KEYS:
            continue
        parts = shlex.split(match[2])
        if match[1] in values or len(parts) != 1:
            raise Failure('worker_env_invalid')
        values[match[1]] = parts[0]
    if set(values) != set(IDENTITY_KEYS):
        raise Failure('buzz_authorization_missing', 7)
    try:
        encoded = values['BUZZ_PRIVATE_KEY']
        key = nostrkit.bech32_decode(encoded, 'nsec') if encoded.startswith('nsec1') else bytes.fromhex(encoded)
        if len(key) != 32 or not 1 <= int.from_bytes(key, 'big') < nostrkit.n:
            raise ValueError()
        pubkey = nostrkit.pubkey_xonly(key).hex()
        proof = json.loads(values['BUZZ_AUTH_TAG'])
        owner = values['BUZZ_ACP_AGENT_OWNER']
        if not re.fullmatch(r'[0-9a-f]{64}', owner) or not isinstance(proof, list) or len(proof) != 4 or proof[:2] != ['auth', owner] or not isinstance(proof[2], str):
            raise ValueError()
        if proof[2] and (not proof[2].isdigit() or int(proof[2]) <= time.time()):
            raise ValueError()
        message = hashlib.sha256(('nostr:agent-auth:' + pubkey + ':' + proof[2]).encode()).digest()
        if not nostrkit.schnorr_verify(message, bytes.fromhex(owner), bytes.fromhex(proof[3])):
            raise ValueError()
        return values, pubkey
    except (ValueError, TypeError, IndexError):
        raise Failure('buzz_identity_mismatch', 6) from None


def identity_bytes(values):
    return ('\n'.join(key + '=' + shlex.quote(values[key]) for key in IDENTITY_KEYS) + '\n').encode()


def check_payload(manifest, raw_credentials, values, pubkey):
    if set(manifest) != MANIFEST_KEYS or manifest['schema_version'] != 1 or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,62}', manifest['agent_name']):
        raise Failure('delivery_manifest_invalid')
    if any(not isinstance(manifest[k], str) or not UUID.fullmatch(manifest[k]) for k in ('agent_id', 'deployment_id', 'runtime_instance_id')):
        raise Failure('delivery_manifest_invalid')
    if pubkey != manifest['buzz_pubkey'] or values['BUZZ_ACP_AGENT_OWNER'] != manifest['owner_pubkey'] or hashlib.sha256(identity_bytes(values)).hexdigest() != manifest['identity_sha256']:
        raise Failure('buzz_identity_mismatch', 6)
    if hashlib.sha256(raw_credentials).hexdigest() != manifest['credentials_sha256']:
        raise Failure('delivery_source_changed', 8)
    credentials = json.loads(raw_credentials)
    allowed = {'schema_version', 'realm', 'agent_id', 'authentik_user_uid', 'username', 'app_password', 'identity_version', 'credential_version', 'expires_at'}
    if set(credentials) != allowed or credentials['schema_version'] != 1 or any(credentials[k] != manifest[k] for k in FIELDS):
        raise Failure('delivery_identity_mismatch', 6)
    if any(type(credentials[k]) is not int or credentials[k] <= 0 for k in ('identity_version', 'credential_version')):
        raise Failure('delivery_manifest_invalid')
    if any(not isinstance(credentials[k], str) or not credentials[k] or len(credentials[k]) > 4096 or any(ord(c) < 32 for c in credentials[k]) for k in ('realm', 'authentik_user_uid', 'username', 'app_password')):
        raise Failure('delivery_source_invalid')
    if type(credentials['expires_at']) not in (int, float) or credentials['expires_at'] <= time.time():
        raise Failure('machine_credential_expired', 4)
    return credentials


def export_bundle(directory, env_file, output_directory):
    directory = private_dir(directory)
    binding = private_read(directory / 'binding.json')
    checkpoint = directory / 'checkpoint.json'
    source = directory / 'credentials.json'
    if binding.get('checkpoint_file') != str(checkpoint) or binding.get('credentials_file') != str(source):
        raise Failure('delivery_source_invalid')
    state = private_read(checkpoint)
    if state.get('phase') != 'ready' or state.get('agent_id') != binding.get('agent_id') or state.get('profile_id') != binding.get('profile_id'):
        raise Failure('setup_incomplete', 7)
    values, pubkey = identity_values(env_file)
    if pubkey != binding['buzz_pubkey'] or binding.get('buzz_key_sha256', hashlib.sha256(values['BUZZ_PRIVATE_KEY'].encode()).hexdigest()) != hashlib.sha256(values['BUZZ_PRIVATE_KEY'].encode()).hexdigest():
        raise Failure('buzz_identity_mismatch', 6)
    raw = read_private_bytes(source)
    if hashlib.sha256(raw).hexdigest() != binding['credentials_sha256']:
        raise Failure('delivery_source_changed', 8)
    manifest = {key: binding[key] for key in FIELDS}
    manifest.update(schema_version=1, agent_name=Path(env_file).stem, buzz_pubkey=pubkey, owner_pubkey=values['BUZZ_ACP_AGENT_OWNER'], deployment_id=state['deployment_id'], runtime_instance_id=state['runtime_instance_id'], credentials_sha256=hashlib.sha256(raw).hexdigest(), identity_sha256=hashlib.sha256(identity_bytes(values)).hexdigest())
    check_payload(manifest, raw, values, pubkey)
    output = private_dir(output_directory)
    if output == directory:
        raise Failure('delivery_output_invalid', 2)
    if any(path.name not in {'delivery.json', 'credentials.json', 'identity.env'} for path in output.iterdir()):
        raise Failure('delivery_output_not_empty', 7)
    for filename, data in [('credentials.json', raw), ('identity.env', identity_bytes(values))]:
        path = output / filename
        if path.exists() and read_private_bytes(path) != data:
            raise Failure('delivery_payload_exists', 7)
        write_private_bytes(path, data)
    # The manifest is published last; an incomplete transport never looks ready.
    if (output / 'delivery.json').exists() and private_read(output / 'delivery.json') != manifest:
        raise Failure('delivery_payload_exists', 7)
    private_write(output / 'delivery.json', manifest)
    return {'exported': True, 'agent_id': manifest['agent_id'], 'buzz_pubkey': pubkey, 'files': ['delivery.json', 'credentials.json', 'identity.env']}


def machine_intent(machine):
    context = {
        'cli': machine.cli.path,
        'config_mode': machine.cli.mode,
        'runtime_environment': {key: value for key, value in machine.env.items() if key.startswith('XDG_') or key == 'SAAS_ACCESS_CONFIG'},
    }
    if machine.cli.mode not in ('managed', 'custom'):
        raise Failure('delivery_intent_changed', 7)
    if machine.cli.mode == 'custom':
        config = Path(machine.env.get('SAAS_ACCESS_CONFIG', ''))
        if not config.is_absolute() or config != config.resolve():
            raise Failure('delivery_intent_changed', 7)
        try:
            fd = os.open(config, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                before = os.fstat(fd)
                if not stat.S_ISREG(before.st_mode) or before.st_size > 1048576:
                    raise Failure('delivery_intent_changed', 7)
                data = os.read(fd, 1048577)
                after = os.fstat(fd)
                if (before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns) or len(data) != before.st_size:
                    raise Failure('delivery_intent_changed', 7)
            finally:
                os.close(fd)
        except OSError:
            raise Failure('delivery_intent_changed', 7) from None
        context['config_sha256'] = hashlib.sha256(data).hexdigest()
    return context


def runtime_env_file(env_file, profile_name):
    """Match the OS-account home used by canonical launcher.launch()."""
    path = Path(env_file)
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,62}', profile_name):
        raise Failure('runtime_env_path_invalid', 2)
    account_home = Path(pwd.getpwuid(os.geteuid()).pw_dir)
    if not account_home.is_absolute():
        raise Failure('runtime_env_path_invalid', 2)
    expected = account_home.resolve() / '.config/buzz/agents' / (profile_name + '.env')
    if not path.is_absolute() or path != path.resolve() or path != expected:
        raise Failure('runtime_env_path_invalid', 2)
    return path


class Receiver:
    def __init__(self, machine, directory, env_file, profile_name):
        self.env_file = runtime_env_file(env_file, profile_name)
        self.machine = machine
        self.root = private_dir(directory)
        self.profile_name = profile_name
        self.checkpoint = self.root / 'delivery-checkpoint.json'

    def run(self, bundle_directory=None, reconcile_profile_id=None):
        lock = self.root / '.delivery.lock'
        prior = lock.exists() or lock.is_symlink()
        fd = os.open(lock, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600:
                raise Failure('private_file_invalid')
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Failure('delivery_in_progress', 7) from None
            # The mutex alone is not evidence of registration. Invalid first
            # transport must be retryable; durable attempt data is fail-closed.
            if not self.checkpoint.exists() and any((self.root / name).exists() for name in ('.delivery-attempt', 'delivery.json', 'binding.json')):
                raise Failure('delivery_checkpoint_missing' if prior else 'delivery_state_exists', 7)
            return self._run(bundle_directory, reconcile_profile_id)
        finally:
            os.close(fd)

    def _run(self, bundle_directory, reconcile_profile_id):
        if bundle_directory is None:
            manifest = private_read(self.root / 'delivery.json')
            raw = read_private_bytes(self.root / 'credentials.json')
            values, pubkey = identity_values(self.env_file)
        else:
            bundle = Path(bundle_directory)
            manifest = private_read(bundle / 'delivery.json')
            raw = read_private_bytes(bundle / 'credentials.json')
            values, pubkey = identity_values(bundle / 'identity.env')
        credentials = check_payload(manifest, raw, values, pubkey)
        if manifest['agent_name'] != self.profile_name:
            raise Failure('delivery_intent_changed', 7)
        intent = {'manifest': manifest, 'profile_name': self.profile_name, 'agent_env': str(self.env_file), 'machine': machine_intent(self.machine)}
        if self.checkpoint.exists():
            state = private_read(self.checkpoint)
            if state.get('intent') != intent:
                raise Failure('delivery_intent_changed', 7)
        else:
            state = {'schema_version': 1, 'intent': intent, 'agent_id': manifest['agent_id']}
        if self.env_file.exists():
            lines = read_private_bytes(self.env_file).decode().splitlines()
            existing = [shlex.split(match[1]) for line in lines if (match := re.fullmatch(r'\s*(?:export\s+)?BUZZ_SAAS_BINDING=(.*)', line))]
            if existing and (len(existing) != 1 or existing[0] != [str(self.root / 'binding.json')]):
                raise Failure('worker_binding_conflict', 7)
            setup.declare_worker(self.env_file, pubkey)
            lines = [line for line in lines if not re.match(r'\s*(?:export\s+)?(?:' + '|'.join(IDENTITY_KEYS) + r')=', line)]
        else:
            private_dir(self.env_file.parent)
            write_private_bytes(self.env_file.with_suffix('.saas-required'), b'required\n')
            lines = []
        state['phase'] = 'receiving'
        write_private_bytes(self.root / '.delivery-attempt', b'attempted\n')
        private_write(self.checkpoint, state)
        private_write(self.root / 'delivery.json', manifest)
        source = self.root / 'credentials.json'
        if source.exists() and read_private_bytes(source) != raw:
            raise Failure('existing_credentials_differ', 8)
        write_private_bytes(source, raw)
        write_private_bytes(self.env_file, ('\n'.join(lines) + '\n').encode() + identity_bytes(values))
        if reconcile_profile_id:
            if state.get('registration') != 'started' or state.get('profile_id'):
                raise Failure('reconciliation_not_required', 2)
            profile = self.machine.lookup(self.profile_name, reconcile_profile_id)
            if profile.get('profile_id') != reconcile_profile_id or profile.get('kind') != 'agent' or profile.get('realm') != manifest['realm'] or profile.get('credentials_file') != str(source):
                raise Failure('machine_profile_mismatch', 6)
            state.update(profile_id=reconcile_profile_id, registration='confirmed')
            private_write(self.checkpoint, state)
        if not state.get('profile_id'):
            if state.get('registration') == 'started':
                raise Failure('profile_registration_outcome_unknown', 7)
            state.update(registration='started', phase='registering')
            private_write(self.checkpoint, state)
            profile = self.machine.add(self.profile_name, manifest['realm'], source)
            if not isinstance(profile.get('profile_id'), str) or not UUID.fullmatch(profile['profile_id']):
                raise Failure('profile_registration_outcome_unknown', 7)
            state.update(profile_id=profile['profile_id'], registration='confirmed')
            private_write(self.checkpoint, state)
        binding = {key: manifest[key] for key in FIELDS}
        binding.update(schema_version=1, checkpoint_file=str(self.checkpoint), buzz_pubkey=pubkey, profile_id=state['profile_id'], profile_name=self.profile_name, credentials_file=str(source), credentials_sha256=hashlib.sha256(raw).hexdigest(), expires_at=credentials['expires_at'])
        state['phase'] = 'verifying'
        private_write(self.checkpoint, state)
        self.machine.verify(binding)
        state['phase'] = 'binding_worker'
        private_write(self.checkpoint, state)
        setup.attach_worker(self.env_file, binding, self.machine, self.root)
        state['phase'] = 'ready'
        private_write(self.checkpoint, state)
        return {'status': 'ready', 'agent_id': manifest['agent_id'], 'profile_id': state['profile_id'], 'binding_file': str(self.root / 'binding.json')}


def run_delivery(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    export = sub.add_parser('export')
    export.add_argument('--directory', type=Path, required=True)
    export.add_argument('--agent-env', type=Path, required=True)
    export.add_argument('--output-directory', type=Path, required=True)
    for command in ('receive', 'recover'):
        item = sub.add_parser(command)
        item.add_argument('--directory', type=Path, required=True)
        item.add_argument('--agent-env', type=Path, required=True)
        item.add_argument('--profile-name', required=True)
        item.add_argument('--cli')
        item.add_argument('--config-mode', choices=('managed', 'custom'), default='managed')
        item.add_argument('--reconcile-profile-id')
        if command == 'receive':
            item.add_argument('--bundle-directory', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'export':
            result = export_bundle(args.directory, args.agent_env, args.output_directory)
        else:
            runtime_env_file(args.agent_env, args.profile_name)
            machine = setup.Machine(args.cli, args.directory, args.config_mode)
            receiver = Receiver(machine, args.directory, args.agent_env, args.profile_name)
            result = receiver.run(getattr(args, 'bundle_directory', None), args.reconcile_profile_id)
        print(json.dumps(result))
        return 0
    except Failure as error:
        print(json.dumps({'error': {'code': error.code}}))
        return error.exit_code
    except (OSError, ValueError, TypeError, KeyError):
        print(json.dumps({'error': {'code': 'delivery_invalid'}}))
        return 3
