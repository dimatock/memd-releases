import json
import os
import re
import runpy
import shutil
import stat
import urllib.error
import urllib.request
from archivarius_config import adapter_path, load_config, local_path, service_hosts


JIRA_TOOLS = ['jira_get_issue', 'jira_search', 'confluence_get_page', 'confluence_search']
GITLAB_TOOLS = ['get_issue', 'get_merge_request', 'get_commit', 'get_file_contents',
                'get_repository_tree', 'get_pipeline', 'get_pipeline_job_output',
                'get_pipeline_test_report_summary', 'get_pipeline_test_report']


def credentials(path=None):
    config = load_config()
    hosts = service_hosts(config)
    path = path or local_path(config.get('services', {}).get('credentials_file'))
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600 or info.st_uid != os.getuid():
        raise ValueError('Read-only service credentials must be an owner-only regular file')
    if info.st_size > 65536:
        raise ValueError('Invalid read-only service credentials')
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise ValueError('Invalid read-only service credentials')
    for service, item in data.items():
        if service not in hosts or not isinstance(item, dict) or item.get('url') != hosts[service]:
            raise ValueError('Invalid read-only service endpoint')
        if not isinstance(item.get('token'), str) or not item['token'].strip() or any(c in item['token'] for c in '\r\n'):
            raise ValueError('Invalid read-only service credentials')
    return data


def connector_environment(service, data):
    hosts = service_hosts(load_config())
    if any(key not in hosts or item.get('url') != hosts[key] for key, item in data.items()):
        raise ValueError('Read-only service endpoint is not configured')
    allowed = ('PATH', 'HOME', 'TMPDIR', 'LANG', 'LC_ALL', 'SSL_CERT_FILE', 'SSL_CERT_DIR',
               'REQUESTS_CA_BUNDLE', 'CURL_CA_BUNDLE', 'UV_CACHE_DIR', 'UV_TOOL_DIR')
    env = {key: os.environ[key] for key in allowed if key in os.environ}
    if service == 'atlassian':
        for key, prefix in [('jira', 'JIRA'), ('confluence', 'CONFLUENCE')]:
            if key in data:
                env[prefix+'_URL'] = hosts[key]
                env[prefix+'_PERSONAL_TOKEN'] = data[key]['token']
        if 'jira' not in data and 'confluence' not in data:
            raise ValueError('Atlassian read-only credentials unavailable')
        env.update({'READ_ONLY_MODE':'true', 'ENABLED_TOOLS':','.join(JIRA_TOOLS),
                    'MCP_VERBOSE':'false', 'MCP_VERY_VERBOSE':'false', 'MCP_LOGGING_STDOUT':'false'})
        return ['uvx', '--offline', 'mcp-atlassian@0.23.1'], env
    if service == 'gitlab' and 'gitlab' in data:
        env.update({'GITLAB_API_URL': hosts['gitlab']+'/api/v4',
                    'GITLAB_PERSONAL_ACCESS_TOKEN':data['gitlab']['token'],
                    'GITLAB_READ_ONLY_MODE':'true', 'GITLAB_TOOLS':','.join(GITLAB_TOOLS)})
        return ['npx', '--offline', '-y', '@zereight/mcp-gitlab@2.2.1'], env
    raise ValueError('Read-only connector unavailable')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def jira_visibility(issue, comment, data=None):
    if not re.fullmatch(r'[A-Z][A-Z0-9]{1,19}-[0-9]{1,10}', issue) or not re.fullmatch(r'[0-9]{1,12}', comment):
        raise ValueError('Literal issue key and numeric comment ID required')
    data = data or credentials()
    token = data['jira']['token']
    host = service_hosts(load_config()).get('jira')
    if not host or data['jira'].get('url') != host:
        raise ValueError('Jira endpoint is not configured')
    url = host+'/rest/api/2/issue/'+issue+'/comment/'+comment
    request = urllib.request.Request(url, headers={'Authorization':'Bearer '+token, 'Accept':'application/json'})
    # The standard connector's comment model drops visibility. This narrow GET
    # returns that field only; arbitrary URLs, redirects and writes are unavailable.
    with urllib.request.build_opener(NoRedirect).open(request, timeout=10) as response:
        raw = response.read(262145)
    if len(raw) > 262144:
        raise ValueError('Comment response exceeds limit')
    result = json.loads(raw)
    visibility = result.get('visibility')
    if visibility is not None:
        if visibility.get('type') not in ('group', 'role') or not isinstance(visibility.get('value'), str):
            raise ValueError('Unexpected comment visibility')
        visibility = {key:visibility[key] for key in ('type', 'value')}
    return {'issue':issue, 'comment_id':comment, 'visibility':visibility,
            'visibility_field_present':'visibility' in result,
            'note':'An absent field is not evidence of a particular restriction.'}


def telegram_status():
    config = load_config()
    if not config.get('paths', {}).get('telegram_status_reader'):
        return {'available': False, 'reason': 'integration_not_configured', 'execution_verified': False}
    path = adapter_path('telegram_status_reader', config)
    try:
        summary = runpy.run_path(str(path))['telegram_status']()
        if not isinstance(summary, dict) or type(summary.get('available')) is not bool:
            raise ValueError('Invalid status summary')
        return {**summary, 'execution_verified': False}
    except Exception:
        # A site adapter can fail while reading private configuration.
        return {'available': False, 'reason': 'integration_metadata_unavailable', 'execution_verified': False}


def launch(service):
    command, env = connector_environment(service, credentials())
    executable = shutil.which(command[0])
    if executable is None:
        raise ValueError('Read-only connector executable unavailable')
    os.execve(executable, command, env)
