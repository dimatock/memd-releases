import base64
import gzip
import hashlib
import json
import os
import re
import stat
import zlib
from pathlib import Path


MAX_TEXT_BYTES = 4 * 1024 * 1024
MAX_MANIFESTS = 200
MAX_MANIFEST_BYTES = 128 * 1024


def checkout_path(root, relative):
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('Only paths inside the checkout')
    target = root
    for part in relative.parts:
        if part in ('.git', '.claude', '.codex', '.ssh', '.aws', '.agents', '__pycache__') or part.startswith('.env') or part.endswith(('.pem', '.key')):
            raise ValueError('Private path denied')
        target /= part
        if target.is_symlink():
            raise ValueError('Symlinks denied')
    if not target.resolve().is_relative_to(root):
        raise ValueError('Path outside checkout')
    return target


def evidence_directories(root):
    try:
        config = checkout_path(root, Path('.evidence.json'))
        if not config.is_file() or config.stat().st_size > 32 * 1024:
            return []
        directory = Path(json.loads(config.read_text(encoding='utf-8'))['directory']).expanduser()
        if directory.is_absolute():
            directory = directory.relative_to(root)
        if directory == Path('.'):
            return []
        path = checkout_path(root, directory)
        return [path] if path.is_dir() else []
    except (OSError, ValueError, KeyError, TypeError, RuntimeError):
        return []


def search_evidence(root, subject, query):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}', subject) or len(query) > 160:
        raise ValueError('Expected a single evidence subject and up to 160 query characters')
    prefix = subject.casefold()
    terms = query.casefold().split()
    manifests = []
    for archive in evidence_directories(root):
        if not archive.is_dir():
            continue
        with os.scandir(archive) as subjects:
            for folder in subjects:
                name = folder.name.casefold()
                if name != prefix and not name.startswith((prefix + '-', prefix + '_')):
                    continue
                if not folder.is_dir(follow_symlinks=False):
                    continue
                with os.scandir(folder.path) as runs:
                    for run in runs:
                        if run.name.startswith('.pending-') or not run.is_dir(follow_symlinks=False):
                            continue
                        path = Path(run.path) / 'manifest.json'
                        if path.is_symlink() or not path.is_file():
                            continue
                        manifests.append(path)
                        if len(manifests) > MAX_MANIFESTS:
                            raise ValueError('Too many evidence manifests; use a more specific subject')
    matches = []
    skipped = 0
    for path in sorted(manifests, key=lambda path: (path.parent.name, str(path)), reverse=True):
        try:
            checkout_path(root, path.relative_to(root))
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, 'rb') as src:
                info = os.fstat(src.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_MANIFEST_BYTES:
                    raise ValueError('Invalid manifest size or type')
                data = src.read(MAX_MANIFEST_BYTES + 1)
            if len(data) > MAX_MANIFEST_BYTES:
                raise ValueError('Invalid manifest size')
            manifest = json.loads(data)
            summary = manifest['summary']
            claims = manifest.get('claims', [])
            attachments = manifest.get('attachments', [])
            searchable = ' '.join([summary, *(str(c.get('id', '')) + ' ' + str(c.get('text', '')) for c in claims),
                                   *(a['id'] for a in attachments)]).casefold()
            if not all(term in searchable for term in terms):
                continue
            files = []
            for attachment in attachments[:8]:
                file = Path(attachment['file'])
                if len(file.parts) != 1 or file.name != attachment['file'] or not file.name.endswith(('.txt', '.txt.gz')):
                    continue
                relative = (path.parent / file).relative_to(root)
                checkout_path(root, relative)
                files.append({'id': attachment['id'][:100], 'path': str(relative)})
            matches.append({'manifest': str(path.relative_to(root)), 'summary': summary[:300], 'attachments': files})
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError):
            skipped += 1
    return {'matches': matches[:5], 'truncated': len(matches) > 5, 'skipped': skipped}


def local_files(project, args):
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        raise ValueError('Expected string arguments')
    root = project.resolve()
    if len(args) == 3 and args[0] == 'evidence':
        return search_evidence(root, args[1], args[2])
    if len(args) < 2 or args[0] not in ('list', 'read', 'image'):
        raise ValueError('Use evidence SUBJECT QUERY, list RELATIVE_DIR, image RELATIVE_FILE or read RELATIVE_FILE [START COUNT]')
    relative = Path(args[1])
    target = checkout_path(root, relative)
    if args[0] == 'list':
        if len(args) != 2:
            raise ValueError('list expects one path')
        entries = []
        with os.scandir(target) as scan:
            for entry in scan:
                if len(entries) == 200:
                    return {'entries': sorted(entries), 'truncated': True}
                if not entry.is_symlink():
                    entries.append(entry.name + ('/' if entry.is_dir(follow_symlinks=False) else ''))
        return {'entries': sorted(entries), 'truncated': False}
    if args[0] == 'image' and len(args) != 2:
        raise ValueError('image expects one path')
    if len(args) not in (2, 4):
        raise ValueError('read expects path or path/start/count')
    start, count = (int(args[2]), int(args[3])) if len(args) == 4 else (1, 150)
    if not 1 <= start <= 100000 or not 1 <= count <= 200:
        raise ValueError('Read bounds exceeded')
    fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_TEXT_BYTES:
            raise ValueError('Regular file up to 4 MiB required')
        if args[0] == 'read' and relative.name.endswith('.txt.gz'):
            try:
                with gzip.GzipFile(fileobj=source) as compressed:
                    raw = compressed.read(MAX_TEXT_BYTES + 1)
            except (gzip.BadGzipFile, EOFError, zlib.error) as error:
                raise ValueError('Invalid gzip text file') from error
        else:
            raw = source.read(MAX_TEXT_BYTES + 1)
    if args[0] == 'image':
        suffix = relative.suffix.lower()
        if suffix in ('.jpg', '.jpeg') and raw.startswith(b'\xff\xd8\xff') and raw.endswith(b'\xff\xd9'):
            mime = 'image/jpeg'
        elif suffix == '.png' and raw.startswith(b'\x89PNG\r\n\x1a\n') and raw.endswith(b'IEND\xaeB`\x82'):
            mime = 'image/png'
        else:
            raise ValueError('JPEG or PNG required')
        if len(raw) > MAX_TEXT_BYTES:
            raise ValueError('Image exceeds size limit')
        return {'path': str(relative), 'sha256': hashlib.sha256(raw).hexdigest(),
                'image': {'type': 'image', 'mimeType': mime, 'data': base64.b64encode(raw).decode('ascii')}}
    if b'\0' in raw or len(raw) > MAX_TEXT_BYTES:
        raise ValueError('Bounded UTF-8 text required')
    lines = raw.decode('utf-8').splitlines()
    result = '\n'.join(f'{i + 1}: {lines[i]}' for i in range(start - 1, min(start - 1 + count, len(lines))))
    return {'path': str(relative), 'text': result[:32768], 'total_lines': len(lines), 'sha256': hashlib.sha256(raw).hexdigest(), 'truncated': len(result) > 32768}
