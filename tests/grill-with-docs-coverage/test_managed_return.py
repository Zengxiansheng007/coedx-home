"""Exercise delivery preparation through its CLI. All user responses here are synthetic."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "skill-extensions/grill-with-docs-coverage/managed_return.py"


class ManagedReturn(unittest.TestCase):
    def test_real_evidence_required_and_original_envelope_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            human, appendix, interview = [root / p for p in ("spec.md","checks.json","interview.md")]
            human.write_text('<a id="status" data-document-id="topic"></a>\n\n**v1 · 已确认**\n<a id="req"></a>\n<a id="ac"></a>\n', encoding="utf-8")
            interview.write_text("Synthetic interview: summary approved in turn 2 and document approved in turn 3.",encoding="utf-8")
            appendix.write_text(json.dumps({"format_version":"1.0","human_prd":{"document_id":"topic","content_version":"v1","path":"spec.md","status_ref":"spec.md#status","sha256":hashlib.sha256(human.read_bytes()).hexdigest()},"checks":[{"check_id":"C","requirement_refs":["spec.md#req"],"acceptance_refs":["spec.md#ac"],"inputs":["fixture"],"method":["check"],"capture":["result"]}]}),encoding="utf-8")
            event = dict(event_id="id",run_id="r",frame_id="f",input_version="p",skill_id="grill-with-docs",status="completed",return_to="develop-system",artifacts=list(map(str,[human,appendix,interview])),findings=[],blockers=[])
            statement = {key:event[key] for key in ("run_id","frame_id","input_version")}
            delivery = dict(confirmed=True,core_questions_resolved=True,helpers_resolved=True,version="v1",confirmation_reference="fixture turn 3: current v1",checklist=["reviewed final document and helper findings"],document=str(human))
            statement["grill_delivery"] = dict(delivery)
            def invoke():
                for name, contents in (("event",event),("statement",statement)):
                    (root/name).write_text(json.dumps(contents),encoding="utf-8")
                return subprocess.run([sys.executable,"-B",str(SCRIPT),"--event",str(root/"event"),"--declaration",str(root/"statement"),"--appendix",str(appendix),"--output",str(root/"out")],capture_output=True)
            del statement["grill_delivery"]
            self.assertNotEqual(invoke().returncode,0)
            self.assertFalse((root/"out").exists())
            for invalid in ({"helpers_resolved":False},{"confirmed":False},{"confirmation_reference":""},{"version":"v2"}):
                statement["grill_delivery"] = {**delivery,**invalid}
                self.assertNotEqual(invoke().returncode,0)
                self.assertFalse((root/"out").exists())
            statement["grill_delivery"]=delivery
            statement["frame_id"]="different"
            self.assertNotEqual(invoke().returncode,0)
            statement["frame_id"]="f"
            self.assertEqual(invoke().returncode,0)
            result=json.loads((root/"out").read_text(encoding="utf-8"))
            self.assertEqual(result.pop("grill_delivery")["confirmation_reference"],delivery["confirmation_reference"])
            self.assertEqual(result,event)
            self.assertNotEqual(invoke().returncode,0)
