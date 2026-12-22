from copy import deepcopy
import pytest
from scripts.ui_test_core.case_intake import fingerprint
from scripts.ui_test_core.case_session import Session, run_observations, replay_sample


def inputs():
    check = dict(area="表单", target="值", expected="好", id="r", wait="ready",source="3.1")
    s = dict(id="read", checks=[check], wait="ready", target="值")
    plan = dict(project="demo", environment="offline", module="editor", version="v1",
                selection=["A"], strategy="explore-chrome", actions=["read","save"], gaps=[],
                cases=[dict(id="A",role="writer",steps=[s, dict(s,id="write",effect="save",before=["read"])])])
    plan["plan_sha256"] = fingerprint(plan)
    grant=dict(task="t",run="1",attempt="1",target="row",role="writer",project="demo",
               environment="offline", plan=plan["plan_sha256"],policy="one-row",
               strategy="explore-chrome",allowed=plan["actions"],approval_ref="simulated")
    fact=dict(id="r", area="表单", value="好", ready=True,label="值",controls=1,evidence="local-view",
              tab="1",initial_tab="1",readback="independent")
    return plan,grant,fact


def test_qualified_side_effect_and_recovery(tmp_path):
    plan,grant,fact = inputs()
    journal=tmp_path/"receipts"
    s=Session(journal, plan, grant)
    with pytest.raises(ValueError):
        s.reserve("A","write",{})
    assert s.check("A","read",[dict(fact,value="差")])["status"]=="mismatch"
    with pytest.raises(ValueError):
        s.reserve("A","write",{})
    assert s.check("A","read",[fact])["status"]=="passed"
    reservation=s.reserve("A","write",{})
    s.journal.dispatch(reservation)
    s.journal.record(reservation,"triggered","one click")
    other=Session(journal,plan,dict(grant,run="2"))
    with pytest.raises(ValueError):
        other.reserve("A","write",{})
    with pytest.raises(ValueError):
        Session(journal,plan,dict(grant,allowed=["other"]))
    with pytest.raises(ValueError):
        Session(journal,dict(plan,actions=["other"]),grant)


def test_strategy_binding_and_same_tab(tmp_path):
    plan,grant,fact = inputs()
    with pytest.raises(ValueError):
        Session(tmp_path/"log",plan,dict(grant,strategy="explore"))
    both = dict(fact, readback="independent", tab="1", initial_tab="1")
    result=run_observations(plan, [dict(case_id="A",step_id="read",facts=[both])])
    assert result[0]["status"]=="passed" and result[1]["status"]=="not-run"
    assert run_observations(plan,[dict(case_id="A",step_id="read",facts=[dict(both,tab="2")])])[0]["status"]=="unreadable"
    with pytest.raises(ValueError):
        run_observations(dict(plan, gaps=["bad"]),[])


def test_risk_stability_and_approval():
    rows=[dict(id="A",version="v",step="s1",start="list",target="one",business="通过",
               written="ready",risk="volatile",mode="read"),dict(id="B",version="v")]
    calls=[]
    def read(item):
        calls.append(item)
        return dict(start="list",target="one",actual="one",evidence="image"+str(len(calls)),wait="ready",status="passed",attempt=len(calls))
    result=replay_sample(rows,["A"],None,read)
    assert result[0]["execution"]=="not-run" and not calls
    grant=dict(selection=["A"],snapshot=fingerprint(rows),environment="local",project="demo",
               mode="read",approval_ref="simulation",safe_start=True)
    assert replay_sample(rows,["A"],grant,read)[0]["stability"]=="consistent"
    assert len(calls)==2
    replay_sample(rows,["A"],dict(grant,safe_start=False),read)
    assert len(calls)==2


def test_call_and_recovery_require_current_verified_return(tmp_path):
    plan, grant, fact = inputs()
    case = plan["cases"][0]
    read = case["steps"][0]
    read["checks"][0]["expected"] = "$name"
    fact["value"] = "row"
    call = dict(caller="A.call", case="B", selection=["B"], params={"name":"$name"},
                object_ref="$name", role="writer", version="v1", return_check="B.done", resume="A.back")
    case["steps"].extend([dict(read,id="call",call=call), dict(read,id="back"),
                          dict(read,id="notify",effect="notify",before=["back"])])
    plan["cases"].append(dict(id="B",role="writer",steps=[
        read,dict(read,id="approve",effect="approve"),dict(read,id="done")]))
    plan["selection"].append("B")
    plan["actions"].extend(["approve","notify"])
    del plan["plan_sha256"]
    grant["plan"] = plan["plan_sha256"] = fingerprint(plan)
    values = {"name":"row"}
    def restart(run):
        return Session(tmp_path/"effects",plan,dict(grant,run=run),values=values)
    def perform(s, cid, step):
        ticket = s.reserve(cid,step,values)
        s.journal.dispatch(ticket)
        for state in ("triggered","feedback","verified"):
            s.journal.record(ticket,state,"mock")
    first = restart("one")
    first.check("A","read",[fact])
    perform(first,"A","write")
    first.enter_call("A","call","ID")
    second = restart("two")
    row = dict(name="row",id="ID")
    with pytest.raises(ValueError):
        perform(second,"B","approve")
    sibling = restart("sibling")
    fact = dict(fact,stable_id="ID")
    with pytest.raises(ValueError):
        sibling.check("B","done",[fact])
    with pytest.raises(ValueError):
        second.check("B","read",[dict(fact,stable_id="wrong")])
    second.check("B","read",[fact])
    perform(second,"B","approve")
    with pytest.raises(ValueError):
        second.return_call("A","call",[row])
    second.check("B","done",[fact])
    second.return_call("A","call",[row])
    last = restart("three")
    last.check("A","back",[fact])
    with pytest.raises(ValueError):
        perform(last,"A","notify")
    with pytest.raises(ValueError):
        last.check("B","done",[dict(fact,stable_id="wrong")])
    last.check("B","done",[fact])
    with pytest.raises(ValueError):
        last.return_call("A","call",[dict(row,id="other")])
    last.return_call("A","call",[row])
    with pytest.raises(ValueError):
        perform(last,"A","notify")
    last.check("A","back",[dict(fact,stable_id="ID")])
    perform(last,"A","notify")
    with pytest.raises(ValueError):
        perform(last,"A","notify")


def test_unknown_readings_and_strategy_change(tmp_path):
    from scripts.ui_test_core.result_checks import sample
    item = dict(id="a",risk="shared",written="ready",mode="read",start="s",target="o",step="1")
    for bad in (None,"ok"):
        attempts = iter(["first","second"])
        result = sample([item],["a"],lambda r: dict(start="s",target="o",status="passed",
                        actual=bad,wait="loaded",attempt=next(attempts)))
        assert result[0]["stability"]=="unproven"
    plan,grant,fact=inputs()
    s = Session(tmp_path/"db",plan,grant)
    s.check("A","read",[fact])
    s.reserve("A","write",{})
    with pytest.raises(ValueError):
        s.journal.resolve("save","not-triggered","timeout")
    del plan["plan_sha256"]
    plan["strategy"]="explore"
    plan["plan_sha256"]=fingerprint(plan)
    other = Session(tmp_path/"db",plan,dict(grant,plan=plan["plan_sha256"],strategy="explore",
                    model_scope="simulation",run="2"))
    assert other.journal.events()[-1]["name"]=="save"
    other.check("A","read",[fact])
    with pytest.raises(ValueError):
        other.reserve("A","write",{})
