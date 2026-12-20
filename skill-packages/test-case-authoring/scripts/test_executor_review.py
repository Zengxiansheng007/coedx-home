import tempfile
from pathlib import Path
import unittest
from executor_review import first_packet, save_reading, second_packet, finish_review


class Reading(unittest.TestCase):
    def test_material_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            case = root / "case.md"
            case.write_text("操作1 检查正常", encoding="utf8")
            spec = root / "source.md"
            spec.write_text("检查新记录", encoding="utf8")
            packet = first_packet("v1", {"case":["1"]}, "R", [case])
            self.assertNotIn(str(spec.resolve()),packet["execution"])
            with self.assertRaises(ValueError):
                second_packet(root,packet,"R",[spec])
            with self.assertRaises(ValueError):
                save_reading(root,packet,[],b"none")
            reply = [dict(case="case", step="1", status="需修改", reason="结果不清", location="case.md#1")]
            save_reading(root,packet,reply,"缺读值判据".encode())
            with self.assertRaises(ValueError):
                second_packet(root,packet,"B",[spec])
            second = second_packet(root,packet,"R",[spec])
            self.assertIn(str(spec.resolve()),second["business"])
            verdict = finish_review(root,second,{"case":{"business":"通过","reason":"写清要求","location":"source.md#1"}})
            self.assertEqual(verdict["case"]["execution"],"需修改")
            self.assertEqual(verdict["case"]["blocked"],["1"])
            case.write_text("changed")
            with self.assertRaises(ValueError):
                second_packet(root,packet,"R",[spec])


    def test_findings_seal(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            f = folder/"input.md"
            f.write_text("a")
            packet = first_packet("v",{"A":["1","2"]},"R",[f])
            raw = [dict(case="A",step=n,status=s,reason="x",location="ref")
                   for n,s in [("1","通过"),("2","需修改")]]
            save_reading(folder,packet,raw,b"original")
            second = second_packet(folder,packet,"R",[f])
            path = folder/"first-reading.json"
            original = json.loads(path.read_bytes())
            for mutation in [raw[:1],[raw[0],dict(raw[1],status="通过")]]:
                path.write_text(json.dumps(dict(original,findings=mutation)))
                with self.assertRaises(ValueError):
                    finish_review(folder,second,{"A":dict(business="通过",reason="x",location="ref")})
