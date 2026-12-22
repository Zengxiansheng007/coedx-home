"""Re-query a published binding after a single item of evidence changes."""
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ui_test_core.evidence_query import _reading


@pytest.mark.parametrize("mutation, error", [
    ("missing", "missing_result_evidence"), ("digest", "digest_mismatch"),
    ("pointer", "invalid_result_evidence"), ("escape", "unsafe_path"),
    ("type", "invalid_result_evidence"),
])
def test_query_rechecks_false_after_publication(tmp_path, mutation, error):
    source = tmp_path / "运行" / "r1" / "observations.json"
    file = tmp_path / "after.json"
    file.write_bytes(b'{"rows":[false,0]}')
    ref = dict(file=file.name, pointer="/rows/0", sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    reading = dict(result_id="other", status="passed", expected=False, actual=False, evidence=ref)

    def query():
        item = dict(run_id="r1", case_id="c1", step_id="s1", attempt_id="a1",
                    source_branch_id="b1", result_id="other", version="v1", status="passed",
                    artifacts={"observations.json": {"path": str(source)}}, pointer="/step", gaps=[])
        gaps = []
        _reading(item, {"result_id": "other", "expected": False}, [reading], True, gaps)
        return item, gaps

    found, gaps = query()
    assert not gaps and found["actual"] is False and found["result_status"] == "passed"
    if mutation == "missing":
        file.unlink()
    elif mutation == "digest":
        file.write_bytes(b"{}")
    elif mutation == "pointer":
        ref["pointer"] = "/rows/99"
    elif mutation == "type":
        ref["pointer"] = "/rows/1"
    else:
        ref["file"] = "../after.json"
    found, gaps = query()
    assert found["actual"] is None and found["result_status"] == "pending"
    assert gaps[0]["code"] == error


def test_bound_reading_rejects_same_value_from_another_result(tmp_path):
    source = tmp_path / "运行" / "r1" / "observations.json"
    file = tmp_path / "case-facts-1.json"
    file.write_text(json.dumps([dict(id="neighbor", value=False)]))
    item = dict(run_id="r1", case_id="c1", step_id="s1", attempt_id="a1", case_plan_sha256="a"*64,
                source_branch_id="b1", result_id="other", version="v1", status="passed",
                artifacts={"observations.json": {"path": str(source)}}, pointer="/step", gaps=[])
    ref = dict(file=file.name, pointer="/0/value", sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    reading = dict(result_id="other", status="passed", expected=False, actual=False, evidence=ref)
    gaps = []
    _reading(item, {"result_id": "other", "expected": False}, [reading], True, gaps)
    assert gaps and item["result_status"] == "pending"
