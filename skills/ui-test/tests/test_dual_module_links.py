"""Both product-map entries share formal module ownership without activating cases."""
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote

import pytest

from tests.test_project_map_entry import CASES, REPO, UI_TEST, invoke
from tests.test_product_case_maps_multi import release_sample

sys.path.insert(0, str(REPO / "tests/test-point-discovery"))
import test_point_publish as point_fixtures


@pytest.mark.parametrize("case_first", [True, False])
def test_product_module_links_work_in_both_publication_orders(tmp_path, case_first):
    points = point_fixtures.PointPublicationTest()
    points.setUp()
    try:
        points.request["owner"].update(group="demo", product="sample-product")
        points.prepare_review()
        scope = ["demo", "sample-product", "sample-system"]
        branch = release_sample(tmp_path, "DEMO-1", ["menu", "records"], title="登记借阅")
        original = (branch / "active.json").read_bytes()
        manifest = tmp_path / "selection.json"
        data = dict(active_branches=[str(branch)], navigation=[
            dict(path=scope + ["menu"], kind="menu"), dict(path=scope + ["menu", "records"], kind="page")],
            display_registry={"systems":{"sample-system":"借阅端"}, "modules":{"menu":"业务","records":"借阅"}})
        manifest.write_text(json.dumps(data), encoding="utf-8")
        args = ["--project-root", points.root, "--group", "demo", "--product", "sample-product"]
        cases = lambda: invoke(CASES / "product_case_map.py", *args, "--ui-test", UI_TEST, "--input", manifest)
        publish = lambda: points.run_publish("apply", points.out, points.root / "review-decision.json", *args)
        for action in ([cases, publish] if case_first else [publish, cases]):
            result = action()
            assert result.returncode == 0, result.stderr
        product = points.root.joinpath(*scope[:2])
        totals = [product / "test-points/总测试点.md", product / "test-case/总功能测试用例.md"]
        formal = product / "test-points/模块/借阅.md"
        for total in totals:
            body = total.read_text(encoding="utf-8")
            url = re.search(r"\[借阅\]\(([^)]+)\)", body)
            assert url and (total.parent / unquote(url[1])).resolve() == formal.resolve()
        assert (branch / "views/human.md").as_uri() in body and (branch / "active.json").read_bytes() == original
        points.reply = "原版登记退回"
        points.review["items"] = [dict(id="limit", status="returned", basis=points.reply)]
        points.record_evidence()
        for action in [publish, cases]:
            result = action()
            assert result.returncode == 0, result.stderr
        assert "第四本" not in formal.read_text(encoding="utf-8")
        for total in totals:
            body = total.read_text(encoding="utf-8")
            url = re.search(r"\[借阅\]\(([^)]+)\)", body)
            assert url and (total.parent / unquote(url[1])).resolve() == formal.resolve()
        snapshot = {p:p.read_bytes() for p in [*totals, formal]}
        data["display_registry"]["modules"]["menu"] = "其他业务"
        manifest.write_text(json.dumps(data), encoding="utf-8")
        conflict = cases()
        assert conflict.returncode and all(x in conflict.stderr for x in ["demo", "sample-product", "借阅端", "业务", "其他业务", "借阅"])
        assert all(p.read_bytes() == value for p, value in snapshot.items())
        points.request["owner"]["system"] = "第二借阅端"
        points.out = points.root / "another-owner"
        assert points.build().returncode == 0
        points.review["version"] = json.loads((points.out / "review.json").read_bytes())["version"]
        points.shown = points.run_publish("show", points.out).stdout.strip()
        points.record_evidence()
        rejected = publish()
        assert rejected.returncode and all(x in rejected.stderr for x in ["demo", "sample-product", "第二借阅端", "业务", "借阅"])
        assert all(p.read_bytes() == value for p, value in snapshot.items())
        assert list(formal.parent.iterdir()) == [formal]
    finally:
        points.doCleanups()


def test_independent_packages_use_identical_link_contracts():
    assert (UI_TEST / "scripts/ui_test_core/point_module_links.py").read_bytes() == (
        REPO / "skills/test-point-discovery/scripts/point_module_links.py").read_bytes()
