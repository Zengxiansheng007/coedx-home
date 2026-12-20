"""Pin the host's complete business inventory before draft or review."""
import hashlib
import json
import re
from copy import deepcopy
from pathlib import Path


def _index(document):
    index = {}
    for row in document["items"]:
        key = row["id"]
        if not key.strip() or key in index or not row["locator"].strip():
            raise ValueError(f"重复或无定位的条目 {key}")
        index[key] = row
    return index


def _snapshot(source):
    result = deepcopy(source)
    for report in result.get("reports", []):
        if report.setdefault("version", result["version"]) != result["version"]:
            raise ValueError(f"报告版本不符 {report['id']}")
        path = Path(report["path"]).resolve()
        report["path"] = str(path)
        try:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as error:
            raise ValueError(f"报告不可读 {report['id']}") from error
        if report.setdefault("sha256", digest) != digest:
            raise ValueError(f"报告内容变化 {report['id']}")
    return result


def _inventory(current, baseline):
    now = _index(current)
    old = _index(baseline) if baseline else {}
    retired = current.get("retired", {})
    if not set(retired) <= old.keys() - now.keys():
        raise ValueError("废弃决定与新旧条目不符")
    rows = []
    for key in [*now, *(k for k in old if k not in now)]:
        item, previous = now.get(key, {}), old.get(key, {})
        before, after = previous.get("rule"), item.get("rule")
        gap = item.get("pending")
        missing = [k for k, reason in item.get("depends_on", {}).items() if k not in now or not reason.strip()]
        if missing:
            gap = "直接依赖缺失或缺少依据 " + "、".join(missing)
        elif previous and not before:
            gap = "旧版原文不可读，无法核实变化"
        elif not item and not retired.get(key):
            gap = "未见旧项，需确认暂留或废弃"
        elif item and not after:
            gap = "本版原文不可读"
        if gap:
            state = "待确认"
        elif not item:
            state = "废弃"
        elif not previous:
            state = "新增"
        elif before != after or previous.get("depends_on", {}) != item.get("depends_on", {}):
            state = "变更"
        else:
            state = "未变"
        rows.append(dict(id=key, locator=(item or previous)["locator"], before=before, after=after,
                         status=state, gap=gap, reason=retired.get(key) or item.get("reason"), impact={}))
    changes = {row["id"] for row in rows if row["status"] != "未变"}
    for row in rows:
        key = row["id"]
        dependencies = {**old.get(key, {}).get("depends_on", {}), **now.get(key, {}).get("depends_on", {})}
        row["impact"] = {k: reason for k, reason in dependencies.items() if k in changes}
    return rows


def reopen(directory):
    root = Path(directory)
    raw = (root / "task.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != (root / "task.sha256").read_text(encoding="ascii"):
        raise ValueError("任务内容变化，请重新核实选区和授权")
    task = json.loads(raw)
    for document in (task["current"], task["baseline"]):
        if document:
            _snapshot(document)
    return task


def _mode(request):
    if not request.strip():
        raise ValueError("缺少业务请求")
    read_only = bool(re.search(r"只评|仅评|评审|复审|只读|不写|不改|不修改|不要改|不出稿|不动|审阅", request))
    if "增量" in request or "维护" in request:
        return "incremental", read_only
    if re.search(r"变更|改动|修改部分|改过|变化|差异", request) and "全量" not in request:
        return "changes", read_only
    return "full", read_only


def decisions(scope, dialogue):
    """Replay original Q&A lines at the same seam as draft_handoff, without dispatch."""
    if not dialogue:
        return []
    lines = Path(dialogue["qa"]).read_text(encoding="utf-8-sig").splitlines()
    matching = []
    for row in dialogue["decisions"]:
        if (row["task"], row["version"], row["scope"]) != (
                scope["object"], scope["version"], scope["selection"]):
            continue
        first, last = row["lines"]
        if (not 1 <= first <= last <= len(lines) or not row["quote"].strip()
                or row["quote"] != "\n".join(lines[first-1:last])):
            raise ValueError("问答定位或原文不符")
        matching.append(row)
    return matching


def _history(query, scope):
    if not callable(query):
        raise ValueError("缺少现场查询")
    result = query(deepcopy(scope))
    if (not isinstance(result, dict) or result.get("requested_scope") != scope
            or not result.get("scope") or not isinstance(result.get("hits"), list)
            or result.get("actions_taken") != 0):
        raise ValueError("查询范围、返回或只读状态不符")
    return result


def open_task(request, current, directory, *, query, baseline=None, dialogue=()):
    """Capture one task. No authorization here creates a draft or runs a case."""
    current = _snapshot(current)
    baseline = _snapshot(baseline) if baseline else None
    scope = {name: current[name] for name in ("object", "version", "module", "kind")}
    if not all(scope.values()) or scope["kind"] not in {"point", "case"}:
        raise ValueError("请核对对象、模块、版次及稿件类型")
    if baseline and any(baseline[name] != scope[name] for name in ("object", "module", "kind")):
        raise ValueError("基线对象、模块或稿件类型不符")
    mode, read_only = _mode(request)
    if mode != "full" and not baseline:
        raise ValueError("请定位要比较的旧版选区和原文")
    inventory = _inventory(current, baseline)
    selection = [r["id"] for r in inventory if mode != "changes" or r["status"] != "未变" or r["impact"]]
    scope.update(mode=mode, selection=selection, read_only=read_only)
    history = _history(query, scope)
    approvals = decisions(scope, dialogue)
    actions = {action for row in approvals for action in row["actions"]}
    questions = {r["id"]: r["gap"] for r in inventory if r["gap"] and r["id"] in selection}
    allowed = bool(selection) and not read_only and not questions and {"confirm_scope", "continue"} <= actions
    task = dict(scope, request=request, history=history, inventory=inventory, allow_draft=allowed,
                baseline=baseline, current=current, questions=questions,
                dialogue={"qa": str(Path(dialogue["qa"]).resolve()), "decisions": approvals} if dialogue else {},
                pending_review=[r["id"] for r in inventory if r["status"] in {"新增", "变更"}])
    root = Path(directory)
    root.mkdir(parents=True)
    raw = json.dumps(task, ensure_ascii=False, indent=2).encode()
    (root / "task.json").write_bytes(raw)
    (root / "task.sha256").write_text(hashlib.sha256(raw).hexdigest(), encoding="ascii")
    from review_transfer import record
    record(root, [])
    return task


def dispatch(directory, batch_directory):
    """Use the existing per-batch, single-dispatch receipt only after professional gates."""
    from draft_handoff import authorize

    task = reopen(directory)
    if not task["allow_draft"]:
        raise ValueError("本选区只读、存在待确认项或未获继续授权")
    request = dict(task["dialogue"], task=task["object"], version=task["version"], scope=task["selection"])
    return authorize(request, Path(batch_directory))
