"""Bounded dependencies and observable source checks for pending claims."""

from datetime import datetime, timezone
import hashlib
from itertools import product
from math import prod
import json
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import time

from archivarius_files import checkout_path

# Capture the login home before the runner switches HOME to an isolated profile.
USER_HOME = Path.home()

NAME = re.compile(r'[a-z0-9][a-z0-9_-]*')
SCOPE = re.compile(r'[a-z0-9][a-z0-9_:-]*')
LINK = re.compile(r'\[\[([a-z0-9][a-z0-9_-]*)\]\]')
MAX_NOTES = 64
MAX_BYTES = 4 * 1024 * 1024
CHECK_SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'properties': {
        'outcome': {'type': 'string', 'enum': ['supported', 'missing', 'unavailable', 'owner_decision', 'historical']},
        'summary': {'type': 'string', 'minLength': 1},
        'notes': {'type': 'array', 'maxItems': 32, 'items': {
            'type': 'object', 'additionalProperties': False,
            'properties': {'scope': {'type': 'string'}, 'name': {'type': 'string'}, 'rev': {'type': 'integer', 'minimum': 0}},
            'required': ['scope', 'name', 'rev']}},
        'files': {'type': 'array', 'maxItems': 32, 'items': {
            'type': 'object', 'additionalProperties': False,
            'properties': {'path': {'type': 'string'}, 'status': {'type': 'string', 'enum': ['read', 'missing', 'unavailable']}},
            'required': ['path', 'status']}},
        'discovery': {'type': 'object', 'additionalProperties': False,
            'properties': {'status': {'type': 'string', 'enum': ['checked', 'unavailable']},
                           'query': {'type': 'string'}, 'detail': {'type': 'string', 'minLength': 1}},
            'required': ['status', 'query', 'detail']},
    }, 'required': ['outcome', 'summary', 'notes', 'files', 'discovery'],
}


def valid_check(check):
    if not isinstance(check, dict) or set(check) != set(CHECK_SCHEMA['properties']):
        return False
    if check['outcome'] not in CHECK_SCHEMA['properties']['outcome']['enum'] or not isinstance(check['summary'], str) or not check['summary'].strip():
        return False
    for field in ('notes', 'files'):
        if not isinstance(check[field], list) or len(check[field]) > 32:
            return False
    for row in check['notes']:
        if (not isinstance(row, dict) or set(row) != {'scope', 'name', 'rev'}
                or not isinstance(row['scope'], str) or not SCOPE.fullmatch(row['scope'])
                or not isinstance(row['name'], str) or not NAME.fullmatch(row['name'])
                or type(row['rev']) is not int or row['rev'] < 0):
            return False
    for row in check['files']:
        if (not isinstance(row, dict) or set(row) != {'path', 'status'}
                or not isinstance(row['path'], str) or not row['path']
                or row['status'] not in ('read', 'missing', 'unavailable')):
            return False
    discovery = check['discovery']
    return (isinstance(discovery, dict) and set(discovery) == {'status', 'query', 'detail'}
            and discovery['status'] in ('checked', 'unavailable')
            and isinstance(discovery['query'], str) and isinstance(discovery['detail'], str)
            and bool(discovery['detail'].strip()))


def evidence_path(root, reference):
    if reference.startswith('~/'):
        return USER_HOME / reference[2:]
    return root / reference


def file_state(root, reference, private_roots=()):
    try:
        if '://' in reference:
            return {'state': 'unavailable'}
        path = evidence_path(root, reference)
        path = checkout_path(root, path.relative_to(root) if path.is_absolute() else path)
        if any(path == p or path.is_relative_to(p) for p in private_roots):
            return {'state': 'unavailable'}
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                return {'state': 'unavailable'}
            if info.st_size > MAX_BYTES:
                return {'state': 'oversized', 'size': info.st_size, 'mtime_ns': info.st_mtime_ns}
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            return {'state': 'oversized', 'size': len(data), 'mtime_ns': info.st_mtime_ns}
        return {'state': 'available', 'sha256': hashlib.sha256(data).hexdigest()}
    except FileNotFoundError:
        return {'state': 'missing'}
    except (OSError, ValueError, RuntimeError):
        return {'state': 'unavailable'}


def read_metadata(read, key, deadline):
    # Retry a failed read once within the same snapshot budget. Never retry
    # a successful response with missing metadata or a different owner.
    for attempt, limit in enumerate((15, 30)):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError
        try:
            return read(*key, timeout=min(limit, remaining))
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError, TimeoutError):
            if attempt:
                raise


def dependency_snapshot(project, pending, read, private_roots=(), now=None, access=None):
    snapshot = {'notes': [], 'files': [], 'complete': True}
    if access is not None:
        snapshot['project'] = access['project']
        snapshot['read_scopes'] = sorted(access['read_scopes'])
    if not pending:
        return snapshot
    # Discover unlinked new material once per UTC day without a whole-memory scan.
    snapshot['rediscovery_day'] = datetime.fromtimestamp(time.time() if now is None else now, timezone.utc).date().isoformat()
    root = project.resolve()
    private_roots = [Path(p).expanduser().resolve() for p in private_roots]
    deadline = time.monotonic() + 60
    notes, files = {}, {}
    external = set()
    for claim in pending:
        scope, name = claim['scope'], claim['name']
        check = claim.get('source_check')
        checked = valid_check(check)
        snapshot['complete'] = snapshot['complete'] and checked
        targets = [{'scope': scope, 'name': name}, *(check['notes'] if checked else [])]
        expected_project = None
        for index, target in enumerate(targets):
            if access is not None and index and not expected_project:
                # An unavailable root cannot authorize any dependency reads.
                break
            key = target['scope'], target['name']
            permitted = key[0] == scope if access is None else key[0] in access['read_scopes']
            if (not permitted or not SCOPE.fullmatch(key[0]) or not NAME.fullmatch(key[1])
                    or (key[0] != scope and not expected_project)):
                snapshot['complete'] = False
                continue
            if key not in notes:
                if len(notes) >= MAX_NOTES:
                    snapshot['complete'] = False
                    snapshot['limit'] = 'note count'
                    continue
                row = notes[key] = {'scope': key[0], 'name': key[1]}
                try:
                    current = read_metadata(read, key, deadline)
                    if (not isinstance(current, dict) or current.get('scope') != key[0]
                            or current.get('name', key[1]) != key[1] or not isinstance(current.get('project'), str)):
                        raise ValueError('unavailable note metadata')
                    current = {k: current[k] for k in ('scope', 'project', 'rev', 'updated_at') if k in current}
                    if not current.get('rev') and not current.get('updated_at'):
                        raise ValueError('unversioned note metadata')
                    owner = current['project']
                    if access is not None and owner != access['project']:
                        if not owner or owner != owner.strip():
                            raise ValueError('unknown owner')
                        row['state'] = 'foreign'
                    else:
                        row['current'] = current
                except (TimeoutError, subprocess.TimeoutExpired):
                    row['state'] = 'deadline' if time.monotonic() >= deadline else 'timeout'
                except (OSError, ValueError, KeyError, subprocess.SubprocessError):
                    row['state'] = 'unavailable'
            row = notes[key]
            current = row.get('current')
            if current is None:
                snapshot['complete'] = False
                continue
            if key == (scope, name):
                expected_project = current['project']
            elif current['project'] != expected_project:
                snapshot['complete'] = False
            if 'rev' in target and (not target['rev'] or current.get('rev') is not None and current['rev'] != target['rev']):
                snapshot['complete'] = False
        if access is not None and not expected_project:
            continue
        external.update(s for s in claim.get('evidence', []) if isinstance(s, str) and '://' in s)
        if external:
            snapshot['complete'] = False
        if checked:
            for source in check['files']:
                path = source['path']
                if path not in files:
                    files[path] = file_state(root, path, private_roots)
                state = files[path]['state']
                snapshot['complete'] = snapshot['complete'] and state not in ('unavailable', 'oversized')
                if source['status'] == 'read' and state not in ('available', 'oversized') or source['status'] == 'missing' and state != 'missing':
                    snapshot['complete'] = False
    if external:
        snapshot['unobservable_sources'] = sorted(external)
    snapshot['notes'] = [notes[k] for k in sorted(notes)]
    snapshot['files'] = [{'path': k, **files[k]} for k in sorted(files)]
    return snapshot


def stable_dependencies(before, after):
    if not after.get('notes') and not after.get('files'):
        return True
    if before.get('rediscovery_day') != after.get('rediscovery_day'):
        return False
    for field in ('notes', 'files'):
        def key(row):
            return (row['scope'], row['name']) if field == 'notes' else row['path']
        previous = {key(row): row for row in before.get(field, [])}
        current = {key(row): row for row in after.get(field, [])}
        if any(previous[k] != current[k] for k in previous.keys() & current.keys()):
            return False
    return True


def tool_results(events):
    pending = {}
    for line in events.read_text().splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        if event.get('type') == 'item.completed':
            item = event.get('item', {})
            if item.get('type') == 'command_execution' and item.get('exit_code') == 0 and item.get('aggregated_output'):
                yield 'local_file_command', {'command': item.get('command', '')}, {
                    'isError': False, 'output': item['aggregated_output']}
            if item.get('type') == 'mcp_tool_call' and item.get('status') in ('completed', 'failed'):
                args = item.get('arguments', {})
                tool = item.get('tool', '')
                if tool in ('memory_get', 'memory_search', 'history_search') and item.get('server') != 'memory':
                    continue
                if tool in ('local_files', 'memctl') and item.get('server') != 'archivarius':
                    continue
                result = item.get('result') or {}
                if item.get('status') == 'failed':
                    result = {**result, 'isError': True}
                yield tool, json.loads(args) if isinstance(args, str) else args, result
        elif event.get('type') in ('assistant', 'user'):
            blocks = event.get('message', {}).get('content', [])
            if not isinstance(blocks, list):
                continue
            for block in blocks:
                if block.get('type') == 'tool_use':
                    name = block.get('name', '')
                    if name.startswith(('mcp__memory__', 'mcp__archivarius__')):
                        pending[block['id']] = (name.split('__')[-1], block.get('input', {}))
                elif block.get('type') == 'tool_result' and block.get('tool_use_id') in pending:
                    tool, args = pending.pop(block['tool_use_id'])
                    yield tool, args, {'content': block.get('content', []), 'isError': block.get('is_error', False)}


def same_file(root, left, right):
    if '://' in left or '://' in right:
        return left == right
    return os.path.normpath(evidence_path(root, left)) == os.path.normpath(evidence_path(root, right))


def pdf_read_after_checksum(script, output, path):
    # A checksum mentions the same path. Require a separate PDFKit invocation
    # and its per-document page and character counts, never just a matching name.
    if not isinstance(output, str) or not path.lower().endswith('.pdf'):
        return False
    parts = re.split(r'(?:\n|;|&&)\s*(?=(?:/usr/bin/)?osascript\s)', script, maxsplit=1)
    if len(parts) != 2:
        return False
    args = shlex.split(parts[1])
    if (args[1:4] != ['-l', 'JavaScript', '-e'] or path not in args[5:]
            or not all(arg.lower().endswith('.pdf') for arg in args[5:])
            or 'PDFKit' not in args[4] or 'PDFDocument' not in args[4] or '.string' not in args[4]):
        return False
    return bool(re.search(r'(?m)^' + re.escape(path) + r'[ \t]+[1-9]\d*[ \t]+[1-9]\d*(?=\s|$)', output))


def command_read(root, command, output, path):
    if not isinstance(command, str):
        return False
    try:
        args = shlex.split(command)
        if len(args) == 3 and args[1] in ('-c', '-lc') and Path(args[0]).name in ('sh', 'bash', 'zsh'):
            command = args[2]
            args = shlex.split(command)
        if args and Path(args[0]).name in ('shasum', 'sha256sum'):
            return pdf_read_after_checksum(command, output, path)
    except ValueError:
        return False
    if not args or Path(args[0]).name in ('file', 'stat', 'ls'):
        return False
    if path in command:
        return True
    # A grouped argument alone is insufficient. Require matching per-file output.
    if not isinstance(output, str) or '{' not in command:
        return False
    if Path(args[0]).name not in ('osascript', 'swift', 'python', 'python3', 'pdftotext'):
        return False
    for arg in args[1:]:
        group = re.fullmatch(r'(?:\$PWD/)?([\w./-]*)\{([\w-]+(?:,[\w-]+)+)\}([.\w-]+)', arg)
        if not group:
            continue
        for member in group[2].split(','):
            candidate = group[1] + member + group[3]
            if same_file(root, candidate, path) and re.search(
                    r'(?m)^' + re.escape(str(root / candidate)) + r'(?=\s|$)', output):
                return True
    return False


def attachment_variants(name):
    # Literal alternatives only. Keep unsupported or oversized patterns as one reference.
    parts = re.split(r'\{([\w-]+(?:,[\w-]+)+)\}', name)
    if (len(parts) not in (3, 5) or '://' in name
            or any('{' in part or '}' in part for part in parts[::2])):
        yield name
        return
    groups = [part.split(',') for part in parts[1::2]]
    if prod(map(len, groups)) > 64:
        yield name
        return
    for choices in product(*groups):
        yield parts[0] + ''.join(value + tail for value, tail in zip(choices, parts[2::2]))


def named_attachments(text):
    for inline, link in re.findall(r'`([^`\n]+)`|\]\(([^)\n]+)\)', text):
        name = inline or link
        if not re.search(r'\.(?:pdf|txt|docx|xlsx|csv|json)(?:$|[?#])', name, re.I):
            continue
        if inline and name.lower().endswith('.json') and re.match(r'(?:(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+|/rest/)', name):
            continue
        if inline and re.fullmatch(r'\.[a-z0-9]+', name, re.I):
            continue
        yield from attachment_variants(name)


def attachment_accounted_for(root, name, paths):
    # Aliases apply only to note references. Observed reads must still match the actual path.
    if any(same_file(root, name, path) for path in paths):
        return True
    if '/' in name or '\\' in name:
        return False
    candidates = {name}
    if name.endswith('.txt'):
        candidates.add(name + '.gz')
    matches = {os.path.normpath(evidence_path(root, path)) for path in paths
               if '://' not in path and os.path.basename(path) in candidates}
    return len(matches) == 1


def result_text(response):
    content = response.get('content', [])
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ''
    return '\n'.join(c.get('text', '') for c in content if isinstance(c, dict) and c.get('type') == 'text')


def attachment_read(project, source, state, observations):
    path = source['path']
    photo = Path(path).suffix.lower() in ('.jpg', '.jpeg', '.png')
    for tool, arguments, result in observations:
        if result.get('isError'):
            continue
        if tool == 'local_file_command' and not photo and command_read(project, arguments.get('command'), result.get('output'), path):
            return True
        args = arguments.get('args')
        if (tool != 'local_files' or not isinstance(args, list) or len(args) < 2
                or not isinstance(args[1], str) or not same_file(project, args[1], path)):
            continue
        if args[0] == 'read' and not photo:
            return True
        if args[0] == 'image' and photo and state.get('sha256'):
            try:
                receipt = json.loads(result_text(result))
                # Codex can serialize the entire multimodal MCP response as text.
                if isinstance(receipt, dict) and 'content' in receipt:
                    if receipt.get('isError'):
                        continue
                    receipt = json.loads(result_text(receipt))
            except ValueError:
                continue
            if (isinstance(receipt, dict) and isinstance(receipt.get('path'), str)
                    and same_file(project, receipt['path'], path) and receipt.get('sha256') == state['sha256']):
                return True
    return False


def discovery_denied(observations):
    for tool, args, response in observations:
        if tool != 'memctl' or args.get('args') != ['status'] or response.get('isError'):
            continue
        text = result_text(response)
        if text.lstrip().startswith('{'):
            try:
                payload = json.loads(text)
                if payload.get('exit_code') != 0 or not isinstance(payload.get('stdout'), str):
                    continue
                text = payload['stdout']
            except (ValueError, KeyError, AttributeError):
                continue
        tools = re.search(r'^\s*tools\s+\[([^\]]*)\]', text, re.M)
        if tools and not {'*', 'memory_search', 'history_search'} & set(tools[1].split()):
            return True
    return False


def discovery_observed(observations, claim, query, project, successful):
    if not isinstance(project, str) or not project or not 3 <= len(query.strip()) <= 160:
        return False
    for tool, args, response in observations:
        if successful and response.get('isError'):
            continue
        if (tool in ('memory_search', 'history_search') and args.get('query') == query
                and (args.get('scope') == claim['scope'] or tool == 'history_search' and 'scope' not in args)
                and args.get('project') == project and type(args.get('limit', 8)) is int
                and 0 < args.get('limit', 8) <= 8):
            return True
        argv = args.get('args', [])
        if tool != 'memctl' or not isinstance(argv, list) or argv[:3] != ['review', 'find', claim['name']]:
            continue
        if successful and re.search(r'\b(?:incomplete=[1-9]\d*|truncated=true)\b', result_text(response)):
            continue
        try:
            value = lambda flag: argv[argv.index(flag) + 1]
            since = datetime.fromisoformat(value('--since'))
            until = datetime.fromisoformat(value('--until'))
            if value('--scope') == claim['scope'] and value('--grep') == query and 0 <= (until - since).days <= 7:
                return True
        except (ValueError, IndexError, TypeError):
            continue
    return False


def source_errors(previous, result, events, project, snapshot, discovery_available=False):
    old = {(c['scope'], c['name'], c.get('claim_id', 'legacy')) for c in previous}
    reported = {(c['scope'], c['name'], c.get('claim_id', 'legacy')) for c in [*result['pending'], *result['resolved']]}
    errors = [f'{s}/{n}#{c}: retained claim was not rechecked' for s, n, c in sorted(old - reported)]
    try:
        observations = list(tool_results(events))
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return errors + [f"{c['scope']}/{c['name']}#{c.get('claim_id', 'legacy')}: invalid source event log"
                         for c in [*result['pending'], *result['resolved']]]
    states = {(r['scope'], r['name']): r.get('current') for r in snapshot['notes']}
    failures = {(r['scope'], r['name']): r['state'] for r in snapshot['notes'] if 'state' in r}
    files = {r['path']: r for r in snapshot['files']}
    for claim in [*result['pending'], *result['resolved']]:
        key = claim['scope'], claim['name'], claim.get('claim_id', 'legacy')
        check = claim.get('source_check')
        if key not in old and claim['kind'] in ('needs_evidence', 'historical_report') and check is None:
            continue  # Old clients may introduce findings, but cannot cache them or escalate them.
        prefix = f"{claim['scope']}/{claim['name']}#{key[2]}"
        if not valid_check(check):
            errors.append(prefix + ': source_check required')
            continue
        gets = {(a.get('scope'), a.get('name')): r for t, a, r in observations if t == 'memory_get'}
        expected = {(n['scope'], n['name']) for n in check['notes']}
        revisions = {(n['scope'], n['name']): n['rev'] for n in check['notes']}
        root_key = claim['scope'], claim['name']
        linked = set()
        inventory = []
        required_slots = set()
        full = len(check['files']) == CHECK_SCHEMA['properties']['files']['maxItems']
        missing_attachments = []
        allowed = snapshot.get('read_scopes', [claim['scope']])
        project_key = snapshot.get('project')
        if len(revisions) != len(check['notes']):
            errors.append(prefix + ': duplicate note revision')
        for note_key in expected | {root_key}:
            if revisions.get(note_key) == 0 and check['outcome'] in ('unavailable', 'owner_decision'):
                if note_key != root_key and claim['kind'] != 'resolved':
                    if (project_key and states.get(note_key) and not gets.get(note_key, {}).get('isError')):
                        errors.append(prefix + ': accessible link not checked: ' + note_key[1])
                    continue
            current = states.get(note_key)
            root_current = states.get(root_key)
            if (current is None or root_current is None or current['project'] != root_current['project']
                    or project_key is not None and current['project'] != project_key
                    or not revisions.get(note_key)
                    or current.get('rev') is not None and current['rev'] != revisions.get(note_key)):
                reason = failures.get(note_key) or failures.get(root_key) or snapshot.get('limit')
                errors.append(prefix + ': note revision/project not verified: ' + note_key[1]
                              + (f' ({reason})' if reason else ''))
            if note_key[0] not in allowed or (note_key[0] != claim['scope'] and not project_key):
                errors.append(prefix + ': note outside readable project zones')
                continue
            response = gets.get(note_key)
            if response is None or response.get('isError'):
                errors.append(prefix + ': note read not observed: ' + note_key[1])
                continue
            text = result_text(response)
            if not text:
                errors.append(prefix + ': empty note result')
            if current is not None and (current.get('rev') is None or note_key[0] != claim['scope']) and revisions.get(note_key, 0) > 0:
                header = text.splitlines()[1] if len(text.splitlines()) > 1 else ''
                revision = re.search(r'(?:^| · )rev: ([0-9]+)(?: · |$)', header)
                if (not header.startswith(f'name: {note_key[1]} · scope: {note_key[0]} · ')
                        or revision is None or int(revision[1]) != revisions[note_key]
                        or note_key[0] != claim['scope'] and f'project: {project_key}' not in header.split(' · ')):
                    errors.append(prefix + ': current revision not observed: ' + note_key[1])
            if note_key == root_key:
                linked.update(LINK.findall(text))
            paths = [source['path'] for source in check['files']]
            # Retry diagnostics can leave the review process. Keep paths and signed URLs out.
            names = list(named_attachments(text))
            if full and names:
                for name in names:
                    if attachment_accounted_for(project, name, paths):
                        required_slots.update(i for i, path in enumerate(paths)
                                              if attachment_accounted_for(project, name, [path]))
                inventory.append(f'{note_key[1]} ({len(names)})')
            missing_files = [f'{index} ({"URL" if "://" in name else "local"})'
                             for index, name in enumerate(names, 1)
                             if not attachment_accounted_for(project, name, paths)]
            if missing_files:
                detail = ', '.join(missing_files[:10])
                if len(missing_files) > 10:
                    detail += f', +{len(missing_files) - 10} more'
                missing_attachments.append(prefix + ': named attachments not accounted for in ' + note_key[1]
                              + ': references ' + detail)
        if missing_attachments and full:
            missing_attachments[0] += '; files full; reserve named references first: ' + ', '.join(sorted(inventory))
            if required_slots:
                missing_attachments[0] += f'; recheck previous files at indexes {sorted(required_slots)}'
        errors.extend(missing_attachments)
        # Bare [[name]] links can be satisfied by one unambiguous readable
        # target. Its project, read event and revision are verified above.
        missing = sorted(name for name in linked if (claim['scope'], name) not in expected
                         and sum(k[1] == name for k in expected) != 1)
        if root_key not in expected:
            missing.insert(0, claim['name'])
        if missing:
            errors.append(prefix + ': direct linked notes not accounted for: ' + ', '.join(missing))
        for index, source in enumerate(check['files']):
            state = files.get(source['path'], {}).get('state', 'unavailable')
            if source['status'] == 'read' and state not in ('available', 'oversized') or source['status'] == 'missing' and state != 'missing':
                errors.append(prefix + ': attachment state not verified')
            if source['status'] == 'read' and not attachment_read(project, source, files.get(source['path'], {}), observations):
                errors.append(prefix + f': attachment read not observed: files[{index}]')
        discovery = check['discovery']
        search_project = (states.get(root_key) or {}).get('project')
        if (discovery['status'] == 'checked' and claim['kind'] != 'resolved'
                and not discovery_observed(observations, claim, discovery['query'], search_project, True)):
            errors.append(prefix + ': bounded discovery not observed')
        if (discovery['status'] == 'unavailable' and discovery_available and search_project and claim['kind'] != 'resolved'
                and not discovery_denied(observations)
                and not discovery_observed(observations, claim, discovery['query'], search_project, False)):
            errors.append(prefix + ': discovery limitation has no observed attempt')
        if claim['kind'] == 'resolved' and check['outcome'] not in ('supported', 'historical'):
            errors.append(prefix + ': unsettled evidence cannot close the claim')
        if claim['kind'] == 'needs_evidence' and check['outcome'] == 'supported':
            errors.append(prefix + ': supported claim must be resolved or split')
        if claim['kind'] == 'needs_decision' and check['outcome'] != 'owner_decision':
            errors.append(prefix + ': inaccessible evidence is an access limit, not an owner choice')
    return errors


def retry_feedback(pending, errors):
    """Keep validator diagnostics with the open claim, never as source evidence."""
    result = []
    for claim in pending:
        item = dict(claim)
        item.pop('retry_checks', None)
        prefix = f"{item['scope']}/{item['name']}#{item.get('claim_id', 'legacy')}: "
        checks = [error[len(prefix):] for error in errors if error.startswith(prefix)]
        if checks:
            item['retry_checks'] = checks
        result.append(item)
    return result
