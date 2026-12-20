import copy
import json
from pathlib import Path
import tempfile
import unittest

from draft_handoff import authorize
from p0_evidence import check_extension
from review_events import journal
from review_scope import partition, recheck
from test_extension import expansion


class DualReviewTests(unittest.TestCase):
    def test_confirm_does_not_grant_continue_and_a_prior_matching_grant_is_reused_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "qa.md").write_text("V1 A：确认并继续\n汇总准确", encoding="utf-8")
            scope = dict(task="T", version="V1", scope=["A"])
            summary = dict(scope, lines=[2,2], quote="汇总准确", actions=["confirm_scope"])
            grant = dict(scope, lines=[1,1], quote="V1 A：确认并继续", actions=["continue"])
            request = dict(scope, qa="qa.md", decisions=[summary, dict(grant,version="V0")])
            self.assertIn("等待",authorize(request,root))
            request["decisions"].append(grant)
            self.assertIn("派写一次",authorize(request,root))
            self.assertIn("恢复",authorize(request,root))
            self.assertEqual(len(list(root.glob("draft-*.json"))),1)

    def test_independent_partial_shared_precondition_and_whole_batch(self):
        items = [dict(id=k,requires=[],missing=[] if k in "ABC" else ["原图缺失"]) for k in "ABCDE"]
        self.assertEqual(partition(items)["ready"],list("ABC"))
        self.assertEqual(partition(items,together=True)["ready"],[])
        items[1]["requires"]=["D"]
        items[2]["requires"]=["B"]
        self.assertEqual(partition(items)["ready"],["A"])

    def test_reuse_requires_item_proof_and_preserves_historical_selection(self):
        row = dict(item="B",draft_locator="B/expected",reply_locator="R1",source="prd",locator="article",result="通过")
        i = dict(identity="B",hierarchy="p/b",business="q",source="s",norm="n",dependencies=[],
                 presentation="two spaces",version="v1",checks={"requirements":[row]})
        record = dict(version="v1",scope=["B"],files={"prd":{}, "reply":{}},axes={"requirements":{"task":"reviewer","reply":"reply","items":[row]}})
        before = {"A":dict(i,identity="A"),"B":i}
        now = {"B":dict(i,presentation="one space"),"C":dict(i,identity="C")}
        plan=recheck(before,now,record)
        self.assertEqual(plan["removed"],["A"])
        self.assertEqual(plan["items"]["B"]["requirements"]["action"],"沿用")
        self.assertEqual(plan["items"]["B"]["format"]["action"],"本轮实审")
        self.assertEqual(plan["items"]["C"]["requirements"]["action"],"本轮实审")
        for key in ("hierarchy","business","dependencies"):
            changed=dict(now,B=dict(i,**{key:"changed"}))
            self.assertEqual(recheck(before,changed,record)["items"]["B"]["requirements"]["action"],"本轮实审")
        record["axes"]["requirements"]["items"]=[]
        self.assertEqual(recheck(before,now,record)["items"]["B"]["requirements"]["action"],"本轮实审")

    def test_p1_needs_only_direct_evidence_and_exact_manual_start(self):
        full,baseline,reports,req,_=expansion()
        checks=baseline["cases"]["EDIT"]["required_checks"]
        mapping={"P1-A":{"module_path":full["cases"][0]["module_path"][:-1], "basis":"Q/A",
                         "uses":{"EDIT":{k:"P1 save observation" for k in checks}}}}
        req["p1_dependencies"]=mapping
        self.assertFalse(check_extension(full,baseline,reports[:1],req,mode="simulation")["can_extend"])
        req["manual_start"]["p1_dependencies"]=copy.deepcopy(mapping)
        result=check_extension(full,baseline,reports[:1],req,mode="simulation")
        self.assertTrue(result["can_extend"])
        self.assertEqual(result["cases"][0]["observations"],reports[0]["evidence"])
        self.assertIn("missing_direct_p0:P1-A:EDIT",check_extension(full,baseline,[],req,mode="simulation")["blockers"])
        req["manual_start"]["actual_reply"] = "启动 P2 扩写"
        self.assertFalse(check_extension(full,baseline,reports[:1],req,mode="simulation")["can_extend"])
        req["manual_start"]["actual_reply"] = "启动 P1 扩写"
        self.assertTrue(check_extension(full,baseline,reports[:1],req,mode="simulation")["can_extend"])
        req.pop("p1_dependencies")
        self.assertFalse(check_extension(full,baseline,reports[:1],req,mode="simulation")["can_extend"])

    def test_takeover_early_first_return_stopped_successor_and_late_notice(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"agent.json").write_text(json.dumps(dict(content_version="v1",case_ids=["A"])))
            base=dict(axis="format",version="v1",scope=["A"],basis="original message")
            def submit(id,kind,task,**fields):
                return journal(root,dict(base,id=id,kind=kind,task=task,**fields))["format"]
            self.assertEqual(journal(root)["requirements"]["status"],"未执行")
            submit("d1","dispatch","one")
            submit("d2","dispatch","two",replaces="one")
            self.assertEqual(submit("r1","reply","one",text="read A",result="通过")["status"],"未完成")
            self.assertEqual(submit("s2","stop","two")["status"],"未完成")
            submit("d3","dispatch","three",replaces="two")
            result=submit("r3","reply","three",text="image absent",result="依据不足")
            self.assertEqual(result["status"],"依据不足")
            self.assertEqual(result["supplements"][0]["task"],"one")
            submit("n","correction","three",finding="image",message="v1 A: missing source")
            with self.assertRaises(ValueError):
                submit("n2","correction","three",finding="image",message="repeat")
            with self.assertRaises(ValueError):
                journal(root,dict(base,id="wrong",version="v0",kind="stop",task="three"))
