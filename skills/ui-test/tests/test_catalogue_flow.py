"""Library catalogue rehearsal. All observations, grants and actions are synthetic."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from scripts.ui_test_core.case_intake import bind_values, fingerprint
from scripts.ui_test_core.case_session import Session, replay_sample


def cli(folder, command, payload, expected_exit=0):
    request = folder / (command + ".json")
    request.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf8")
    script = Path(__file__).resolve().parents[1] / "scripts" / "ui_test_suite.py"
    env = os.environ.copy()
    env.pop("UI_TEST_SUITE", None)
    proc = subprocess.run([sys.executable, "-B", str(script), command, str(request)],
                          cwd=folder, env=env, capture_output=True, encoding="utf8")
    assert proc.returncode == expected_exit, (proc.stderr, proc.stdout)
    return json.loads(proc.stdout)


def catalogue(folder):
    req = dict(markdown="catalogue.md", agent="catalogue.json", project="图书馆演练",
               module="书目", environment="offline", selection=["ENTRY", "REVIEW"],
               actions=["read", "submit", "approve", "publish"], version="v2",
               templates={"name": "馆藏目录{mmdd}-{suffix}"}, strategy="explore-chrome",
               role="编目员", start="书目列表", steps={})
    lines = ["# 书目", "版本 v2"]
    cases = []
    for cid, title, steps in [
        ("ENTRY", "上架书目", [
            ("pick", "填写书目名", "$name", dict(bind="name")),
            ("check", "核对借阅人和人数", "选择正确", {}),
            ("submit", "提交复核", "已提交", dict(effect="submit", before=["pick", "check"])),
            ("call", "调用用例核对书目", "已复核", dict(call=dict(
                case="REVIEW", version="v2", role="编目员", params={"name": "$name"},
                object_ref="$name", return_check="REVIEW.done", resume="ENTRY.back"))),
            ("back", "查找已复核书目", "$name", {}),
            ("publish", "上架", "已上架", dict(effect="publish", before=["back"])),
        ]),
        ("REVIEW", "复核书目", [
            ("find", "按全名定位书目", "$name", {}),
            ("approve", "确认复核", "已复核", dict(effect="approve", before=["find"])),
            ("done", "在已复核列表核对书目", "$name", {}),
        ]),
    ]:
        case = dict(id=cid, title=title, level="P0", steps=[])
        cases.append(case)
        lines.extend(["- P0 " + title, "  - 用例编号：" + cid])
        for sid, action, expected, extra in steps:
            data = "复核意见留空" if sid == "approve" else "书目样本"
            case["steps"].append(dict(id=sid, action=action, expected=expected, data=data))
            lines.extend([f"  - {sid} {action}", "    - 参数/数据：" + data,
                          "    - 预期结果：" + expected])
            checks = [dict(id="name", expected=expected, source="编目规则/" + sid)]
            if sid == "check":
                checks = [dict(id=key, target=label, expected=value, claim=expected, source="选取规则")
                          for key, label, value in [("reader", "借阅人", "甲"), ("count", "已选人数", 1)]]
            if "effect" in extra:
                extra["reentry"] = "先查原件并核实当前状态"
            req["steps"][cid + "." + sid] = dict(
                target="书目名" if expected == "$name" else "状态",
                wait="列表加载完成", stop="对象不唯一时停止", checks=checks, **extra)
    (folder / req["markdown"]).write_text("\n".join(lines), encoding="utf8")
    (folder / req["agent"]).write_text(json.dumps(dict(version="v2", cases=cases)), encoding="utf8")
    return req


def test_catalogue_handoff_and_recovery(tmp_path):
    req = catalogue(tmp_path)
    plan = cli(tmp_path, "case-plan", req)
    assert [s["id"] for s in plan["cases"][0]["steps"]] == [
        "pick", "check", "submit", "call", "back", "publish"]
    assert cli(tmp_path, "case-plan", dict(req, version="v1"), 2)["gaps"]
    task = "catalogue"
    receipt = tmp_path / "binding.json"
    values = bind_values(receipt, task, plan["templates"], 1750000000123)
    name = values["name"]
    assert name.endswith("-123")

    def session(n):
        restored = bind_values(receipt, task, plan["templates"], 1750000000123 + n)
        assert restored == values
        grant = {k: plan[k] for k in ("project", "environment", "strategy")}
        grant.update(task=task, run="demo", attempt=str(n), target=name, policy="one-book",
                     role=req["role"], plan=plan["plan_sha256"], allowed=req["actions"],
                     approval_ref="offline-fixture")
        return Session(tmp_path / "ledger", plan, grant, values=restored)

    def fact(key, label, value):
        return dict(id=key, area="书目", label=label, controls=1, value=value, ready=True,
                    evidence="offline", stable_id="book", tab="t", initial_tab="t", readback="independent")

    def effect(s, case, step):
        ticket = s.reserve(case, step, values)
        s.journal.dispatch(ticket)
        for state in ("triggered", "feedback", "verified"):
            s.journal.record(ticket, state, "synthetic-" + state)

    book = [fact("name", "书目名", name)]
    selection = [fact("reader", "借阅人", "甲"), fact("count", "已选人数", 1)]
    for i in range(1, 4):
        early = session(i)
        early.check("ENTRY", "pick", book)
        early.check("ENTRY", "check", selection[:1])
        with pytest.raises(ValueError):
            effect(early, "ENTRY", "submit")
    start = session(4)
    assert not [e for e in start.journal.events() if e["kind"] == "operation"]
    start.check("ENTRY", "pick", book)
    start.check("ENTRY", "check", selection)
    effect(start, "ENTRY", "submit")
    start.enter_call("ENTRY", "call", "book")
    review = session(5)
    review.check("REVIEW", "find", book)
    effect(review, "REVIEW", "approve")
    finish = session(6)
    row = dict(name=name, id="book")
    with pytest.raises(ValueError):
        finish.return_call("ENTRY", "call", [row])
    finish.check("REVIEW", "done", book)
    with pytest.raises(ValueError):
        finish.return_call("ENTRY", "call", [row, row])
    finish.return_call("ENTRY", "call", [row])
    finish.check("ENTRY", "back", book)
    effect(finish, "ENTRY", "publish")
    journal = finish.journal
    journal.seal("final", {"title": name})
    with pytest.raises(OSError):
        journal.publish("final", lambda _: (_ for _ in ()).throw(OSError("offline")))
    assert journal.publish("final", dict) == {"title": name}
    clicks = [(e["attempt"]["attempt"], e["name"]) for e in journal.events()
              if e["payload"].get("state") in ("triggered", "confirmed")]
    assert clicks == [("4", "submit"), ("5", "approve"), ("6", "publish")]
    observations = [dict(case_id="ENTRY", step_id="check", facts=selection)]
    results = cli(tmp_path, "case-verify", dict(plan=plan, rows=observations, values=values))
    assert [r["status"] for r in results].count("not-run") == 8
    assert [r["actual"] for r in results[1]["results"]] == ["甲", 1]


def test_six_attempts_are_one_history_not_two_independent_reads(tmp_path):
    from test_evidence_query import publish

    sources = []
    for n, step in enumerate(["pick", "check", "check", "submit", "approve", "publish"], 1):
        run = f"demo-{n}"
        case = "REVIEW" if step == "approve" else "ENTRY"
        stage = publish(tmp_path, run, case=case, page="catalogue", step=step,
                        obj="book", status="blocked" if n < 4 else "passed")
        binding = dict(run_id=run, attempt_id="1", source_branch_id="main", case_id=case,
                       step_id=step, result_id=f"read-{n}", branch_id="books",
                       version="v2", clause_ref="编目规则/" + step, expected="ready")
        sources.append(cli(tmp_path, "case-index", dict(source=str(stage), bindings=[binding])))
    query = dict(sources=sources, scope=dict(branch_id="books"))
    history = cli(tmp_path, "case-history", query)
    assert history["actions_taken"] == 0
    assert {h["run_id"] for h in history["hits"]} == {f"demo-{i}" for i in range(1, 7)}
    query["scope"] = dict(result_id="read-6")
    hit, = cli(tmp_path, "case-history", query)["hits"]
    assert hit["clause_ref"] == "编目规则/publish" and hit["screenshots"][0]["verified"]
    (stage / "screen.png").unlink()
    broken, = cli(tmp_path, "case-history", query)["hits"]
    assert broken["gaps"] and not broken["screenshots"][0]["verified"]


@pytest.mark.parametrize("change, expected", [
    ({}, "consistent"), ({"actual": "下架"}, "different"),
    ({"target": "other"}, "unproven"), ({"attempt": 1}, "unproven"),
    ({"evidence": "view-1"}, "unproven"), ({"wait": ""}, "unproven"),
])
def test_recheck_book_from_equivalent_start(change, expected):
    rows = [dict(id="BOOK", version="v2", step="back", start="书目列表", target="book",
                 written="ready", risk="shared", business="通过", mode="read")]
    selection = ["BOOK"]
    approval = dict(selection=selection, snapshot=fingerprint(rows), environment="demo",
                    project="library", mode="read", approval_ref="simulation", safe_start=True)
    first = dict(start="书目列表", target="book", wait="加载完成", status="passed",
                 actual="上架", attempt=1, evidence="view-1")
    attempts = iter([first, {**first, "attempt": 2, "evidence": "view-2", **change}])
    report, = replay_sample(rows, selection, approval, lambda _: next(attempts))
    assert report["stability"] == expected and len(report["attempts"]) == 2
