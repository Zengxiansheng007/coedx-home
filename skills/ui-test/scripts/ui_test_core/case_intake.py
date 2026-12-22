"""Read an ordered execution selection from a matched human/Agent pair."""
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path


def fingerprint(value):
    if not isinstance(value, bytes):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
    return hashlib.sha256(value).hexdigest()


def _template_values(templates, epoch_ms):
    from string import Formatter
    if not isinstance(templates, dict) or not templates or type(epoch_ms) is not int:
        raise ValueError("Missing value identity")
    when = datetime.fromtimestamp(epoch_ms // 1000, timezone(timedelta(hours=8)))
    values = {}
    for key, template in templates.items():
        if not key or not isinstance(template, str) or not template.strip():
            raise ValueError("Missing template name or value")
        for _, field, spec, conversion in Formatter().parse(template):
            if field is not None and (field not in ("mmdd", "suffix") or spec or conversion):
                raise ValueError("Unsupported template field")
        values[key] = template.format(mmdd=when.strftime("%m%d"), suffix=f"{epoch_ms % 1000:03d}")
    return values


def bind_values(path, task, templates, epoch_ms):
    """One immutable value receipt per task. Never regenerate on a partial write."""
    if not task or not templates or type(epoch_ms) is not int:
        raise ValueError("Missing task")
    receipt = Path(path)
    if receipt.exists():
        old = json.loads(receipt.read_bytes())
        if (not isinstance(old, dict) or old.get("task") != task or old.get("templates") != templates
                or old.get("values") != _template_values(templates, old.get("epoch_ms"))):
            raise ValueError("Value binding changed")
        return old["values"]
    values = _template_values(templates, epoch_ms)
    try:
        with receipt.open("x", encoding="utf8") as stream:
            json.dump(dict(task=task, templates=templates, epoch_ms=epoch_ms, values=values), stream)
    except FileExistsError:
        return bind_values(receipt, task, templates, epoch_ms)
    return values


def _check_bindings(plan):
    templates = plan.get("templates", {})
    gaps = plan["gaps"]
    if templates:
        try:
            _template_values(templates, 0)
        except (TypeError, ValueError):
            gaps.append("templates: invalid binding")
            return
    producers = {}
    for case in plan["cases"]:
        prior = set()
        for step in case["steps"]:
            key = case["id"] + "." + step["id"]
            if "bind" in step:
                name = step["bind"]
                if not isinstance(name, str) or name not in templates or name in producers:
                    gaps.append(key + ": repeated or unknown binding")
                else:
                    producers[name] = key
            before = step.get("before", [])
            if (not isinstance(before, list) or not set(before) <= prior or len(before) != len(set(before))):
                gaps.append(key + ": unresolved or forward pre-action checks")
            if step.get("effect") and not step.get("reentry"):
                gaps.append(key + ": missing reentry rule for effect")
            if templates:
                call = step.get("call") or {}
                values = [call.get("object_ref"), *call.get("params", {}).values(),
                          *(check["expected"] for check in step["checks"])]
                for value in values:
                    if isinstance(value, str) and value.startswith("$") and value[1:] not in producers:
                        gaps.append(f"{key}: unresolved dynamic value {value}")
            prior.add(step["id"])
    for key in sorted(templates.keys() - producers.keys()):
        gaps.append(key + ": missing binding step")
    if templates:
        plan["bindings"] = producers


def _read(path, kind, gaps):
    try:
        return Path(path).read_bytes()
    except (OSError, TypeError):
        gaps.append(f"{kind}: missing original")
        return b""


def _resolve(agent, body, request, gaps, resolver, catalog):
    if body.get("format") != "tca.agent-review.v1":
        return body.get("cases", []), body.get("shared", [])
    if resolver is None:
        gaps.append("candidate: require matching test-case-authoring reader")
        return [], []
    cases = []
    for cid in request["selection"]:
        try:
            resolved = resolver(Path(agent), body["content_version"], cid)
            if catalog:
                _match_entry(cid, catalog[cid]["entry"], resolved, gaps)
            row = resolved["case"]
            if resolved.get("content_version") != body["content_version"] or row["id"] != cid:
                raise ValueError("mixed candidate version or identity")
            if resolved.get("applicability_pending") or resolved.get("pending_preparations"):
                gaps.append(cid + ": unresolved preparation")
            steps = []
            for group in ("common_preconditions","special_preconditions","steps","special_postconditions","common_postconditions"):
                for ordinal, step in enumerate(row.get(group, []), 1):
                    steps.append(dict(id=step["id"], group=group, ordinal=ordinal, action=step["operation"],
                        data=step.get("data_refs") or "无额外参数", data_refs=step.get("data_refs", []),
                        execution=step.get("execution", {}),
                        expected=[v["text"] for v in step["expected"]],
                        verification=[v["text"] for v in step.get("verification",[])],
                        source=step.get("source"), lines=step.get("lines")))
            cases.append(dict(id=cid, title=row["title"], level=row["priority"],
                              context=row["context"], steps=steps, data=resolved["data"],
                              module_path=row["module_path"], methods=resolved.get("methods", []),
                              sources=resolved.get("sources", [])))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            gaps.append(f"{cid}: candidate {exc}")
    return cases, []


def _node(line):
    return line.strip().removeprefix("- ").strip()


def _indent(line):
    return len(line) - len(line.lstrip())


def _ancestors(lines, pos):
    parents = []
    indent = _indent(lines[pos])
    for line in reversed(lines[:pos]):
        if line.lstrip().startswith("- ") and _indent(line) < indent:
            parents.append(_node(line))
            indent = _indent(line)
            if not indent:
                break
    return parents[::-1]


_GROUPS = {
    "steps": ("测试步骤",),
    "common_preconditions": ("公共前置操作", "公共前置"),
    "special_preconditions": ("特殊前置操作", "特殊前置"),
    "common_postconditions": ("公共后置操作", "公共后置"),
    "special_postconditions": ("特殊后置操作", "特殊后置"),
}


def _step_end(lines, pos, limit):
    return next((n for n in range(pos+1, limit)
                 if lines[n].strip() and _indent(lines[n]) <= _indent(lines[pos])), limit)


def _human_claims(lines, pos, end, step, data, key, gaps):
    """A later step or sibling case must never supply a missing expected result."""
    parents = _ancestors(lines, pos)
    if (not parents or parents[-1] not in _GROUPS[step["group"]]
            or not re.match(r"(?:步骤|操作)\s*" + str(step["ordinal"]) + "[：:]", _node(lines[pos]))):
        gaps.append(key + ": mismatched group or step ordinal")
    children = [_node(line) for line in lines[pos+1:_step_end(lines, pos, end)] if line.strip()]
    actions = [i for i, text in enumerate(children) if text == "预期" or text.startswith("预期：")]
    if len(actions) != 1:
        gaps.append(key + ": missing or ambiguous expected block")
        return
    at = actions[0]
    explanation = children[at+1:]
    if children[at] != "预期":
        explanation.insert(0, children[at].removeprefix("预期："))
    expected = [v for v in explanation if not v.startswith("验证点：")]
    verification = [v.removeprefix("验证点：") for v in explanation if v.startswith("验证点：")]
    if step["expected"] != expected:
        gaps.append(key + ": mixed expectation")
    if [v for v in step["verification"] if v not in expected] != verification:
        gaps.append(key + ": mixed verification")
    parameters = [v.removeprefix("参数/数据：") for v in children[:at] if v != "参数/数据"]
    for ref in step["data_refs"]:
        record = data.get(ref)
        if not record or record.get("id") != ref or not ({"value", "credential_ref"} & record.keys()):
            gaps.append(f"{key}: unresolved data {ref}")
            continue
        if "value" in record and not isinstance(record["value"], (dict, list)):
            label = record.get("object_ref", ref)
            if f'{label}：{record["value"]}' not in parameters:
                gaps.append(f"{key}: mixed data {ref}")


def _context(value):
    return "；".join(item["text"] for item in value) if isinstance(value, list) else value


def _locate(lines, step, pos, end, legacy):
    for n in range(pos, end):
        text = _node(lines[n])
        if legacy:
            if text == step["id"] + " " + step["action"]:
                return n
        elif re.fullmatch(r"(?:步骤|操作)\s*\d+[：:]\s*" + re.escape(step["action"]), text):
            return n
    return None


def _references(agent, request, result):
    """Read only declared executor files, without following third-party links."""
    refs = {}
    for ref in request.get("references", []):
        key = ref.get("id")
        if (not key or key in refs or ref.get("audience") != "execution" or not ref.get("path")
                or ref.get("review_only") or ref.get("version", request["version"]) != request["version"]):
            result["gaps"].append(f"{key}: inaccessible or duplicate execution reference")
            continue
        path = (Path(agent).parent / ref["path"]).resolve()
        content = _read(path, "reference", result["gaps"])
        if not content or fingerprint(content) != ref.get("sha256"):
            result["gaps"].append(f"{key}: missing or changed reference")
            continue
        try:
            body = json.loads(content, object_pairs_hook=_strict_object)
        except ValueError:
            body = None
        if (not isinstance(body, dict) or body.get("audience") != "execution"
                or body.get("version") != request["version"] or not isinstance(body.get("steps"), dict)):
            result["gaps"].append(f"{key}: execution reference must name the same version and its steps")
            continue
        refs[key] = body["steps"]
        result["references"].append(dict(ref, path=str(path)))
    return refs


def _execution_fields(source, key, request, references, gaps):
    original = source.get("execution", {})
    extra = request.get("steps", {}).get(key, {})
    if original.get("review_only") or extra.get("review_only") or source.get("review_only"):
        gaps.append(key + ": unavailable to executor")
        return {}
    info = dict(original, **extra)
    if "ref" in info:
        ref = references.get(info["ref"], {}).get(key)
        if (not isinstance(ref, dict) or ref.get("review_only") or "ref" in ref
                or any(k in info and info[k] != value for k, value in ref.items())):
            gaps.append(key + ": unavailable or conflicting execution reference")
            return {}
        info.update(ref)
    return info


def _checks(step, key, module, gaps):
    checks = step.get("checks", [])
    claims = step["expected"] if isinstance(step.get("expected"), list) else [step.get("expected")]
    ids, covered, resolved = set(), [], []
    for check in checks:
        if not isinstance(check, dict):
            gaps.append(key + ": invalid result")
            continue
        name = check.get("id")
        if (not name or name in ids or check.get("expected") is None or not check.get("source")
                or check.get("review_only") or check.get("audience", "execution") != "execution"):
            gaps.append(key + ": incomplete, review-only or duplicate result")
            continue
        ids.add(name)
        claim = check.get("claim", check["expected"])
        if claim not in claims and not (check.get("supplement") and step.get("ref")):
            gaps.append(f"{key}: result {name} not bound to an expected claim")
        covered.append(claim)
        row = dict(target=step.get("target"), area=module, wait=step.get("wait"), compare="equal")
        row.update(check)
        if not all(row.get(k) for k in ("target", "area", "wait", "compare")):
            gaps.append(f"{key}: missing read conditions for {name}")
        resolved.append(row)
    if any(claim not in covered for claim in claims):
        gaps.append(key + ": uncovered expected result")
    step["checks"] = resolved


def _check_calls(cases, req, gaps):
    by_id = {case["id"]: case for case in cases}
    graph = {cid: set() for cid in by_id}
    for case in cases:
        cid = case["id"]
        for index, step in enumerate(case["steps"]):
            call = step.get("call")
            if not call:
                continue
            key = cid + "." + step["id"]
            other = call.get("case")
            target = by_id.get(other)
            if not target or not target["steps"]:
                gaps.append(f"{key}: missing call {other}")
                continue
            graph[cid].add(other)
            following = case["steps"][index + 1:]
            expected_resume = cid + "." + following[0]["id"] if following else "end"
            binding = dict(caller=key, selection=[other])
            binding.update(call)
            step["call"] = binding
            if (binding["caller"] != key or binding["selection"] != [other]
                    or binding.get("version") != req["version"]
                    or binding.get("role") != case["role"] or binding.get("role") != target["role"]
                    or not binding.get("object_ref") or not isinstance(binding.get("params"), dict)
                    or not binding["params"] or binding.get("resume") != expected_resume
                    or binding.get("return_check") != other + "." + target["steps"][-1]["id"]):
                gaps.append(f"{key}: mixed call, return or resume for {other}")
    done = set()

    def visit(key, ancestors):
        if key in ancestors:
            gaps.append(key + ": call cycle")
        elif key not in done:
            for child in graph[key]:
                visit(child, ancestors | {key})
            done.add(key)

    for key in graph:
        visit(key, set())


def _strict_object(pairs):
    body = dict(pairs)
    if len(body) != len(pairs):
        raise ValueError("Repeated JSON key")
    return body


def _catalog_rows(body, raw, request, gaps):
    """Validate the published pair and the approved subset before opening any sources."""
    entries = body.get("entries")
    if body.get("kind") != "case" or not body.get("object") or not isinstance(entries, dict):
        gaps.append("catalog: expected a reviewed case collection")
        return {}
    digest = fingerprint(json.dumps(body, ensure_ascii=False, indent=2).encode())
    human = ["# 总功能测试用例", "", "<!-- agent.json " + digest + " -->"]
    for cid, entry in entries.items():
        human.append(f"- {cid} · {entry['version']}")
        human.extend("  " + line for line in entry["business"].splitlines())
    if raw != ("\n".join(human) + "\n").encode() or "cases" in body:
        gaps.append("catalog: mixed published Markdown and Agent")
        return {}
    selected = {}
    for cid in request["selection"]:
        item = entries.get(cid)
        if not item:
            gaps.append(cid + ": outside published selection")
            continue
        scope = item.get("selection")
        if not isinstance(scope, list) or request["selection"] != [i for i in scope if i in request["selection"]]:
            gaps.append(cid + ": outside or reordered approved selection")
        if item.get("version") != request["version"] or item.get("module") != request["module"]:
            gaps.append(cid + ": mixed reviewed version or module")
        if item.get("review_only") or item.get("audience", "execution") != "execution":
            gaps.append(cid + ": review-only entry")
        if not isinstance(item.get("entry"), dict):
            gaps.append(cid + ": published case has no executable steps")
        decisions = item.get("approvals") or []
        approved = [i for d in decisions if "approve_review" in d["actions"] for i in d["approved"]]
        findings = item.get("results") or []
        if (not any(r["category"] == "独立结果" for r in findings)
                or not any("write_back" in d["actions"] for d in decisions)
                or any((d["task"], d["version"], d["scope"]) != (body["object"], item["version"], scope)
                       or not re.fullmatch(r"[a-f0-9]{64}", d.get("receipt", ""))
                       or d["receipt"] != decisions[0]["receipt"] for d in decisions)
                or any(r["item"] != cid or r["id"] not in approved or not r.get("quote")
                       or r["quote"] not in item["business"] for r in findings)):
            gaps.append(cid + ": missing or mixed publication approval")
        if selected:
            first = next(iter(selected.values()))
            if any(item.get(k) != first.get(k) for k in ("selection", "approvals", "draft", "files", "trace")):
                gaps.append(cid + ": mixed reviewed selection or source")
        selected[cid] = item
    return selected


def _match_entry(cid, published, original, gaps):
    """Report absent or changed step IDs, including common and preparation steps."""
    if published == original:
        return
    gaps.append(cid + ": published case differs from original")
    old, new = original.get("case", original), published.get("case", published)
    for group in (*_GROUPS, "shared"):
        steps, other = old.get(group, []), new.get(group) or []
        if steps == other:
            continue
        reviewed = {step["id"]: step for step in other}
        changed = [step["id"] for step in steps if reviewed.get(step["id"]) != step]
        for sid in changed:
            gaps.append(f"{cid}.{sid}: missing or changed reviewed step")
        if not changed:
            gaps.append(f"{cid}: extra or reordered reviewed steps in {group}")


def _catalog_inputs(rows, result):
    """Restore only the bound execution originals. Never use findings as step data."""
    from textwrap import dedent

    gaps = result["gaps"]
    first = next(iter(rows.values()))
    affected = ", ".join(rows)

    def original(key, ref):
        path = Path(ref["path"])
        content = _read(path, f"{affected}: {key}", gaps)
        if not content or fingerprint(content) != ref.get("sha256"):
            raise ValueError(f"{key}: missing or changed execution original")
        result["sources"][key] = ref["sha256"]
        result["originals"][key] = str(path)
        return path, content

    try:
        draft, content = original("draft", first["draft"])
        lines = content.decode("utf-8-sig").splitlines()
        last = 0
        for cid, item in rows.items():
            start, end = item["lines"]
            business = dedent("\n".join(lines[start-1:end]))
            ids = re.findall(r"(?m)^\s*-\s*用例编号[：:]\s*(\S+)\s*$", business)
            if not last < start <= end <= len(lines) or item["business"] != business or ids != [cid]:
                gaps.append(cid + ": published business or draft location mismatch")
            last = end
        result["catalog"] = dict(selection=first["selection"], receipt=first["approvals"][0]["receipt"],
                                 lines={cid: item["lines"] for cid, item in rows.items()}, line_source="draft")
        if first.get("trace"):
            path, data = original("trace", first["trace"])
            body = json.loads(data, object_pairs_hook=_strict_object)
            if first.get("files") or [c["id"] for c in body["cases"]] != first["selection"]:
                raise ValueError("trace: mixed reviewed selection")
            for row in body["cases"]:
                cid = row["id"]
                if cid in rows:
                    _match_entry(cid, rows[cid]["entry"], row, gaps)
                    _match_entry(cid, {"shared": rows[cid].get("shared")}, {"shared": body.get("shared", [])}, gaps)
        else:
            files = first["files"]
            if files.get("xmind.md") != first["draft"]:
                raise ValueError("draft: unbound XMind original")
            path, data = original("index", files["agent.json"])
            body = json.loads(data, object_pairs_hook=_strict_object)
            if body.get("format") != "tca.agent-review.v1" or path != draft.with_name("agent.json"):
                raise ValueError("index: expected original paired TCA reader")
            if first["selection"] != [c for c in body["case_ids"] if c in first["selection"]]:
                raise ValueError("index: mixed reviewed selection")
            if any(item.get("shared") for item in rows.values()):
                raise ValueError("index: unexpected shared steps")
        if body.get("review_only") or body.get("audience", "execution") != "execution":
            raise ValueError("review-only original")
        return lines, body, path
    except (KeyError, ValueError, OSError, TypeError, AttributeError) as exc:
        gaps.append(f"{affected}: invalid catalog source {exc}")
        return None


def plan_cases(markdown, agent, request, *, resolver=None):
    """Return an immutable digest of either the selected plan or its missing prerequisites."""
    try:
        result = _plan(markdown, agent, request, resolver=resolver)
        if result["cases"]:
            _check_bindings(result)
    except (AttributeError, KeyError, IndexError, TypeError, ValueError, OSError) as exc:
        result = dict(schema_version="case-plan.v1", cases=[], gaps=[f"invalid source or request: {exc}"])
    result["plan_sha256"] = fingerprint(result)
    return result


def _plan(markdown, agent, request, *, resolver=None):
    """Normalize trace pairs or restore a reviewed catalog via its original reader.

    The host provides execution-only context. Review answers are never fallbacks.
    The returned digest binds the executor and action scope, not permission to run.
    """
    gaps = []
    raw = _read(markdown,"markdown",gaps)
    payload = _read(agent,"agent",gaps)
    selection = request.get("selection",[])
    result = {k:request.get(k) for k in ("project","environment","module","version","selection","actions")}
    result.update(schema_version="case-plan.v1", cases=[], gaps=gaps, strategy=request.get("strategy","explore"),
                  sources={"markdown":fingerprint(raw),"agent":fingerprint(payload)}, references=[])
    result["templates"] = request.get("templates", {})
    result["originals"] = {"agent": str(agent), "markdown": str(markdown)}
    if result["strategy"] not in ("explore","explore-chrome"):
        gaps.append("strategy: unknown")
    if not isinstance(selection,list) or not selection or not all(isinstance(x,str) and x for x in selection) or len(selection)!=len(set(selection)):
        gaps.append("selection: empty or ambiguous")
        return result
    for key in ("project","environment","module","version","actions"):
        if not request.get(key):
            gaps.append(key + ": missing")
    if gaps:
        return result
    try:
        lines = raw.decode("utf-8-sig").splitlines()
        body = json.loads(payload, object_pairs_hook=_strict_object)
    except (ValueError, UnicodeError):
        gaps.append("Unreadable source")
        return result
    if not isinstance(body, dict):
        gaps.append("agent: expected a nonempty case collection")
        return result
    if body.get("review_only") or body.get("audience", "execution") != "execution":
        gaps.append("agent: review-only source")
        return result
    catalog = {}
    source_agent = Path(agent)
    if body.get("format") == "reviewed-authoring.v1":
        catalog = _catalog_rows(body, raw, request, gaps)
        if gaps:
            return result
        restored = _catalog_inputs(catalog, result)
        if not restored or gaps:
            return result
        lines, body, source_agent = restored
    if not body.get("cases"):
        gaps.append("agent: expected a nonempty case collection")
        return result
    version = body.get("content_version",body.get("version"))
    declarations = [m.group(1) for line in lines
                    if (m := re.match(r"(?:<!--\s*)?(?:稿件版本|版本|评审稿)[：:\s]+([^\s。<>]+)", _node(line)))]
    if (not version or request["version"] != version or declarations != [version]
            or body.get("version", version) != version):
        gaps.append("version: mixed or absent")
    if body.get("format") == "tca.agent-review.v1":
        for key in ("candidate", "source_catalog"):
            if key == "candidate" or key in body:
                name = {"candidate": "candidate.json", "source_catalog": "source-catalog.json"}[key]
                if body.get(key) != name:
                    gaps.append(key + ": unexpected original")
                path = source_agent.parent / name
                content = _read(path, key, gaps)
                result["sources"][key] = fingerprint(content)
                if catalog:
                    ref = next(iter(catalog.values()))["files"].get(name)
                    if ref != dict(path=str(path), sha256=fingerprint(content)):
                        gaps.append(f"{', '.join(selection)}: missing or changed {name}")
                    result["originals"][key] = str(path)
    for key, value in request.get("sources",{}).items():
        if result["sources"].get(key)!=value:
            gaps.append(key+": changed source")
    rules = _references(agent, request, result)
    cases, shared = _resolve(source_agent, body, request, gaps, resolver, catalog)
    if catalog and gaps:
        return result
    legacy = body.get("format") != "tca.agent-review.v1"
    headers = [(n,re.split(r"用例编号[：:]\s*",line)[-1].strip()) for n,line in enumerate(lines)
               if re.search(r"用例编号[：:]",line)]
    ordered = [cid for _, cid in headers]
    actual = [case["id"] for case in cases] if legacy else body["case_ids"]
    if not ordered or len(set(ordered)) != len(ordered) or ordered != actual:
        gaps.append("selection: Markdown and Agent order or scope differ")
    bound = set()
    for cid in selection:
        rows = [c for c in cases if c["id"]==cid]
        start = [n for n,x in headers if x==cid]
        if len(rows)!=1 or len(start)!=1:
            gaps.append(cid+": missing or duplicate selection")
            continue
        case = rows[0]
        pos = start[0]
        end = next((n for n in range(pos + 1, len(lines))
                    if lines[n].strip() and _indent(lines[n]) < _indent(lines[pos])), len(lines))
        level = case.get("level",case["title"][:2])
        parents = _ancestors(lines, pos)
        heading = parents.pop() if parents else ""
        heading = re.sub(r"^「[^」]*」", "", heading)
        title = case["title"]
        if level not in ("P0", "P1", "P2", "P3") or (heading != level + " " + title and
                not (heading == title and re.match(re.escape(level) + r"[- ]", title))):
            gaps.append(cid+": title or level mismatch")
        context = case.get("context", {})
        row = dict(id=cid, level=level, title=case["title"], role=context.get("role",request.get("role")),
                   start=context.get("initial_state",request.get("start")), steps=[])
        if legacy:
            row["module_path"] = parents or [request["module"]]
        else:
            if parents[:len(case["module_path"])] != case["module_path"]:
                gaps.append(cid + ": different module path")
            row.update(module_path=case["module_path"], data=case["data"], methods=case["methods"],
                       sources=case["sources"], role=_context(row["role"]), start=_context(row["start"]))
            fields = [_node(line) for line in lines[pos+1:end]]
            for label, value in (("角色", row["role"]), ("初始状态", row["start"])):
                if "业务条件 / " + label + "：" + str(value) not in fields:
                    gaps.append(cid + ": mixed " + label)
        if not row["role"] or not row["start"] or not case.get("steps"):
            gaps.append(cid+": missing role, start or steps")
        result["cases"].append(row)
        pattern = r"[^\s：:]+\s+.+" if legacy else r"(?:步骤|操作)\s*\d+[：:].+"
        visible = [n for n in range(pos + 1, end) if re.fullmatch(pattern, _node(lines[n]))
                   and (not legacy or _indent(lines[n]) == _indent(lines[pos]))]
        if len(visible) != len(case["steps"]):
            gaps.append(cid + ": extra or missing step")
        seen = set()
        common_pos = 0
        for source in [*shared,*case["steps"]]:
            sid = source["id"]
            key = cid+"."+sid
            if not sid or sid in seen or key in bound:
                gaps.append(key+": duplicate step")
            seen.add(sid)
            bound.add(key)
            shared_step = source in shared
            location = _locate(lines, source, common_pos if shared_step else pos,
                               headers[0][0] if shared_step else end, legacy)
            if location is None:
                gaps.append(key+": action absent or out of order")
                continue
            if shared_step:
                common_pos = location + 1
            else:
                pos = location + 1
                if catalog and not catalog[cid]["lines"][0] <= pos <= catalog[cid]["lines"][1]:
                    gaps.append(key + ": step outside published business")
            info = _execution_fields(source, key, request, rules, gaps)
            step = dict(source, line=location+1)
            step.pop("execution", None)
            if shared_step:
                step["group"] = "common_preconditions"
            for field in ("target","wait","stop","checks","call","ref","effect","before","bind","reentry"):
                if field in info:
                    step[field] = info[field]
            if not all(step.get(k) for k in ("target","wait","stop","checks","data","expected")):
                gaps.append(key+": missing action data or decision rule")
            _checks(step, key, result["module"], gaps)
            if legacy:
                fields = [l.strip().removeprefix("- ") for l in lines[location+1:location+3]]
                if fields != ["参数/数据："+str(step.get("data")), "预期结果："+str(step.get("expected"))]:
                    gaps.append(key+": mixed data or expectation")
            else:
                _human_claims(lines, location, end, step, case["data"], key, gaps)
            if re.search("调用关联|调用用例",source["action"]) and not step.get("call"):
                gaps.append(key+": missing call binding")
            row["steps"].append(step)
    for extra in sorted(set(request.get("steps", {})) - bound):
        gaps.append(extra + ": outside selected steps")
    _check_calls(result["cases"], request, gaps)
    if body.get("dataRule"):
        result["data_rule"] = body["dataRule"]
        if not any(_node(line) == "数据规则：" + body["dataRule"] for line in lines):
            gaps.append("data_rule: mixed or absent")
    return result
