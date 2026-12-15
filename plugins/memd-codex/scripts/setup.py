"""Local setup checks. Invoke with python3 -I from the target project."""
from functools import cache
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
from urllib.parse import urlsplit

if sys.version_info < (3, 9):
    sys.exit("setup requires Python 3.9+")


@cache
def codex_parser():
    if sys.version_info >= (3, 11):
        import tomllib
        return tomllib
    # Isolated mode excludes the script directory. Only use the bundled parser.
    vendor = Path(__file__).resolve().parent / "vendor"
    if not (vendor / "tomli/__init__.py").is_file():
        sys.exit("Missing bundled Tomli. Reinstall the Codex plugin.")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(vendor))
    try:
        import tomli
        return tomli
    except ImportError:
        sys.exit("Invalid bundled Tomli. Reinstall the Codex plugin.")
    finally:
        sys.path.pop(0)


CONTRACT = Path(".memd/config.json")
CLAUDE = Path(".claude/settings.local.json")
CODEX = Path(".codex/config.toml")
FLAGS = ("history", "personalScope", "readOnly")
EVENTS = ("SessionStart", "PreToolUse", "PreCompact", "SessionEnd")
SWITCH = (("features", "memories"), ("memories", "use_memories"), ("memories", "generate_memories"))


def require(ok, reason="invalid input"):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate key")
    return result


def invalid_number(_):
    raise ValueError("invalid number")


def read(path):
    require(not path.parent.is_symlink() and not path.is_symlink(), "unsafe path")
    if not path.exists():
        return None
    info = path.stat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= 2**20, "unsafe file")
    return path.read_bytes()


def parse(path, data):
    if data is None:
        return {}
    text = data.decode("utf-8-sig")
    if path == CODEX:
        return codex_parser().loads(text)
    result = json.loads(text, object_pairs_hook=unique, parse_constant=invalid_number)
    require(isinstance(result, dict))
    return result


def contract(obj):
    require(set(obj) <= {"version", "url", "scope", "project", *FLAGS})
    require(type(obj.get("version")) is int and obj["version"] == 1)
    for field in ("project", "scope", "url"):
        value = obj.get(field)
        require(isinstance(value, str) and 0 < len(value) <= 512 and value == value.strip()
                and value.isprintable())
    raw = obj["url"].rstrip("/")
    url = urlsplit(raw)
    require(url.scheme in ("http", "https") and url.hostname and url.username is None
            and not re.search(r"[\s?#\\]", raw) and not raw.endswith("/mcp"))
    require(url.port != 0 and not re.search(r"%(?![0-9a-fA-F]{2})", raw))
    require(all(type(obj.get(k, False)) is bool for k in FLAGS))
    return {**dict.fromkeys(FLAGS, False), **obj, "url": raw}


def inspect(client):
    data = read(CONTRACT)
    config = contract(parse(CONTRACT, data)) if data is not None else {}
    journal = Path(".memd/setup-transfer.json")
    require(not journal.is_symlink())
    result = {"contract": bool(config), "journal": journal.is_file()}
    result.update({k: config[k] for k in FLAGS if config})
    if client == "codex":
        settings = parse(CODEX, read(CODEX))
        servers = settings.get("mcp_servers", {})
        memory = servers.get("memory", {})
        hooks = Path(".codex/hooks.json")
        events = parse(hooks, read(hooks)).get("hooks", {})
        result.update(
            memory="memory" in servers, review="memd_review" in servers,
            endpoint_matches=bool(config) and memory.get("url") == config["url"] + "/mcp",
            helper_present=bool(memory.get("http_headers_helper")),
            stdio="command" in memory,
            proxy_args=memory.get("args") == ["mcp-proxy"],
            project_cwd=memory.get("cwd") == str(Path.cwd()),
            tool_filters=any(k in memory for k in ("enabled_tools", "disabled_tools")),
            native_off=all(settings.get(section, {}).get(k) is False for section, k in SWITCH),
            hook_event_counts={k: len(events.get(k, [])) for k in EVENTS},
        )
    elif client == "claude":
        for path in (CLAUDE, Path(".claude/settings.json")):
            settings = parse(path, read(path))
            rules = settings.get("permissions", {})
            allow = rules.get("allow", [])
            require(isinstance(allow, list))
            result[path.name] = {
                "native_off": settings.get("autoMemoryEnabled") is False,
                "allow_missing": [k for k in ("ToolSearch", "mcp__memory__*") if k not in allow],
                "restrictions": bool(rules.get("deny") or rules.get("ask")),
                "hooks": bool(settings.get("hooks")),
            }
    return result


def update_contract(before, wanted, changes):
    if before is None:
        return (json.dumps(wanted, indent=2, ensure_ascii=False) + "\n").encode()
    if not changes:
        return before
    # The validated v1 contract is flat. Replace only the changed value spans.
    text = before.decode()
    decoder = json.JSONDecoder()
    pos = text.index("{") + 1
    pending = set(changes)
    edits = []
    for _ in parse(CONTRACT, before):
        pos = re.compile(r"[\s,]*").match(text, pos).end()
        key, pos = decoder.raw_decode(text, pos)
        pos = re.compile(r"\s*:\s*").match(text, pos).end()
        _, end = decoder.raw_decode(text, pos)
        if key in pending:
            edits.append((pos, end, json.dumps(wanted[key], ensure_ascii=False)))
            pending.remove(key)
        pos = end
    for key in sorted(pending):
        edits.append((pos, pos, ', "' + key + '": true'))
    for start, end, value in reversed(edits):
        text = text[:start] + value + text[end:]
    return text.encode()


def disable_native(path, data):
    old = parse(path, data)
    text = (data or b"").decode()
    newline = "\r\n" if "\r\n" in text else "\n"
    if path == CLAUDE:
        if old.get("autoMemoryEnabled") is False:
            return data
        if data is None:
            return b'{"autoMemoryEnabled": false}\n'
        if "autoMemoryEnabled" in old:
            text, n = re.subn(r'("autoMemoryEnabled"\s*:\s*)true\b', r'\1false', text)
            require(n == 1)
        else:
            pos = text.index("{") + 1
            text = text[:pos] + '"autoMemoryEnabled": false' + ("," if old else "") + text[pos:]
        old["autoMemoryEnabled"] = False
    else:
        for section, key in SWITCH:
            table = old.setdefault(section, {})
            if table.get(key) is False:
                continue
            header = re.search(r"(?m)^\s*\[" + section + r"\][ \t]*(?:#[^\r\n]*)?\r?$", text)
            if not header:
                text += (newline if text else "") + "[" + section + "]" + newline
                pos = len(text)
            else:
                pos = text.find("\n", header.end())
                if pos < 0:
                    text += newline
                    pos = len(text)
                else:
                    pos += 1
            if key in table:
                end = re.search(r"(?m)^[ \t]*\[", text[pos:])
                stop = pos + end.start() if end else len(text)
                part, n = re.subn(r"(?m)^([ \t]*" + key + r"[ \t]*=[ \t]*)true\b",
                                  r"\1false", text[pos:stop])
                require(n == 1)
                text = text[:pos] + part + text[stop:]
            else:
                text = text[:pos] + key + " = false" + newline + text[pos:]
            table[key] = False
    candidate = text.encode()
    require(parse(path, candidate) == old, "unrelated change")
    return candidate


def save(path, before, after):
    path.parent.mkdir(exist_ok=True, mode=0o700)
    require(read(path) == before, "changed")
    mode = stat.S_IMODE(path.stat().st_mode) if before is not None else 0o600
    out = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    tmp = Path(out.name)
    try:
        with out:
            out.write(after)
        tmp.chmod(mode)
        require(read(path) == before, "changed")
        os.replace(tmp, path)
        require(read(path) == after, "verification failed")
    finally:
        tmp.unlink(missing_ok=True)


def run(args):
    require(len(args) in (2, 4))
    action, client = args[:2]
    require(client in ("claude", "codex", "kimi"))
    if client == "codex":
        codex_parser()  # Fail before any write, even on a fresh install.
    if action == "inspect":
        require(len(args) == 2)
        return inspect(client)
    require(action in ("contract", "native-off") and (len(args) == 2 or args[2] == "--apply"))
    if action == "native-off" and client == "kimi":
        return {"changes": [], "applied": False}
    path = CONTRACT if action == "contract" else (CLAUDE if client == "claude" else CODEX)
    before = read(path)
    if action == "contract":
        raw = sys.stdin.buffer.read(65537)
        require(len(raw) <= 65536)
        request = parse(path, raw)
        require(all(k in request for k in FLAGS))
        wanted = contract(request)
        current = contract(parse(path, before)) if before is not None else {}
        changes = [k for k, v in wanted.items() if current.get(k) != v]
        after = update_contract(before, wanted, changes)
        require(contract(parse(path, after)) == wanted)
    else:
        after = disable_native(path, before)
        changes = ["native-memory"] if before != after else []
    result = {"changes": changes, "applied": False}
    if changes:
        # Bind the apply step to the exact preview, including intervening user edits.
        digest = hashlib.sha256()
        for item in (str(path).encode(), str(Path.cwd()).encode(), before, after):
            digest.update(hashlib.sha256(item).digest() if item is not None else bytes(32))
        preview = digest.hexdigest()[:24]
        if len(args) == 2:
            result["preview"] = preview
        else:
            require(args[3] == preview, "preview changed")
            save(path, before, after)
            result["applied"] = True
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(run(sys.argv[1:])))
    except (ValueError, OSError, TypeError, AttributeError, RecursionError, OverflowError):
        sys.exit("STOP: validation failed. Preserve current settings. Check for invalid, unsafe or changed input.")
