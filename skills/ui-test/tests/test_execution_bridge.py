import json
import hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import pytest

from scripts.ui_test_core.case_intake import plan_cases, bind_values
from scripts.ui_test_core.result_checks import verify_step, sample
from scripts.ui_test_core.task_journal import TaskJournal


def material(tmp_path):
    cases = []
    lines = ["# 资料", "版本 v1"]
    for key, level, action in [("NEW", "P2", "提交资料"), ("CHECK", "P3", "核对资料")]:
        step = dict(id="01", action=action, data="材料", expected="名称一致")
        cases.append(dict(id=key, level=level, title=level+" "+action, steps=[step]))
        lines.extend(["- "+level+" "+action, "  - 用例编号："+key, "  - 01 "+action,
                      "    - 参数/数据：材料", "    - 预期结果：名称一致"])
    md, agent = tmp_path/"a.md", tmp_path/"a.json"
    md.write_text("\n".join(lines), encoding="utf8")
    agent.write_text(json.dumps(dict(version="v1", cases=cases)), encoding="utf8")
    context = dict(version="v1", project="test", module="资料", environment="offline",
                   selection=["NEW","CHECK"], role="操作员", start="资料页", actions=["read"],
                   steps={key+".01": dict(target="资料名", wait="列表就绪", stop="重名停止",
                          checks=[dict(id="name", expected="名称一致", source="条款一")])
                          for key in ("NEW", "CHECK")})
    context["steps"]["NEW.01"]["call"] = dict(case="CHECK", version="v1", params={"name":"$name"},
        role="操作员", object_ref="$name", return_check="CHECK.01", resume="end")
    return md, agent, context


def test_pair(tmp_path):
    md, agent, req = material(tmp_path)
    result = plan_cases(md, agent, req)
    assert result["gaps"] == []
    assert [c["level"] for c in result["cases"]] == ["P2", "P3"]
    assert result["strategy"] == "explore"
    req["selection"].pop()
    assert "CHECK" in str(plan_cases(md, agent, req)["gaps"])
    req["selection"].append("CHECK")
    req["steps"]["CHECK.01"]["call"] = dict(req["steps"]["NEW.01"]["call"], case="NEW")
    assert "cycle" in str(plan_cases(md, agent, req)["gaps"])
    md.write_text(md.read_text(encoding="utf8").replace("v1","v2"),encoding="utf8")
    assert "version" in str(plan_cases(md, agent, req)["gaps"])


def test_no_review_answers(tmp_path):
    md, agent, req = material(tmp_path)
    req["steps"]["CHECK.01"] = {"review_only": True, "target":"秘密答案"}
    assert "CHECK.01" in str(plan_cases(md, agent, req)["gaps"])
    req["selection"] = ["NEW","NEW"]
    assert "selection" in str(plan_cases(md,agent,req)["gaps"])


def test_same_object(tmp_path):
    rule = {"name":"{mmdd}材料{suffix}", "title":"{mmdd}材料"}
    first = bind_values(tmp_path/"one.json", "task", rule, 1729987200003)
    assert first["name"].endswith("003")
    assert first == bind_values(tmp_path/"one.json", "task", rule, 1739987200044)
    with pytest.raises(ValueError):
        bind_values(tmp_path/"one.json", "other", rule, 1739987200044)


@pytest.mark.parametrize("route", ["explore", "explore-chrome"])
def test_field_identity_and_independent_verdicts(route):
    check = dict(id="r", area="正文区", target="正文", wait="已就绪", compare="equal", expected="甲\n乙")
    fact = dict(id="r", area="正文区", ready=True, row="x", field_row="x", field="正文",
                controls=1, value="甲\n乙", evidence="图一")
    def verify(**changes):
        return verify_step(route, [check], [dict(fact, **changes)])["status"]
    assert verify() == "passed"
    assert verify(value="甲乙") == "mismatch"
    assert verify(ready=False) == "not-ready"
    for changes in [dict(controls=2),dict(row="z"),dict(field="", placeholder="文本"),dict(area="标题")]:
        assert verify(**changes) == "unreadable"
    assert verify(label="正文", field="") == "passed"
    result = verify_step(route, [check, dict(check,id="n")], [fact])
    assert result["status"] != "passed" and result["results"][1]["status"] == "not-run"


def grant(**updates):
    return dict(dict(task="T", project="P", environment="lab", plan="v", target="row",
                     policy="only-this-row", allowed=["submit","approve","send"], role="owner",
                     strategy="explore-chrome", run="r", attempt="1"),**updates)


def test_exclusive_across_attempts_and_sealed_publish(tmp_path):
    path = tmp_path/"journal.db"
    def click(i):
        try:
            return TaskJournal(path, grant(attempt=str(i))).begin("submit")
        except ValueError:
            return None
    with ThreadPoolExecutor(4) as pool:
        records = list(pool.map(click,range(8)))
    assert sum(bool(r) for r in records) == 1
    j = TaskJournal(path,grant(strategy="explore", model_scope="approved"))
    with pytest.raises(ValueError):
        j.begin("submit")
    with pytest.raises(ValueError):
        j.begin("approve", after=["submit"])
    j.resolve("submit", "verified", dict(read_only=True, owner_stopped=True, receipt="lookup",
              target="row",outcome="verified",reservation=next(r for r in records if r)))
    with pytest.raises(ValueError):
        j.begin("submit")
    j.seal("stage", {"outcome":"complete"})
    with pytest.raises(OSError):
        j.publish("stage", lambda receipt: (_ for _ in ()).throw(OSError()))
    assert j.publish("stage", lambda receipt:receipt["outcome"]) == "complete"
    with pytest.raises(ValueError):
        j.seal("stage", {"outcome":"changed"})


def test_untriggered_only_and_confirmation(tmp_path):
    j = TaskJournal(tmp_path/"log",grant())
    reservation = j.begin("submit")
    proof=dict(read_only=True,owner_stopped=True,receipt="lookup",target="row",
               outcome="not-triggered",reservation=reservation)
    for bad in ["timeout",dict(proof,owner_stopped=False),dict(proof,target="other")]:
        with pytest.raises(ValueError):
            j.resolve("submit","not-triggered",bad)
    j.resolve("submit","not-triggered",proof)
    with pytest.raises(ValueError):
        j.dispatch(reservation)
    token2 = j.begin("submit")
    with pytest.raises(ValueError):
        j.record(reservation,"triggered", "stale")
    j.dispatch(token2)
    with pytest.raises(ValueError):
        j.dispatch(token2)
    j.record(token2,"triggered","实际点击")
    with pytest.raises(ValueError):
        j.resolve("submit","not-triggered","错误重试")
    with pytest.raises(ValueError):
        j.confirm(token2, "other", "only-this-row")
    j.confirm(token2,"row","only-this-row")
    with pytest.raises(ValueError):
        j.confirm(token2,"row","only-this-row")
    j.record(token2,"confirmed","实际确认一次")
    j.record(token2,"feedback","自然响应成功")
    j.record(token2,"verified","列表唯一记录")
    assert j.begin("approve",after=["submit"])


def test_return_identity(tmp_path):
    j=TaskJournal(tmp_path/"log",grant())
    binding=dict(caller="create.x", case="review",version="v", selection=["review"],
                 params={"name":"row"}, role="owner", object_ref="row", return_check="review.ok", resume="create.y")
    j.call(binding,stable_id="34")
    other=TaskJournal(tmp_path/"log",grant(run="later"))
    for bad in [[],[{"name":"row","id":"23"}],[{"name":"row","id":"34"}]*2]:
        with pytest.raises(ValueError):
            other.resume("create.x",bad,"review.ok", True)
    with pytest.raises(ValueError):
        other.resume("create.x",[{"name":"row","id":"34"}],"review.ok",False)
    assert other.resume("create.x",[{"name":"row","id":"34"}],"review.ok",True)["resume"] == "create.y"
    with pytest.raises(ValueError):
        TaskJournal(tmp_path/"log",grant(environment="other"))


def test_rerun_equivalence():
    item=dict(id="C",version="v1", step="S", risk="shared", mode="read",
              business="covered", written="ready", start="list", target="unique")
    runs=[]
    def read(row):
        runs.append(row)
        return dict(start="list",target="unique",attempt=str(len(runs)),wait="loaded",actual="one",evidence="raw"+str(len(runs)),status="passed")
    report=sample([item,dict(item,id="D")],["C"],read)
    assert len(runs)==2 and report[0]["stability"]=="consistent" and not report[1]["attempts"]
    assert sample([dict(item,mode="write")],["C"],read)[0]["stability"]=="unproven"
    assert len(runs)==2
