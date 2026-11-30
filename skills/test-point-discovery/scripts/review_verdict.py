"""Resolve explicit review clauses against the displayed rule names."""
import re

VERDICTS = {
    "approved": r"(?:可以|可|确认|同意)?(?:独立|单独)?(?:通过|合入)",
    "returned": r"退回(?:修改|核对)?(?:，另行评审)?",
    "pending": r"(?:待定|待确认|待评审|暂缓|暂不通过)",
}
COLLECTIVE = ("本轮全部", "本次全部", "以上各项", "以上", "全部", "所有条目", "所示条目")


def compact(text):
    return re.sub(r"\s+|[/／]", "", text)


def names_path(name, path):
    # Keep each level in a composite name. Chinese labels may be abbreviated
    # to a prefix of at least two characters if the resulting path is unique.
    ends = {0}
    for part in map(compact, path):
        lengths = range(2, len(part) + 1) if len(part) > 2 and re.fullmatch(
            r"[\u4e00-\u9fff]+", part) else (len(part),)
        ends = {i + n for i in ends for n in lengths if name.startswith(part[:n], i)}
    return len(name) in ends


def named_scope(name, rules):
    candidates = {}
    for rule in rules:
        if name in (compact(rule["id"]), compact(rule["title"])):
            candidates.setdefault(("rule", rule["id"]), set()).add(rule["id"])
        path = tuple(rule["path"])
        for end in range(1, len(path) + 1):
            branch = path[:end]
            if names_path(name, branch) or names_path(name, branch[-1:]):
                candidates.setdefault(("branch", branch), set()).add(rule["id"])
    scopes = {frozenset(ids) for ids in candidates.values()}
    if len(scopes) > 1:
        raise ValueError("简称对应多个范围，请明确完整路径：" + name)
    return set(next(iter(scopes), ()))


def targets(subject, rules, shown):
    subject = re.sub(r"\s+|[/／]", "", subject)
    subject = re.sub(r"^(?:本轮|本次|原版|新版)", "", subject)
    if not subject and len(shown) > 1:
        raise ValueError("多项展示需要明确批复范围")
    if subject in COLLECTIVE or subject in ("均", "都", ""):
        return set(shown)
    selected = set()
    for name in re.split(r"和|与|、", subject):
        matches = named_scope(name, [r for r in rules if r["id"] in shown])
        if not matches and len(shown) == 1:
            sole = next(r for r in rules if r["id"] == shown[0])
            fragment = name.removesuffix("项")
            if name in ("该项", "这项") or (len(fragment) >= 2 and any(
                    fragment in sole[k] for k in ("title", "condition", "expected"))):
                matches = set(shown)
        if not matches:
            # Other explicitly named branches can appear in the reply to a
            # narrower display. They confer no authority over the shown rule.
            matches = named_scope(name, [r for r in rules if r["id"] not in shown])
        if not matches:
            raise ValueError("答复中的条目与具体展示无法对应：" + name)
        selected.update(matches)
    return selected


def check_verdicts(packet, decision):
    reply = decision["reply"]["quote"]
    # Each decision must consume an entire clause. Additional language that
    # changes its effect requires clarification, even beyond the cited basis.
    separator = r"([。；;\n]|[.!！](?=\s|$)|[，,](?!另行评审)|、(?=(?:只|仅)?(?:通过|退回|暂缓|合入)))"
    segments = iter(re.split(separator, reply))
    results = {}
    only_approved = None
    for raw_clause in segments:
        ending_mark = next(segments, "")
        clause = raw_clause.strip()
        bases = {clause}
        if ending_mark in ("。", ".", "！", "!"):
            bases.add(raw_clause.lstrip() + ending_mark)
        if not clause or re.fullmatch(r"(?:隔离验收主持)?(?:答复|回复)（仅模拟本轮评审）", clause):
            continue
        for status, ending in VERDICTS.items():
            match = re.fullmatch(r"(.*?)(?:分别|均|都)?" + ending, clause)
            if match:
                subject = match[1]
                break
            match = re.fullmatch(r"(?:只|仅)?" + ending + r"(.+)", clause)
            if match:
                subject = match[1]
                break
        else:
            raise ValueError("无法核实完整回复中的评审结论，请明确具体条目：" + clause)
        if status == "approved" and re.search(r"不|未|否|暂|待|除|但|如果|假如|若|可能|能否|[？?]", subject):
            raise ValueError("批准范围含有否定、疑问或附加条件：" + clause)
        if "的" in subject:
            # Allow a descriptive noun phrase after the explicit scope only
            # when its vocabulary is grounded in the shown rule.
            subject, description = subject.split("的", 1)
        else:
            description = ""
        ids = targets(subject, packet["rules"], decision["shown"])
        if status == "approved" and clause.startswith(("只", "仅")):
            only_approved = ids if only_approved is None else only_approved & ids
        for key in ids:
            rule = next(r for r in packet["rules"] if r["id"] == key)
            if description and not grounded_description(description, rule):
                raise ValueError("评审范围含未核实的修饰或条件：" + clause)
            if key in results:
                raise ValueError("同一条目有多次或矛盾的结论：" + key)
            results[key] = (status, bases)
    if only_approved is not None and any(status == "approved" and key not in only_approved
                                         for key, (status, _) in results.items()):
        raise ValueError("多项判定与限定的通过范围矛盾")
    for item in decision["items"]:
        status, bases = results.get(item["id"], (None, ()))
        if item["status"] != status or item["basis"] not in bases:
            raise ValueError("条目、判定与实际答复的完整分句不符：" + item["id"])


def grounded_description(description, rule):
    if re.search(r"不|未|否|暂|待|除|但|如果|只|可能|能否|[？?]", description):
        return False
    words = ("及", "与", "本次", "内容", "核对", "终点")
    sources = [rule[key] for key in ("title", "condition", "expected")]
    reachable = {0}
    for start in range(len(description)):
        if start in reachable:
            reachable.update(start + len(word) for word in words if description.startswith(word, start))
            reachable.update(end for end in range(start + 2, len(description) + 1)
                             if any(description[start:end] in source for source in sources))
    return len(description) in reachable
