"""Case-aware front end. Delegate existing commands to the selected complete suite."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def suite_root(explicit):
    paths = [explicit] if explicit else os.getenv("UI_TEST_SUITE", "").split(os.pathsep)
    roots = {Path(p).resolve() for p in paths if p}
    if len(roots)!=1:
        raise ValueError("Select exactly one complete UI-Test suite with --suite")
    root = roots.pop()
    launcher = root/"scripts/ui_test_suite.py"
    if (not launcher.is_file() or launcher.samefile(__file__)
            or not (root/"references/capabilities.json").is_file()):
        raise ValueError("Select a complete suite, not this adapter")
    return root


def legacy(root, *args):
    command = [sys.executable, "-B", "-X", "utf8", str(root/"scripts/ui_test_suite.py"),
               "--suite",str(root),*args]
    return subprocess.run(command,env=dict(os.environ,UI_TEST_SUITE=str(root)),check=False)


def case_command(name, req, folder, authoring):
    if name=="case-history":
        from ui_test_core.evidence_query import query_history
        return query_history(**req)
    if name=="case-index":
        from ui_test_core.evidence_query import index_stage
        return index_stage(**req)
    if name=="case-probe":
        from ui_test_core.p1_probe import collect_facts
        return collect_facts(req)
    if name=="case-verify":
        from ui_test_core.case_session import prepare_checks, run_observations
        if "prepare_step" in req:
            return prepare_checks(req["plan"], req["prepare_step"], req.get("values", {}))
        return run_observations(req["plan"],req["rows"],req.get("values"))
    from ui_test_core.case_intake import plan_cases
    resolver = None
    if authoring:
        scripts = Path(authoring).resolve(strict=True)/"scripts"
        if not (scripts/"single_case.py").is_file():
            raise ValueError("Missing paired authoring reader")
        sys.path.insert(0,str(scripts))
        from single_case import get_agent_case
        resolver = get_agent_case
    return plan_cases(folder/req["markdown"],folder/req["agent"],req,resolver=resolver)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite")
    parser.add_argument("--authoring")
    parser.add_argument("command")
    parser.add_argument("args", nargs=argparse.REMAINDER)
    options = parser.parse_args(argv)
    try:
        if options.command == "case-delivery":
            from ui_test_core.case_delivery import deliver
            if len(options.args) != 1:
                raise ValueError("Provide sealed observations")
            print(json.dumps(deliver(options.args[0])))
            return 0
        if options.command not in ("case-plan","case-history","case-index","case-verify","case-probe"):
            return legacy(suite_root(options.suite),options.command,*options.args).returncode
        if len(options.args)!=1:
            raise ValueError("Provide one request file")
        if options.command=="case-verify" and options.args==["-"]:
            result = case_command("case-verify", json.load(sys.stdin), Path.cwd(), None)
            print(json.dumps(result, ensure_ascii=True))
            return 0
        path = Path(options.args[0]).resolve(strict=True)
        request = json.loads(path.read_bytes())
        result = case_command(options.command,request,path.parent,options.authoring)
        if options.command=="case-plan" and (options.suite or os.getenv("UI_TEST_SUITE")):
            root = suite_root(options.suite)
            names = json.loads((root/"references/capabilities.json").read_bytes())["entries"]
            selected = result["strategy"]
            if selected not in {r["name"] for r in names}:
                raise ValueError("Missing executor in selected catalog")
            result = dict(plan=result, suite=str(root), executor=selected)
        print(json.dumps(result, ensure_ascii=True))
        if options.command=="case-plan" and result.get("plan",result)["gaps"]:
            return 2
        return 0
    except (ValueError, OSError, KeyError, TypeError, ImportError) as exc:
        parser.exit(2, str(exc)+"\n")


if __name__ == "__main__":
    sys.exit(main())
