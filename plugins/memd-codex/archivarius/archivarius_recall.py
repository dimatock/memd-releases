"""Periodic note Recall and an append-only local question set."""

import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.request import Request, urlopen


SCOPE = re.compile(r"[a-z0-9][a-z0-9_:-]*")
NOTE_ROW = re.compile(r"^- `([a-z0-9][a-z0-9_-]*)` \[([^/]+)\/", re.MULTILINE)


def due_scopes(scopes, state, today, interval_days):
    return {scope for scope in scopes
            if today - state.get(scope, {}).get("checked_on", 0) >= interval_days}


def growth_due(previous, current):
    added = len(current - previous)
    return added > 0 and added * 5 >= len(previous)


def recall_inventory(url, token, scope):
    # memd's MCP endpoint is stateless. memctl has no scoped inventory command.
    payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "memory_list", "arguments": {"scope": scope}}}
    request = Request(url + "/mcp", data=json.dumps(payload).encode(), headers={
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    })
    with urlopen(request, timeout=30) as response:
        result = json.load(response).get("result", {})
    content = result.get("content", [])
    if result.get("isError") or len(content) != 1 or content[0].get("type") != "text":
        raise ValueError("индекс зоны недоступен")
    raw = content[0]["text"]
    matches = NOTE_ROW.findall(raw)
    if raw.strip() == "no notes match":
        return {}
    if not matches or any(zone != scope for _, zone in matches):
        raise ValueError("индекс зоны недоступен")
    return {match[1]: row.partition("] — ")[2][:400]
            for row in raw.splitlines() if (match := NOTE_ROW.match(row))}


def question_set(original):
    rows = [row for row in original.splitlines() if row.strip() and not row.lstrip().startswith("#")]
    questions, covered = set(), set()
    for row in rows:
        question, expected = row.split("\t")
        questions.add(question_key(question))
        covered.update(name.strip() for name in expected.split("|"))
    return rows, questions, covered


def question_key(question):
    return " ".join(question.casefold().split())


def valid_question(question, questions):
    return (8 <= len(question) <= 300 and question.endswith("?")
            and question.isprintable() and question_key(question) not in questions)


def append_questions(original, targets, proposals):
    rows, questions, covered = question_set(original)
    required = targets - covered
    additions = []
    for proposal in proposals:
        name, question = proposal["name"], proposal["question"].strip()
        if name not in required or not valid_question(question, questions):
            raise ValueError("предложен недопустимый или повторный вопрос Recall")
        required.remove(name)
        questions.add(question_key(question))
        additions.append(f"{question}\t{name}\n")
    if required:
        raise ValueError("пропущены вопросы к новым заметкам")
    if not additions:
        return original, len(rows), 0
    separator = "\n" if original and not original.endswith("\n") else ""
    return original + separator + "".join(additions), len(rows), len(additions)


def atomic_text(path, content):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as stream:
        stream.write(content)
        temporary = Path(stream.name)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


class RecallRunError(ValueError):
    """The server may still be measuring after the client stopped waiting."""


def command(args, timeout, error):
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"{error}: тайм-аут команды через {timeout} с") from exc
    if proc.returncode:
        detail = (proc.stderr or proc.stdout or "нет вывода").strip()[:2000]
        raise ValueError(f"{error} (exit {proc.returncode}): {detail}")
    if proc.stderr:
        print(proc.stderr.rstrip(), file=sys.stderr, flush=True)
    return proc.stdout


def measure(adapter, scope, path, original, updated, count, added):
    scope_args = ["--kind", "note", "--scope", scope]
    history = json.loads(command([adapter, "recall", "history", *scope_args, "--json"], 180,
                                 "недоступна история Recall"))
    runs = [run for run in history.get("runs") or [] if run.get("finished_at") and not run.get("error")]
    server_count = runs[0]["questions"] + runs[0].get("stale", 0) if runs else 0
    if count < server_count:
        raise ValueError("локальный набор короче последнего серверного; импорт пропущен")
    if count + added == 0:
        return "набор вопросов пока пуст"
    if updated != original:
        atomic_text(path, updated)
    if count + added > server_count:
        command([adapter, "recall", "import", str(path), *scope_args], 180, "не удалось импортировать вопросы Recall")
    try:
        output = command([adapter, "recall", *scope_args, "--k", "3", "--json"], 600,
                         "не удалось замерить Recall")
        run = json.loads(output)
    except (ValueError, OSError) as exc:
        raise RecallRunError(str(exc)) from exc
    if not isinstance(run, dict):
        raise RecallRunError("некорректный результат Recall")
    stale = run.get("stale", 0)
    if (run.get("error") or not run.get("finished_at") or run.get("scope") != scope
            or run.get("questions", 0) + stale != count + added or run.get("k") != 3):
        raise RecallRunError("незавершённый замер или несовпадение набора Recall")
    summary = f"вопросов {run['questions']}, добавлено {added}"
    if stale:
        summary += f", устарело {stale}"
    return summary + (f"; Recall@3: {run['recallk']:.2f}" if run["questions"] else "; нет актуальных вопросов")


def update_scopes(state_path, evals, due, indexes, proposals, adapter, today, *, seed_uncovered=False):
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    results = {}
    uncertain = None
    for scope in sorted(due):
        if uncertain is not None:
            results[scope] = (False, f"замер не запущен: результат предыдущей зоны {uncertain} не подтверждён")
            continue
        if scope not in indexes:
            results[scope] = (False, "индекс зоны недоступен")
            continue
        try:
            path = evals / (scope.replace(":", "-") + ".tsv")
            if path.is_symlink():
                raise ValueError("набор Recall является символической ссылкой")
            original = path.read_bytes().decode() if path.exists() else ""
            baseline = state.get(scope, {}).get("names")
            previous = set(baseline) if baseline is not None else (set() if seed_uncovered else indexes[scope])
            targets = indexes[scope] - previous
            updated, count, added = append_questions(original, targets, proposals.get(scope, []))
            summary = measure(adapter, scope, path, original, updated, count, added)
            state[scope] = {"names": sorted(indexes[scope]), "checked_on": today}
            atomic_text(state_path, json.dumps(state, ensure_ascii=False) + "\n")
            results[scope] = (True, summary)
        except RecallRunError as error:
            results[scope] = (False, str(error))
            uncertain = scope
        except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
            results[scope] = (False, str(error) if isinstance(error, ValueError) else type(error).__name__)
    return results
