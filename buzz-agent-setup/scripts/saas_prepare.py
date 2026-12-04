"""Prepare one stable Buzz identity and gate it before company setup begins."""

import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import stat
import sys

from session_client import Failure, private_dir, private_read, private_write, read_private_bytes, write_private_bytes


def prepare_identity(name, directory, env_file):
    directory, env_file = Path(directory), Path(env_file)
    if (
        not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,62}', name)
        or env_file.name != name + '.env'
        or not env_file.is_absolute()
        or env_file != env_file.resolve()
        or not directory.is_absolute()
        or directory != directory.resolve()
    ):
        raise Failure('binding_input_invalid', 2)
    directory = private_dir(directory)
    private_dir(env_file.parent)
    state_file = directory / 'identity.json'
    lock_file = directory / '.identity.lock'
    prior = lock_file.exists() or lock_file.is_symlink()
    if env_file.exists() and not state_file.exists() and not prior:
        raise Failure('buzz_identity_exists', 7)
    fd = os.open(lock_file, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600:
            raise Failure('private_file_invalid')
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Failure('identity_preparation_in_progress', 7) from None
        if prior and not state_file.exists():
            raise Failure('buzz_identity_checkpoint_missing', 7)
        intent = {'agent_name': name, 'agent_env': str(env_file)}
        if state_file.exists():
            state = private_read(state_file)
            if state.get('schema_version') != 1 or state.get('intent') != intent:
                raise Failure('buzz_identity_intent_changed', 7)
            if state.get('pubkey_hex') and not env_file.exists():
                raise Failure('buzz_identity_source_missing', 7)
        else:
            state = {'schema_version': 1, 'intent': intent, 'phase': 'prepared'}

        # This marker precedes all key generation and external authorization.
        # A new identity cannot accidentally take the launcher's legacy path.
        write_private_bytes(env_file.with_suffix('.saas-required'), b'required\n')
        private_write(state_file, state)
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'references/scripts'))
        import nostrkit

        if env_file.exists():
            values = []
            for line in read_private_bytes(env_file).decode().splitlines():
                match = re.fullmatch(r'\s*(?:export\s+)?BUZZ_PRIVATE_KEY\s*=(.*)', line)
                if match:
                    values.append(shlex.split(match.group(1)))
            if len(values) != 1 or len(values[0]) != 1:
                raise Failure('worker_env_invalid')
            value = values[0][0]
            key = nostrkit.bech32_decode(value, 'nsec') if value.startswith('nsec1') else bytes.fromhex(value)
        else:
            while True:
                key = secrets.token_bytes(32)
                if 1 <= int.from_bytes(key, 'big') < nostrkit.n:
                    break
            value = nostrkit.bech32_encode('nsec', key)
            write_private_bytes(env_file, ('BUZZ_PRIVATE_KEY=' + shlex.quote(value) + '\n').encode())
        if len(key) != 32 or not 1 <= int.from_bytes(key, 'big') < nostrkit.n:
            raise Failure('worker_env_invalid')
        pubkey = nostrkit.pubkey_xonly(key).hex()
        if state.get('pubkey_hex') and state['pubkey_hex'] != pubkey:
            raise Failure('buzz_identity_mismatch', 6)
        state.update(phase='identity_prepared', pubkey_hex=pubkey, npub=nostrkit.bech32_encode('npub', bytes.fromhex(pubkey)))
        private_write(state_file, state)
        return {'status': 'identity_prepared', 'agent_name': name, 'pubkey_hex': pubkey, 'npub': state['npub'], 'agent_env': str(env_file), 'company_identity': 'pending'}
    except (ValueError, UnicodeError):
        raise Failure('worker_env_invalid') from None
    finally:
        os.close(fd)


def run_prepare(argv):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--agent-name', required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--agent-env', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(prepare_identity(args.agent_name, args.directory, args.agent_env)))
        return 0
    except Failure as error:
        print(json.dumps({'error': {'code': error.code}}))
        return error.exit_code
    except OSError:
        print(json.dumps({'error': {'code': 'identity_preparation_failed'}}))
        return 3
