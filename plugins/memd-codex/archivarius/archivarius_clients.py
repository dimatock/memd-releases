import json
import os
from pathlib import Path
import re
import subprocess

SUMMARY_PREFIX = 'ИТОГ:'


class ClientConfigurationError(ValueError):
    pass


def parse_jsonc(text):
    strings_or_comments = r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*[\s\S]*?\*/'
    text = re.sub(strings_or_comments, lambda m: m[0] if m[0].startswith('"') else '', text)
    text = re.sub(r'"(?:\\.|[^"\\])*"|,\s*([}\]])',
                  lambda m: m[0] if m[0].startswith('"') else m[1], text)
    return json.loads(text)


def read_jsonc(path):
    return parse_jsonc(path.read_text())


def merge_models(config, saved):
    for key in ('model', 'small_model', 'provider', 'enabled_providers', 'disabled_providers'):
        if key not in saved:
            continue
        if key == 'provider':
            def merge(left, right):
                for name, value in right.items():
                    if isinstance(value, dict) and isinstance(left.get(name), dict):
                        merge(left[name], value)
                    else:
                        left[name] = value
            merge(config.setdefault(key, {}), saved[key])
        else:
            config[key] = saved[key]


def servers_from(values):
    servers = {}
    allowed = {}
    for key, value in values.items():
        if not key.startswith('mcp_servers.'):
            continue
        _, name, *parts = key.split('.')
        field = '.'.join(parts)
        if field in ('command', 'args', 'url', 'enabled_tools'):
            servers.setdefault(name, {})[field] = value
        if len(parts) == 3 and parts[0] == 'tools' and value == 'approve':
            allowed.setdefault(name, []).append(parts[1])
    for name, server in servers.items():
        allowed[name] = server.pop('enabled_tools', allowed.get(name, []))
    # Full audits get bounded local reads. Question generation may have no tools.
    if 'archivarius' in allowed and 'local_files' not in allowed['archivarius']:
        allowed['archivarius'].append('local_files')
    return servers, allowed


def clean_env(env):
    return {key: value for key, value in env.items()
            if key not in ('SSH_AUTH_SOCK', 'SSH_AGENT_PID', 'DOCKER_HOST', 'KUBECONFIG', 'CLAUDECODE')
            and not key.startswith('OPENCODE_')}


def opencode_profile(work, servers, allowed, token, instructions, project=None):
    # Pin the audited CLI contract; a new version must pass isolation verification first.
    version = subprocess.check_output(['opencode', '--version'], text=True, timeout=15).strip()
    if version != '1.19.5':
        raise ClientConfigurationError('OpenCode isolation is verified only for 1.19.5')
    # 1.19.5 always discovers ~/.opencode even with project config disabled.
    if (Path.home() / '.opencode').exists():
        raise ClientConfigurationError('OpenCode isolation requires no ~/.opencode directory')
    if Path('/Library/Application Support/opencode').exists() or Path('/etc/opencode').exists():
        raise ClientConfigurationError('Managed OpenCode configuration requires separate isolation verification')
    profile = work / 'opencode-profile'
    config_dir = profile / 'config/opencode'
    data_dir = profile / 'data/opencode'
    for directory in (config_dir, data_dir, profile / 'state', profile / 'cache'):
        directory.mkdir(parents=True, exist_ok=True)
    config = {'$schema': 'https://opencode.ai/config.json', 'plugin': [], 'instructions': [],
              'autoupdate': False, 'snapshot': False, 'permission': {'*': 'deny'},
              'agent': {'memd-archivarius': {'mode': 'primary', 'prompt': instructions,
                                           'permission': {'*': 'deny'}}}, 'mcp': {}}
    # Import only model/provider settings, never tools, plugins, agents or MCP from the user's config.
    source_dir = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config'))) / 'opencode'
    selected = os.environ.get('MEMD_REVIEW_OPENCODE_PROFILE', '')
    if selected and not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', selected):
        raise ClientConfigurationError('Literal OpenCode profile name required')
    source_data = Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local/share'))) / 'opencode'
    sources = [source_data / 'opencode.json'] + [source_dir / name for name in ('config.json', 'opencode.json', 'opencode.jsonc')]
    if not selected and os.environ.get('OPENCODE_CONFIG'):
        sources.append(Path(os.environ['OPENCODE_CONFIG']))
    if project:
        sources += [project / folder / name for folder in ('', '.opencode')
                    for name in ('opencode.json', 'opencode.jsonc')]
    if selected:
        profile_dir = source_dir / 'profiles' / selected
        profile_sources = [profile_dir / name for name in ('opencode.json', 'opencode.jsonc')]
        if not any(source.is_file() for source in profile_sources):
            raise ClientConfigurationError('Selected OpenCode profile does not exist')
        sources += profile_sources
    else:
        # Inherit only model settings from the caller's active config, never its capabilities.
        current_dir = os.environ.get('OPENCODE_CONFIG_DIR')
        if current_dir:
            sources += [Path(current_dir) / name for name in ('opencode.json', 'opencode.jsonc')]
    for source in sources:
        if source.exists():
            try:
                saved = read_jsonc(source)
            except ValueError:
                raise ClientConfigurationError('Invalid OpenCode JSON/JSONC model configuration') from None
            merge_models(config, saved)
    if not selected and os.environ.get('OPENCODE_CONFIG_CONTENT'):
        saved = parse_jsonc(os.environ['OPENCODE_CONFIG_CONTENT'])
        merge_models(config, saved)
    provider_name, separator, model_name = config.get('model', '').partition('/')
    selected_provider = config.get('provider', {}).get(provider_name, {})
    if selected_provider.get('models') and model_name not in selected_provider['models']:
        raise ClientConfigurationError('OpenCode selected model is absent from the imported provider; select the correct profile')
    for variable in re.findall(r'\{env:([A-Za-z_][A-Za-z0-9_]*)\}', json.dumps(selected_provider)):
        if not os.environ.get(variable):
            raise ClientConfigurationError('OpenCode model environment missing: export ' + variable)
    source_auth = source_data / 'auth.json'
    if source_auth.exists():
        auth = json.loads(source_auth.read_text())
        # wellknown credentials can fetch a remote config, and must never enter this profile.
        auth = {key: value for key, value in auth.items() if value.get('type') in ('api', 'oauth')}
        (data_dir / 'auth.json').write_text(json.dumps(auth))
        (data_dir / 'auth.json').chmod(0o600)
    permission = config['agent']['memd-archivarius']['permission']
    for name, server in servers.items():
        if 'url' in server:
            entry = {'type': 'remote', 'url': server['url'], 'headers': {'Authorization': 'Bearer ' + token}, 'oauth': False}
        else:
            entry = {'type': 'local', 'command': [server['command'], *server.get('args', [])]}
        config['mcp'][name] = {**entry, 'enabled': True, 'timeout': 660000}
        for tool in allowed[name]:
            permission[name + '_' + tool] = 'allow'
    (config_dir / 'opencode.json').write_text(json.dumps(config))
    (config_dir / 'opencode.json').chmod(0o600)
    return {'XDG_CONFIG_HOME': str(profile / 'config'), 'XDG_DATA_HOME': str(profile / 'data'),
            'XDG_STATE_HOME': str(profile / 'state'), 'XDG_CACHE_HOME': str(profile / 'cache'),
            'OPENCODE_CONFIG_DIR': str(config_dir), 'OPENCODE_DISABLE_PROJECT_CONFIG': 'true',
            'OPENCODE_PURE': 'true', 'OPENCODE_DISABLE_AUTOUPDATE': 'true'}, config


def validate_result(result, schema):
    if not isinstance(result, dict) or set(result) != set(schema['properties']):
        raise ValueError('Unexpected audit result fields')
    if type(result['ok']) is not bool or type(result['legacy_complete']) is not bool or not isinstance(result['report'], str):
        raise ValueError('Invalid audit status/report')
    lines = result['report'].strip().splitlines()
    if not lines or not lines[-1].startswith(SUMMARY_PREFIX):
        raise ValueError(f'Audit report lacks final {SUMMARY_PREFIX} line')
    for field in ('pending', 'resolved', 'reopened'):
        if field not in schema['properties']:
            continue
        findings = result[field]
        if not isinstance(findings, list) or len(findings) > 1000:
            raise ValueError('Invalid findings')
        fields = schema['properties'][field]['items']['properties']
        for finding in findings:
            if (not isinstance(finding, dict) or not set(schema['properties'][field]['items']['required']).issubset(finding)
                    or not set(finding).issubset(fields)):
                raise ValueError('Invalid finding fields')
            if not all(isinstance(finding[k], str) and finding[k].strip() for k in ('scope', 'name', 'reason', 'claim_id', 'kind')):
                raise ValueError('Empty finding')
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}', finding['claim_id']) or finding['kind'] not in fields['kind']['enum']:
                raise ValueError('Invalid finding identity/kind')
            if not isinstance(finding['evidence'], list) or not all(isinstance(item, str) for item in finding['evidence']):
                raise ValueError('Invalid finding evidence')
    return result


def run_native(client, values, instructions, prompt, schema, work, env, events, errors, answer, *, recall=False):
    servers, allowed = servers_from(values)
    env = clean_env(env)
    token = env['MEMD_ARCHIVARIUS_TOKEN']
    if client == 'claude':
        mcp = {}
        for name, server in servers.items():
            mcp[name] = ({'type': 'http', 'url': server['url'], 'headers': {'Authorization': 'Bearer ' + token}}
                         if 'url' in server else {'command': server['command'], 'args': server.get('args', [])})
        config = work / 'claude-mcp.json'
        config.write_text(json.dumps({'mcpServers': mcp})); config.chmod(0o600)
        tools = [f'mcp__{name}__{tool}' for name in servers for tool in allowed[name]]
        args = ['claude', '-p', '--permission-mode', 'dontAsk', '--no-session-persistence',
                '--setting-sources', '', '--settings', '{"disableAllHooks":true}', '--strict-mcp-config',
                '--mcp-config', str(config), '--tools', '', '--allowedTools', *tools,
                '--disable-slash-commands', '--system-prompt', instructions]
        args += ['--output-format', 'stream-json', '--verbose'] if recall else ['--output-format', 'json']
        args += ['--json-schema', json.dumps(schema)]
        if not recall:
            args += ['--', prompt]
    else:
        arguments = servers['archivarius']['args']
        project = Path(arguments[arguments.index('--project') + 1])
        additions, _ = opencode_profile(work, servers, allowed, token, instructions, project)
        env.update(additions)
        args = ['opencode', 'run', '--pure', '--print-logs', '--log-level', 'ERROR', '--agent', 'memd-archivarius', '--format', 'json',
                '--dir', str(work), '--', prompt + '\nReturn only a JSON object matching: ' + json.dumps(schema)]
    proc = subprocess.run(args, cwd=work, input=prompt if recall else '', text=True, env=env, stdout=events, stderr=errors,
                          timeout=900 if recall else 5400)
    events.flush()
    if proc.returncode:
        return proc
    raw = Path(events.name).read_text()
    if client == 'claude':
        if recall:
            messages = (json.loads(line) for line in reversed(raw.splitlines()) if line.strip())
            envelope = next((message for message in messages if message.get('type') == 'result'), {})
        else:
            envelope = json.loads(raw)
        if envelope.get('is_error') or envelope.get('subtype') != 'success':
            raise ValueError('Claude audit did not complete')
        result = envelope.get('structured_output')
    else:
        texts = []
        for line in raw.splitlines():
            event = json.loads(line)
            if event.get('type') == 'error':
                raise ValueError('OpenCode audit did not complete')
            if event.get('type') == 'text':
                texts.append(event['part']['text'])
        if not texts:
            raise ValueError('OpenCode returned no audit result')
        result = json.loads(texts[-1])
    answer.write_text(json.dumps(result if recall else validate_result(result, schema), ensure_ascii=False))
    return proc
