"""Read sealed UI-Test artifacts in place. No catalog rebuild or page interaction."""
from datetime import datetime, timezone
import hashlib
import json
import re
from pathlib import Path


_FILES = ("stage.json", "observations.json", "step-evidence.json", "execution-summary.json",
          "evidence-index.json", "report.html")
_FIELDS = {"run_id", "attempt_id", "case_id", "step_id", "branch_id", "result_id",
           "project", "environment", "module", "page", "version", "level", "since", "until",
           "source_branch_id", "object_id", "object_ref"}


def _timestamp(value):
    instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return instant if instant.tzinfo else instant.replace(tzinfo=timezone.utc)


def _matches(row, filters):
    for name, value in filters.items():
        if name in {"since", "until"}:
            if not row.get("time"):
                return False
            time, limit = _timestamp(row["time"]), _timestamp(value)
            if (name == "since" and time < limit) or (name == "until" and time > limit):
                return False
        elif row.get(name) != value:
            return False
    return True


def _directories(source):
    if not source.exists():
        return []
    if source.is_file() and source.name in _FILES:
        return [source.parent]
    if any((source / name).is_file() for name in _FILES):
        return [source]
    root = source / "运行" if (source / "运行").is_dir() else source
    return sorted(p for p in root.iterdir() if (p / "stage.json").is_file())


def _gap(code, path, **detail):
    return {"code": code, "path": str(path), **detail}


def _read(root, name, gaps, expected=None, missing="missing_artifact"):
    path = Path(name)
    record = {"path": str(root / path), "sha256": None, "verified": False}
    if path.anchor or ".." in path.parts or not (root / path).resolve().is_relative_to(root):
        gaps.append(_gap("unsafe_path", name))
        return record, None
    path = root / path
    try:
        data = path.read_bytes()
    except OSError:
        gaps.append(_gap(missing, path))
        return record, None
    record["sha256"] = hashlib.sha256(data).hexdigest()
    if expected is not None:
        _verify(record, expected, gaps)
    return record, data


def _verify(record, expected, gaps):
    record["verified"] = bool(expected and record["sha256"] == expected)
    if not record["verified"]:
        gaps.append(_gap("digest_mismatch" if expected else "digest_absent", record["path"]))


def _report(directory, stage, gaps):
    ref = stage.get("report_ref", "report.html")
    local = ("report.html", f"运行/{directory.name}/report.html")
    if ref in local:
        record, data = _read(directory, "report.html", gaps)
        if "report_owner" in stage and data is not None:
            owner = stage["report_owner"]
            _verify(record, owner.get("sha256") if isinstance(owner, dict) else None, gaps)
    else:
        project = directory.parent.parent
        path = Path(ref) if isinstance(ref, str) else Path()
        # Host publishers store a POSIX project-relative reference. Never search
        # adjacent projects, follow a redirect outside report/, or guess a name.
        if (directory.parent.name != "运行" or path.parts[:1] != ("report",)
                or path.suffix.lower() != ".html" or path.as_posix() != ref
                or ".." in path.parts or any(c in ref for c in ("\\", ":", "\0"))
                or not (project / path).resolve().is_relative_to(project / "report")):
            gaps.append(_gap("unsafe_path", ref))
            return {"path": str(ref), "sha256": None, "verified": False}
        owner = stage.get("report_owner")
        expected = owner.get("sha256") if isinstance(owner, dict) else None
        record, data = _read(project, path, gaps, expected or "")
    run = stage.get("stage_id")
    if data is not None and (not run or not re.search(
            rb"(?<![\w-])" + re.escape(run.encode("utf8")) + rb"(?![\w-])", data)):
        gaps.append(_gap("report_mismatch", record["path"]))
        record["verified"] = False
    return record


def _documents(directory, gaps):
    files, docs = {}, {}
    for name in _FILES:
        if name == "report.html":
            files[name] = _report(directory, docs["stage.json"], gaps)
            continue
        files[name], data = _read(directory, name, gaps)
        if name.endswith(".json"):
            try:
                value = json.loads(data) if data else {}
                if not isinstance(value, dict):
                    raise ValueError
                docs[name] = value
            except ValueError:
                gaps.append(_gap("invalid_source", directory / name))
                docs[name] = {}
    _verify(files["observations.json"], docs["step-evidence.json"].get("source_sha256"), gaps)
    return files, docs


def _screens(directory, entry, gaps):
    shots = []
    for ref in entry.get("screenshots", []):
        shot, _ = _read(directory, ref["path"], gaps, ref.get("sha256", ""), "missing_screenshot")
        shots.append(shot)
    if not shots:
        gaps.append(_gap("missing_screenshot", directory / "step-evidence.json"))
    return shots


def _plan(directory, run, binding, issues):
    # Only follow a frozen project-relative plan, never the live working copy.
    if directory.parent.name != "运行":
        return {}
    refs = [dep for dep in binding.get("dependencies", []) if dep.get("source") == "plan.json"]
    if not refs:
        return {}
    if len(refs) != 1 or Path(refs[0]["entry"]).parts[:1] != ("版本",):
        issues.append(_gap("invalid_binding", directory / "stage.json"))
        return {}
    ref = refs[0]
    record, data = _read(directory.parent.parent, ref["entry"], issues, ref.get("sha256", ""))
    if not record["verified"]:
        return {}
    plan = json.loads(data)
    if plan.get("run_id") != run:
        issues.append(_gap("identity_mismatch", record["path"]))
        return {}
    return {"plan": record, "version": plan.get("version"), "source_sha256": plan.get("source_sha256", {})}


def _chrome_plan(directory, observed, case, key, issues):
    """Only identify the executed plan, not an upstream authoring revision."""
    record, raw = _read(directory, "chrome-plan.json", issues, observed["plan_sha256"])
    if not record["verified"]:
        return {}
    try:
        plan = json.loads(raw)
        fields = ("case_id", "branch_id", "attempt_ref")
        cases = plan.get("cases", [plan])
        match, = [c for c in cases if tuple(c[k] for k in fields) == key]
        ids = [s["step_id"] for s in match["steps"]]
        if (plan["run_id"] != observed["run_id"] or not all(key)
                or ("cases" in plan and any(k in plan for k in (*fields, "steps")))
                or not ids or len(set(ids)) != len(ids)
                or ids != [s["step_id"] for s in case["planned_steps"]]
                or any(s["step_id"] not in ids for s in case["steps"])):
            raise ValueError
    except (ValueError, TypeError, KeyError, AttributeError):
        issues.append(_gap("identity_mismatch", record["path"]))
        return {}
    return {"plan": record}


def _unstarted_chrome(case):
    return (case.get("status") == "not_executed" and case.get("attempt_progress") == "not_started"
            and case.get("steps") == [] and case.get("dispatch_count") == 0)


def _correlate(directory, docs, key, run, case, attempt):
    issues = []
    unstarted = _unstarted_chrome(case)
    if unstarted:
        owners = [c for c in docs["stage.json"]["cases"]
                  if (c["case_id"], c["branch_id"]) == key[:2]]
        if (len(owners) != 1 or owners[0].get("attempts") != []
                or owners[0].get("status") != "not_executed"):
            issues.append(_gap("identity_mismatch", directory / "stage.json"))
    for filename in ("execution-summary.json", "evidence-index.json"):
        ref = "planned_attempt_ref" if unstarted and filename == "evidence-index.json" else "attempt_ref"
        doc = docs[filename]
        matches = [entry for entry in doc.get("cases", []) if
                   (entry["case_id"], entry["branch_id"], entry.get(ref)) == key]
        if doc.get("run_id") != run or len(matches) != 1:
            issues.append(_gap("identity_mismatch", directory / filename))
        elif filename == "execution-summary.json" and matches[0].get("status") != case.get("status"):
            issues.append(_gap("status_mismatch", directory / filename))
    binding = attempt.get("binding") or {}
    if (case.get("run_id", run) != run or
            (case.get("status") != "not-executed" and not attempt and not unstarted) or
            (case.get("version") and attempt.get("version") != case["version"]) or
            (case.get("binding") and case["binding"] != binding) or
            (binding.get("version") and binding["version"] != attempt.get("version"))):
        issues.append(_gap("identity_mismatch", directory / "stage.json"))
    return issues


def _step_identity(directory, entry, step, key, run, issues):
    identity = dict(case_id=key[0], branch_id=key[1], attempt_ref=key[2], run_id=run,
                    step_id=step["step_id"])
    if (any(entry.get(k) != v for k, v in identity.items()) or
            entry.get("status") != step.get("status")):
        issues.append(_gap("identity_mismatch", directory / "step-evidence.json"))
    images = step.get("images", [])
    if images:
        expected = {(Path(ref["path"]).name, ref.get("sha256")) for ref in entry.get("screenshots", [])}
        recorded = {(Path(ref["path"]).name, ref.get("sha256")) for ref in images}
        if expected != recorded or any(ref.get(k, v) != v for ref in images for k, v in identity.items()):
            issues.append(_gap("image_mismatch", directory / "observations.json"))


def _stage(directory, problems, context, indexed=None):
    stage_gaps = []
    files, docs = _documents(directory, stage_gaps)
    approved = None
    observed = docs["observations.json"]
    if any("case_binding" in s for case in observed.get("cases", []) for s in case.get("planned_steps", [])):
        from .case_delivery import project_bindings
        from .case_intake import fingerprint
        try:
            meta, approved = project_bindings(directory / "observations.json", observed)
            if any(context.get(k) != v for k, v in meta.items() if k != "path"):
                raise ValueError("invalid plan context")
            if indexed is not None and fingerprint(indexed) != fingerprint(approved):
                stage_gaps.append(_gap("case_binding_mismatch", directory / "observations.json"))
        except (OSError, KeyError, ValueError, TypeError, AttributeError):
            stage_gaps.append(_gap("case_plan_mismatch", directory / "observations.json"))
    for name, digest in context.get("artifact_sha256", {}).items():
        if name in files:
            # An index can detect later drift, never repair an invalid original.
            failed = any(g["path"] == files[name]["path"] for g in stage_gaps)
            _verify(files[name], digest, stage_gaps)
            if failed:
                files[name]["verified"] = False
    stage = docs["stage.json"]
    evidence = docs["step-evidence.json"]
    problems.extend(stage_gaps)
    run = stage.get("stage_id") or observed.get("run_id")
    if not observed.get("cases") or not run:
        problems.append(_gap("invalid_source", directory / "observations.json"))
        return
    if observed.get("run_id") != run or evidence.get("source_name") != "observations.json":
        issue = _gap("identity_mismatch", directory / "observations.json")
        stage_gaps.append(issue)
        problems.append(issue)
    # A lost HTML report does not invalidate an independently sealed plan.
    version_inputs = {files[name]["path"] for name in ("stage.json", "observations.json", "step-evidence.json")}
    chrome_bound = (stage.get("stage_type") == observed.get("stage") == "explore-chrome"
                    and stage.get("stage_id") == observed.get("run_id")
                    and observed.get("plan_sha256") and files["observations.json"]["verified"]
                    and not any(g["path"] in version_inputs for g in stage_gaps))
    attempts = {(c["case_id"], c["branch_id"], a["attempt_ref"]): a
                for c in stage.get("cases", []) for a in c["attempts"]}
    by_pointer = {s["pointer"]: s for s in evidence.get("steps", [])}
    for i, case in enumerate(observed["cases"]):
        key = case["case_id"], case["branch_id"], case["attempt_ref"]
        attempt = attempts.get(key, {})
        case_gaps = _correlate(directory, docs, key, run, case, attempt)
        bound = _plan(directory, run, attempt.get("binding") or {}, case_gaps)
        execution_version = attempt.get("version") or case.get("version")
        if chrome_bound and not execution_version and not bound and not case_gaps and (attempt or _unstarted_chrome(case)):
            bound = _chrome_plan(directory, observed, case, key, case_gaps)
            if bound:
                execution_version = "sha256:" + bound["plan"]["sha256"]
        version = bound.get("version") or execution_version
        completed = {step["step_id"] for step in case["steps"]}
        planned = {step["step_id"]: step for step in case.get("planned_steps", [])}
        work = [("steps", j, step) for j, step in enumerate(case["steps"])]
        work.extend(("planned_steps", j, step) for j, step in enumerate(case.get("planned_steps", []))
                    if step["step_id"] not in completed)
        for group, j, step in work:
            pointer = f"/cases/{i}/{group}/{j}"
            executed = group == "steps"
            gaps = list(case_gaps)
            shots = []
            if executed:
                _step_identity(directory, by_pointer.get(pointer, {}), step, key, run, gaps)
                shots = _screens(directory, by_pointer.get(pointer, {}), gaps)
            if not version:
                gaps.append(_gap("unknown_version", directory / "stage.json"))
            identity = {"run_id": run, "attempt_id": key[2], "case_id": key[0],
                        "branch_id": key[1], "step_id": step["step_id"]}
            located = [{**identity, **g} for g in gaps]
            problems.extend(located)
            refs = {image["object_ref"] for image in step.get("images", []) if image.get("object_ref")}
            yield {**identity, **bound, "execution_version": execution_version, "object_id": step.get("object_id", context.get("object_id")),
                   "object_ref": step.get("object_ref") or (next(iter(refs)) if len(refs) == 1 else None),
                   "case_version": context.get("case_version"), "case_plan_sha256": context.get("case_plan_sha256"),
                   "context_ref": context.get("context_ref"), "version": version, "time": stage.get("started_at"),
                   "_approved": approved,
                   "_readings": step.get("results", []) if "results" in step else None,
                   "stage_status": stage.get("status"), "attempt_status": case.get("status"),
                   "source_branch_id": key[1], "result_id": None, "clause_ref": None,
                   "status": step.get("status") if executed else "not-executed", "pointer": pointer,
                   "action": step.get("action"), "action_count": step.get("action_count") if executed else 0,
                   "actual": step.get("actual_result") if executed else None,
                   "observation": step.get("actual_result") if executed else None,
                   "expected": planned.get(step["step_id"], {}).get("expected_result"),
                   "reason": step.get("reason") or case.get("reason"),
                   "stopped_before": case.get("stopped_before"),
                   "screenshots": shots, "artifacts": files, "gaps": stage_gaps + located,
                   **{k: step.get(k, stage.get(k, context.get(k))) for k in ("project", "environment", "module", "page", "level")}}


def _traverse(rows, scope, links, gaps):
    chosen = {i: {"filters": dict(scope)} for i, row in enumerate(rows) if _matches(row, scope)}
    edges, used = [], []
    for link in links:
        ends = link.get("from"), link.get("to")
        if (link.get("kind") not in {"call", "data", "navigation", "flow"}
                or not str(link.get("basis") or "").strip()
                or not all(isinstance(end, dict) and end and set(end) <= _FIELDS for end in ends)):
            gaps.append({"code": "link_unproven", "link": link})
            continue
        pair = [[i for i, row in enumerate(rows) if _matches(row, end)] for end in ends]
        if any(len(ids) != 1 for ids in pair):
            gaps.append({"code": "link_ambiguous" if any(len(ids) > 1 for ids in pair)
                         else "link_missing", "link": link})
            continue
        edges.append((pair[0][0], pair[1][0], link))
    while edges:
        pending = []
        for left, right, link in edges:
            if left not in chosen and right not in chosen:
                pending.append((left, right, link))
                continue
            a, b = rows[left], rows[right]
            if any(a.get(k) is not None and b.get(k) is not None and a[k] != b[k]
                   for k in ("project", "environment", "object_id")):
                gaps.append({"code": "object_conflict", "link": link})
                continue
            chosen.setdefault(left, link)
            chosen.setdefault(right, link)
            used.append(link)
        if len(pending) == len(edges):
            break
        edges = pending
    return [dict(row, match_basis=chosen[i]) for i, row in enumerate(rows) if i in chosen], used


def _local_ref(ref, gaps):
    path = Path(ref["path"])
    if not path.is_absolute() or str(path).startswith(("//", "\\\\")):
        gaps.append(_gap("unsafe_path", path))
        return None
    root = path.parent
    # Path.resolve() expands Windows 8.3 names on the file side of _read's
    # containment check. Expand directory names without following junctions
    # or symlinks, and preserve the caller's original reference in the result.
    if root.drive and "~" in str(root):
        from ctypes import create_unicode_buffer, windll

        buffer = create_unicode_buffer(32768)
        size = windll.kernel32.GetLongPathNameW(str(root), buffer, len(buffer))
        if 0 < size < len(buffer):
            root = Path(buffer.value)
    record, data = _read(root, path.name, gaps, ref.get("sha256", ""))
    return data if record["verified"] else None


def _result_reference(item, reading, gaps):
    """Recheck file-backed readings on every query, including from an older index."""
    ref = reading.get("evidence")
    if not isinstance(ref, dict) or "file" not in ref:
        return  # Older producers used opaque references.
    directory = Path(item["artifacts"]["observations.json"]["path"]).parent
    filename = ref.get("file")
    pointer = ref.get("pointer")
    if (directory.parent.name != "运行" or not isinstance(filename, str)
            or not filename.lower().endswith(".json") or ":" in filename
            or not isinstance(pointer, str) or not pointer.startswith("/")):
        gaps.append(_gap("invalid_result_evidence", directory, result_id=item["result_id"]))
        return
    record, data = _read(directory.parent.parent, filename, gaps, ref.get("sha256") or "",
                         missing="missing_result_evidence")
    if not record["verified"]:
        return
    try:
        value = json.loads(data)
        parts = pointer[1:].split("/")
        if item.get("case_plan_sha256"):
            if (not isinstance(value, list) or len(parts) != 2 or not parts[0].isascii()
                    or not parts[0].isdecimal() or parts[1] != "value"):
                raise ValueError("invalid fact pointer")
            fact = value[int(parts[0])]
            identity = ("run_id", "attempt_id", "case_id", "step_id", "case_plan_sha256")
            if (not isinstance(fact, dict) or fact.get("id") != item["result_id"]
                    or any(fact.get(k) != item[k] for k in identity)):
                raise ValueError("wrong fact identity")
        for part in parts:
            key = part.replace("~1", "/").replace("~0", "~")
            if isinstance(value, list):
                if not key.isascii() or not key.isdecimal():
                    raise ValueError("invalid array index")
                key = int(key)
            value = value[key]
        if type(value) is not type(reading["actual"]) or value != reading["actual"]:
            raise ValueError("readback mismatch")
    except (ValueError, KeyError, IndexError, TypeError):
        gaps.append(_gap("invalid_result_evidence", record["path"], result_id=item["result_id"]))


def _reading(item, binding, readings, multiple, gaps):
    # The step status describes the whole action. A sibling result can have failed.
    item.update(result_status="pending", result_source="legacy_step", result_pointer=None)
    if item["status"] == "not-executed":
        item.update(result_status="not-executed", result_source="plan")
        return
    if readings is None:
        if multiple:
            item["actual"] = None
            gaps.append(_gap("result_not_recorded", item["artifacts"]["observations.json"]["path"],
                             pointer=item["pointer"], result_id=item["result_id"]))
        return
    item.update(result_source="observations.json", actual=None)
    matches = [(i, r) for i, r in enumerate(readings) if isinstance(r, dict)
               and r.get("result_id") == binding["result_id"]] if isinstance(readings, list) else []
    code = "duplicate_result" if matches else "result_not_recorded"
    if len(matches) == 1:
        index, reading = matches[0]
        code = "result_mismatch"
        status = reading.get("status")
        identity = {k: item[k] for k in ("run_id", "case_id", "step_id", "attempt_id", "version")}
        identity.update(attempt_ref=item["attempt_id"], branch_id=item["source_branch_id"])
        if (all(reading.get(k, v) == v for k, v in identity.items())
                and status in ("passed", "mismatch", "not-ready", "not-run", "unreadable")
                and (status not in ("passed", "mismatch") or reading.get("actual") is not None)
                and "expected" in reading
                and ("expected" not in binding or
                     type(binding["expected"]) is type(reading["expected"])
                     and binding["expected"] == reading["expected"])):
            item.update(result_pointer=f'{item["pointer"]}/results/{index}',
                        expected=reading["expected"], reason=reading.get("reason"),
                        result_evidence=reading.get("evidence"))
            if status in ("passed", "mismatch"):
                _result_reference(item, reading, gaps)
            if not gaps and not item["gaps"]:
                item.update(result_status=status, actual=reading.get("actual"))
            return
    gaps.append(_gap(code, item["artifacts"]["observations.json"]["path"],
                     pointer=item["pointer"], result_id=item["result_id"]))


def _result(row, binding, problems, readings, multiple):
    gaps = []
    item = {**row, **{k: binding[k] for k in ("branch_id", "result_id", "clause_ref", "expected",
                                               "action_ref", "page") if k in binding}}
    clause = binding["clause_ref"]
    if isinstance(clause, dict) and "path" in clause:
        content = _local_ref(clause, gaps)
        original = row.get("source_sha256", {}).get(Path(clause["path"]).name)
        if not content or original and original != clause.get("sha256"):
            gaps.append(_gap("clause_invalid", clause["path"]))
    action = binding.get("action_ref")
    if action and item["status"] != "not-executed":
        item["action_count"] = None
        try:
            journal = json.loads(_local_ref(action, gaps) or b"{}")
            count = journal["counts"][action["key"]]
            if journal.get("task") and journal["task"] != row["object_ref"]:
                gaps.append(_gap("object_conflict", action["path"]))
            elif type(count) is int and count >= 0:
                item["action_count"] = count
        except (KeyError, TypeError, ValueError):
            gaps.append(_gap("invalid_action", action["path"]))
    _reading(item, binding, readings, multiple, gaps)
    item["gaps"] = row["gaps"] + gaps
    problems.extend(gaps)
    return item


def _bind(rows, bindings, gaps):
    # A result can point to a planned, unexecuted step; it cannot invent a run.
    mapped = {}
    required = ("run_id", "attempt_id", "case_id", "source_branch_id", "step_id")
    for binding in bindings:
        identity = {key: binding.get(key) for key in required}
        candidates = [i for i, row in enumerate(rows) if all(row[k] == v for k, v in identity.items())]
        issue = None
        if not all(identity.values()) or len(candidates) != 1:
            issue = "binding_missing" if not candidates else "binding_ambiguous"
        elif not all(binding.get(k) for k in ("branch_id", "result_id", "clause_ref")):
            issue = "binding_incomplete"
        else:
            index = candidates[0]
            row = rows[index]
            if binding.get("version") and binding["version"] != row.get("version"):
                issue = "version_mismatch"
            elif row["status"] != "not-executed" and any(binding.get(k) is not None and binding[k] != row.get(k)
                     for k in ("object_id", "object_ref")):
                issue = "object_conflict"
            elif any(b["branch_id"] == binding["branch_id"] and b["result_id"] == binding["result_id"]
                     for b in mapped.get(index, [])):
                issue = "binding_ambiguous"
            else:
                mapped.setdefault(index, []).append(binding)
        if issue:
            gaps.append({"code": issue, **identity, "result_id": binding.get("result_id")})
    for index, row in enumerate(rows):
        readings = row.pop("_readings")
        approved = row.pop("_approved", None)
        if approved is not None:
            # The caller and other indexes can supply additional mappings. Check the
            # effective set for this attempt before exposing any of its readings.
            from .case_intake import fingerprint
            expected = [b for b in approved if all(b[k] == row[k] for k in required)]
            actual = mapped.get(index, [])
            if sorted(map(fingerprint, actual)) != sorted(map(fingerprint, expected)):
                issue = _gap("case_binding_mismatch", row["artifacts"]["observations.json"]["path"],
                             pointer=row["pointer"])
                gaps.append(issue)
                row["gaps"] = [*row["gaps"], issue]
                mapped.pop(index, None)
        if index not in mapped:
            yield row
        for binding in mapped.get(index, []):
            yield _result(row, binding, gaps, readings, len(mapped[index]) > 1)


def _stages(hits):
    stages = {}
    for hit in hits:
        files = hit["artifacts"]
        key = files["stage.json"]["path"]
        stage = stages.setdefault(key, {"run_id": hit["run_id"], "time": hit["time"],
                                       "status": hit["stage_status"], "report": files["report.html"],
                                       "artifacts": files, "attempts": []})
        attempt = {k: hit[k] for k in ("case_id", "source_branch_id", "attempt_id")}
        if attempt not in stage["attempts"]:
            stage["attempts"].append(attempt)
    return list(stages.values())


def query_history(sources, scope, *, links=(), bindings=()):
    """Return the exact scope searched and the source of each local observation."""
    if set(scope) - _FIELDS:
        raise ValueError("Unsupported evidence filter")
    for k in ("since", "until"):
        if k in scope:
            _timestamp(scope[k])
    paths, rows, gaps, seen = [], [], [], set()
    mappings = list(bindings)
    for source in sources:
        context = dict(source) if isinstance(source, dict) else {"path": source}
        path = Path(context.pop("path")).resolve()
        indexed = None
        if context.pop("kind", None) == "ui-test.stage-index.v1":
            indexed = context.pop("bindings", [])
            mappings.extend(indexed)
            context.pop("items", None)
            context.pop("gaps", None)
        paths.append({"path": str(path), **context})
        directories = _directories(path)
        if not directories:
            gaps.append(_gap("source_not_found", path))
        for directory in directories:
            if directory in seen:
                continue
            seen.add(directory)
            try:
                rows.extend(list(_stage(directory, gaps, context, indexed)))
            except (OSError, KeyError, TypeError, ValueError, AttributeError):
                gaps.append(_gap("invalid_source", directory))
    rows.sort(key=lambda row: _timestamp(row["time"]) if row["time"] else datetime.max.replace(tzinfo=timezone.utc))
    hits, used = _traverse(list(_bind(rows, mappings, gaps)), scope, links, gaps)
    if not hits:
        gaps.append({"code": "no_match"})
    return {"schema_version": 1, "scope": dict(scope), "sources": paths,
            "hits": hits, "stages": _stages(hits), "actions_taken": 0, "links": used, "gaps": gaps}


def index_stage(source, *, bindings=()):
    """Build a sidecar from a *published* stage. Reindexing never retries a page action."""
    context = dict(source) if isinstance(source, dict) else {"path": source}
    mappings = list(bindings)
    original = Path(context.pop("path")).resolve()
    if original.is_file() and original.name in _FILES:
        original = original.parent
    if not any((original / name).is_file() for name in _FILES):
        raise ValueError("A single stage directory or its original is required")
    result = query_history([{"path": original, **context}], {}, bindings=mappings)
    keys = ("case_version", "case_plan_sha256", "context_ref", "run_id", "attempt_id", "case_id", "source_branch_id", "step_id", "version",
            "branch_id", "result_id", "clause_ref", "pointer", "status", "reason", "stopped_before",
            "result_pointer", "result_source", "result_evidence", "observation",
            "action", "action_count", "action_ref", "result_status", "object_ref", "object_id", "expected", "actual", "screenshots")
    files = result["stages"][0]["artifacts"] if result["stages"] else {}
    return {**context, "kind": "ui-test.stage-index.v1", "path": str(original), "bindings": mappings,
            "items": [{key: hit.get(key) for key in keys} for hit in result["hits"]],
            "artifact_sha256": {name: meta["sha256"] for name, meta in files.items()},
            "gaps": result["gaps"], "actions_taken": 0}
