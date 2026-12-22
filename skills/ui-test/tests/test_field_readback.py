"""Offline Playwright fixtures. Both producers use their existing observation entry points."""
import json
import os
from pathlib import Path
import subprocess

import pytest

from scripts.ui_test_core.result_checks import verify_step


ROOT = Path(__file__).resolve().parent


def run_offline(work_dir):
    if not all(os.environ.get(k) for k in ("EX02_PLAYWRIGHT", "EX02_OBSERVER", "EX02_CHROME")):
        pytest.skip("Set the selected offline Playwright, explore and explore-chrome paths")
    proc = subprocess.run(["node", str(ROOT / "field_readback_offline.cjs")],
                          capture_output=True, encoding="utf-8", timeout=600, cwd=work_dir)
    assert proc.returncode == 0, proc.stderr
    if os.environ.get("EX02_OUT"):
        (Path(os.environ["EX02_OUT"]) / "observations-offline.json").write_text(proc.stdout,encoding="utf8")
    return json.loads(proc.stdout)


def test_same_business_verdict_from_independent_dom_observations(tmp_path):
    import runpy
    pairs = {}
    rows = run_offline(tmp_path)
    for row in rows:
        facts = row["facts"]
        checks = row["fields"]
        route = row["strategy"]
        result = verify_step(route, checks, facts)
        assert result["status"] == row["status"], row
        read = row["readback"]
        assert (read["status"] == "passed") == (row["status"] == "passed"), row
        assert facts == (read.get("control") or read["page_result"])["field_facts"]
        if route == "explore-chrome":
            assert all(f["initial_tab"] == f["tab"] == read["binding"]["targetId"] and
                       f["readback"] == "independent" for f in facts)
        if row["id"].startswith("selection-"):
            assert len(result["results"]) == 2 and result["results"][0]["status"] == "passed"
        if row["id"] == "same-row":
            assert result["results"][0]["ownership"] == "same-row"
        if row["id"] == "label":
            assert result["results"][0]["ownership"] == "label"
        if row.get("receipt"):
            receipt = row["receipt"]
            publisher = runpy.run_path(str(Path(os.environ["EX02_CHROME"]) / "publish.py"))
            plan = dict(receipt["step"], intent="只读标题",expected_result="核对标题")
            archived = publisher["recorded_step"](plan,receipt["row"],receipt["binding"],None,{},require_origin=True)
            assert archived["control"]["field_facts"] == facts
        pairs.setdefault(row["id"], {})[route] = result["results"]
    for name, routes in pairs.items():
        assert routes["explore"] == routes["explore-chrome"], name
    if os.environ.get("EX02_OUT"):
        path = Path(os.environ["EX02_OUT"])
        (path / "comparison.json").write_text(json.dumps(pairs,ensure_ascii=False,indent=2), encoding="utf8")


def test_archive_conversion_keeps_unproven_selector_blocked():
    record = dict(status="blocked",verification_actor="playwright",
                  reason="字段关联未核实",control=dict(label=None,accessible_name="请输入",
                  selector='row[name="标题"] >> input', gap="字段关联未核实"),
                  control_result=dict(status="passed",actual=dict(value="样例")))
    import shutil
    if not shutil.which("node"):
        pytest.skip("Node required to convert the historical receipt")
    program = """const f=require(process.argv[1]);
      const row=JSON.parse(process.argv[2]);
      console.log(JSON.stringify(f.factsFromReadback(row,{id:'title',strategy:'explore-chrome'})));"""
    proc = subprocess.run(["node","-e",program,str(ROOT.parent/"scripts/field_readback.cjs"),json.dumps(record)],
                          capture_output=True,encoding="utf-8",check=True)
    facts = json.loads(proc.stdout)
    assert len(facts)==1 and facts[0]["value"]=="样例" and not facts[0].get("label")
    assert not facts[0].get("tab") and not facts[0].get("row")
    result = verify_step("explore-chrome", [dict(id="title",area="新建",target="标题",expected="样例",wait="显示")],facts)
    assert result["status"]=="unreadable"
