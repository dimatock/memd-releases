import json
import os
import shutil
from pathlib import Path
import stat
import sys
import tomllib
from urllib.parse import urlsplit


def owned(path):
    try:
        return path.lstat().st_uid == os.getuid()
    except OSError:
        return False


def contract_in(folder):
    """The server the user's own .memd/config.json in folder names, or ""."""
    contract = folder / ".memd/config.json"
    if not (owned(folder / ".memd") and contract.is_file() and owned(contract)):
        return ""
    try:
        data = json.loads(contract.read_text())
    except (OSError, ValueError) as error:
        raise ValueError(f"{contract}: {error}") from error
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or not url.startswith(("https://", "http://")):
        raise ValueError(f"{contract}: no server url")
    return url.rstrip("/")


def server_origin(value):
    url = value.rstrip("/")
    parsed = urlsplit(url)
    if (parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username is not None
            or parsed.password is not None or parsed.query or parsed.fragment or parsed.path):
        raise ValueError("Configure personal.url as a memd origin without credentials")
    return url


def config_path():
    return Path(os.environ.get('MEMD_ARCHIVARIUS_CONFIG',
                               str(Path.home() / '.config/memd/archivarius.local.toml'))).expanduser()


def load_config(required=False, path=None):
    path = path or config_path()
    try:
        info = path.lstat()
    except FileNotFoundError:
        if required:
            raise ValueError('Create the local archivarius config from docs/archivarius.example.toml') from None
        return {}
    if (not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600
            or info.st_uid != os.getuid() or info.st_size > 65536):
        raise ValueError('Archivarius config must be an owner-only regular file up to 64 KiB')
    try:
        return tomllib.loads(path.read_text())
    except (ValueError, UnicodeError):
        raise ValueError('Invalid local archivarius configuration') from None


def local_path(value):
    if not isinstance(value, str) or not value or any(c in value for c in '\r\n\0'):
        raise ValueError('Configured path must be a nonempty absolute path')
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise ValueError('Configured path must be absolute')
    return path


def memctl_path():
    return Path(shutil.which('memctl') or str(Path.home() / '.local/bin/memctl')).absolute()


def service_hosts(config=None):
    config = load_config() if config is None else config
    hosts = config.get('services', {}).get('endpoints', {})
    if not isinstance(hosts, dict) or set(hosts) - {'jira', 'confluence', 'gitlab'}:
        raise ValueError('Unknown read-only service')
    for url in hosts.values():
        if not isinstance(url, str):
            raise ValueError('Invalid read-only service endpoint')
        parsed = urlsplit(url)
        if (parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password
                or parsed.query or parsed.fragment or parsed.path not in ('', '/')
                or any(c.isspace() for c in url)):
            raise ValueError('Read-only services require HTTPS origins without credentials')
    return {key: value.rstrip('/') for key, value in hosts.items()}


def git_roots(config=None):
    config = load_config(required=True) if config is None else config
    values = config.get('work', {}).get('git_roots', [])
    if not isinstance(values, list) or not values:
        raise ValueError('Explicit work.git_roots allowlist required')
    return [local_path(value).resolve() for value in values]


def adapter_path(name, config=None):
    if name not in ('personal_admin', 'work_admin', 'git_reader', 'services_reader', 'telegram_status_reader'):
        raise ValueError('Unknown local adapter')
    config = load_config(required=True) if config is None else config
    value = config.get('paths', {}).get(name)
    if not value:
        raise ValueError('Configure paths.' + name + ' in the local deployment file')
    return local_path(value)


if __name__ == '__main__':
    try:
        if sys.argv[1:] != ['--git-roots']:
            raise ValueError('Only --git-roots is supported')
        print('\n'.join(map(str, git_roots())))
    except (OSError, ValueError):
        print('Local archivarius Git configuration is unavailable', file=sys.stderr)
        raise SystemExit(2)
