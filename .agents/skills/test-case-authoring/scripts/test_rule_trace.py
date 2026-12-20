"""Acceptance examples are synthetic. No product execution or approval."""
import unittest

import upstream_coverage as trace


class RuleTraceTests(unittest.TestCase):
    def test_audit_starts_from_all_five_and_reverse_checks_even_unlinked_claims(self):
        upstream = [dict(id=str(n), source=f"PRD §{n}", outcomes=[f"result {n}"])
                    for n in range(1, 6)]
        upstream[0]["outcomes"].append("switch remains off")
        steps = [dict(id=f"S{n}", operation=f"do {n}", expected=[dict(text=f"see {n}")])
                 for n in range(1, 5)]
        cases = [dict(id="C", common_preconditions=steps[:1], steps=steps[1:] + [
            dict(id="S5", operation="read status", expected=[dict(text="delivered")])])]
        links = {str(n): [dict(case="C", group="common_preconditions" if n == 1 else "steps",
                               step=f"S{n}", field="expected", text=f"see {n}", outcome=f"result {n}")]
                 for n in range(1, 5)}
        report = trace.audit_selection(cases, upstream, links)
        self.assertEqual([b["status"] for b in report["branches"]],
                         ["部分覆盖", "完整覆盖", "完整覆盖", "完整覆盖", "未覆盖"])
        self.assertEqual(report["branches"][0]["missing"], ["switch remains off"])
        self.assertEqual(report["branches"][-1]["id"], "5")
        self.assertEqual(report["claims"][0]["operation"], "do 1")
        self.assertEqual(report["claims"][0]["matches"][0]["source"], "PRD §1")
        self.assertEqual([(r["step"], r["text"]) for r in report["unlinked"]], [("S5", "delivered")])

    def test_v02_uses_actual_handoff_scope_and_original_outcome_sources(self):
        relation = dict(action="cancel", module="drafts", relation="return to same item")
        outcomes = [dict(node=["edit", "cancel", label], sources=[dict(locator=locator)],
                         reviews={axis: dict(items=[dict(result="通过")]) for axis in ("format", "requirements")})
                    for label, locator in (("closed", "§2"), ("off", "§3"))]
        selected = dict(format_version="v0.2", version="A", scope=["B"], points=1, expectations=2,
                        owner=dict(module="settings"), branches=[dict(id="B", condition="cancel", path=["edit"],
                            relations=[relation], outcomes=outcomes)])
        claim = "closed, off"
        cases = [dict(id="C", steps=[dict(id="S", operation="cancel", expected=[dict(text=claim)])])]
        link = dict(case="C", group="steps", step="S", field="expected", text=claim)
        links = {"B": [dict(link, outcome=name, excerpt=name) for name in ("closed", "off")]}
        result = trace.audit_selection(cases, selected, links)
        self.assertEqual(result["branches"][0]["status"], "完整覆盖")
        self.assertEqual(result["claims"][0]["matches"][1]["source"]["sources"][0]["locator"], "§3")
        self.assertEqual(result["branches"][0]["source"]["relations"], [relation])
        self.assertEqual(result["branches"][0]["source"]["owner"]["module"], "settings")
        with self.assertRaises(ValueError):
            trace.audit_selection(cases, dict(selected, scope=["B", "missing"]), links)
        with self.assertRaises(ValueError):
            trace.audit_selection(cases, selected, {"B": [dict(link, outcome=n) for n in ("closed", "off")]})
        outcomes[1]["reviews"] = {}
        with self.assertRaises(ValueError):
            trace.audit_selection(cases, selected, links)

    def test_pairwise_keeps_mandatory_rows_first_and_avoids_impossible_pairs(self):
        from rule_design import plan_pairs
        from itertools import combinations, product

        domains = dict(role=["owner", "reader"], device=["web", "phone"], state=["old", "new"],
                       language=["zh", "en"])
        invalid = [dict(role="reader", state="new")]
        high = [dict(role="owner", device="phone", state="new", language="en")]
        result = plan_pairs(domains, invalid, high)
        self.assertEqual(result[0], high[0])
        self.assertLess(len(result), 12)
        self.assertEqual(len(result), len({tuple(r.items()) for r in result}))
        for row in result:
            self.assertFalse(invalid[0].items() <= row.items())
        possible = [dict(zip(domains, values)) for values in product(*domains.values())
                    if values[0] != "reader" or values[2] != "new"]
        for a, b in combinations(domains, 2):
            self.assertEqual({(r[a], r[b]) for r in possible}, {(r[a], r[b]) for r in result})
        with self.assertRaises(ValueError):
            plan_pairs(domains, invalid, [dict(high[0], role="reader")])
        with self.assertRaises(ValueError):
            plan_pairs(domains, [dict(roles="reader")], high)
