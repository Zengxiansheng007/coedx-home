"""Manual entry after the Skill identifies the user's purpose and eligible work."""
from pathlib import Path
import sys

import guided
from stage_records import CASE, MANUAL, POINT, locate


def _load_parent(owner, module):
    skills = Path(__file__).resolve().parents[2]
    for base in (skills, skills.parent.parent / "skills"):
        directory = base / owner / "scripts"
        if (directory / (module + ".py")).is_file():
            if str(directory) not in sys.path:
                sys.path.insert(0, str(directory))
            return __import__(module)
    raise ValueError(f"请先核对 {owner} 的可用入口")


def enter(root, candidates, intent, request=None, pending="", *, topics=(), approved=(), legacy=()):
    routes = {"p0-report": (CASE, 4), "execution-review": (MANUAL, 1),
              "business-rules": (POINT, 1)}
    if intent == "continue":
        choices = [c for c in candidates if c["owner"] in (CASE, POINT)]
    elif intent in routes:
        choices = [c for c in candidates if (c["owner"], c["stage"]) == routes[intent]]
    else:
        raise ValueError("请核对要接续的工作或单独复核的执行结果")
    loc = locate(root, choices, request, pending)
    if loc["status"] != "ready":
        return loc
    c = loc["candidate"]
    if legacy:
        from legacy_questions import restore
        if topics or c["owner"] == CASE or c["stage"] != 1:
            raise ValueError("请先单独核对原澄清或独立复核记录")
        return restore(loc, legacy)
    if c["owner"] == MANUAL:
        return guided.start(loc, topics)
    if c["owner"] == POINT:
        point = _load_parent(POINT, "point_stages")
        return dict(point.enter(root, [c], topics=topics, approved=approved), pending=pending)
    if topics:
        raise ValueError("用例问题请通过原批次入口登记")
    qa = _load_parent(CASE, "qa_record")
    try:
        if loc["revision"] is None:
            raise ValueError("请从用例入口建立本批次阶段记录")
        restored = qa.resume_record(loc)
        if restored["conflicts"]:
            raise ValueError(str(restored["conflicts"]))
    except (ValueError, OSError) as error:
        return dict(loc, status="blocked", dialogue=loc["dialogue"] + f" 请先核对原批次。{error}")
    return dict(loc, case=restored, dialogue=(loc["dialogue"] + "\n\n" + restored["state"]["chat"]).strip())
