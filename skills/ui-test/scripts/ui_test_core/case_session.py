"""Execution adapter for an approved case plan. Browser ownership stays in the suite."""
from copy import deepcopy
from .case_intake import fingerprint
from .result_checks import verify_step, sample
from .task_journal import TaskJournal


def _validate(plan):
    raw = {k:v for k,v in plan.items() if k!="plan_sha256"}
    if plan["gaps"] or plan["plan_sha256"] != fingerprint(raw):
        raise ValueError("Incomplete or altered plan")
    if [c["id"] for c in plan["cases"]] != plan["selection"]:
        raise ValueError("Unbound case order")


def _results(route, step, facts):
    checks=[dict({"target":step["target"], "wait":step["wait"]}, **c) for c in step["checks"]]
    if route=="explore-chrome":
        facts=[f if f.get("tab") and f["tab"]==f.get("initial_tab") and f.get("readback")=="independent"
               else dict(f,evidence=None) for f in facts]
    return verify_step(route, checks, facts)


def _bound(value, values, used=None):
    if isinstance(value, dict):
        return {key:_bound(v,values,used) for key,v in value.items()}
    if isinstance(value, list):
        return [_bound(v,values,used) for v in value]
    if isinstance(value,str) and value.startswith("$"):
        if value[1:] not in values:
            raise ValueError("Missing dynamic value: "+value)
        if used is not None:
            used[value[1:]] = values[value[1:]]
        return values[value[1:]]
    return value


def prepare_checks(plan, selection, values):
    """Resolve the selected step before dispatch. Keep only values used by its checks."""
    _validate(plan)
    case, = [c for c in plan["cases"] if c["id"] == selection["case_id"]]
    step, = [s for s in case["steps"] if s["id"] == selection["step_id"]]
    _bound(step, values)
    used = {}
    return dict(checks=_bound(step["checks"], values, used), values=used)


def run_observations(plan, rows, values=None):
    """Map the complete plan; a missing observation remains unexecuted."""
    _validate(plan)
    index = {(r["case_id"],r["step_id"]):r["facts"] for r in rows}
    if len(index)!=len(rows):
        raise ValueError("Ambiguous step observations")
    results=[]
    for c in plan["cases"]:
        for step in c["steps"]:
            key = (c["id"],step["id"])
            facts = index.pop(key,[])
            resolved = _bound(step, values or {}) if facts else step
            read = _results(plan["strategy"],resolved,facts)
            results.append(dict(read, case_id=key[0],step_id=key[1], version=plan["version"]))
    if index:
        raise ValueError("Step outside approved selection")
    return results


class Session:
    """Per-attempt state is volatile; side effects and returns survive restart."""
    def __init__(self, path, plan, grant, *, values=None):
        _validate(plan)
        if (any(grant.get(k)!=plan[k] for k in ("project","environment","strategy"))
                or grant.get("plan")!=plan["plan_sha256"] or not grant.get("approval_ref")
                or not set(grant["allowed"]) <= set(plan["actions"])):
            raise ValueError("Unbound execution grant")
        if plan["strategy"]=="explore" and not grant.get("model_scope"):
            raise ValueError("Model scope not established")
        self.values = deepcopy(values or {})
        self.steps = {(c["id"],s["id"]):_bound(s,self.values) for c in plan["cases"] for s in c["steps"]}
        self.roles = {c["id"]:c["role"] for c in plan["cases"]}
        self.route = plan["strategy"]
        self.checked = {}
        self.returns = {}
        # Changing executor needs a fresh grant, but never resets the business task.
        task_plan = fingerprint({k:v for k,v in plan.items() if k not in ("strategy","plan_sha256")})
        self.journal = TaskJournal(path,dict(grant,task_plan=task_plan,values_sha256=fingerprint(self.values)))

    def enter_call(self, case, step, stable_id=None):
        spec = self.steps[case,step]
        binding = spec["call"]
        if self.roles[case]!=self.journal.auth["role"] or "read" not in self.journal.auth["allowed"]:
            raise ValueError("Missing role or read permission")
        previous = [s for (cid,_),s in self.steps.items() if cid==case]
        before = previous[:previous.index(spec)]
        for s in before:
            if s.get("effect"):
                self.journal.require_verified(s["effect"])
        self.journal.call(binding,stable_id=stable_id)

    def return_call(self, case, step, rows):
        binding = self.steps[case,step]["call"]
        self.returns.pop(binding["caller"],None)
        key = (binding["case"],binding["return_check"][len(binding["case"])+1:])
        for (cid,_),s in self.steps.items():
            if cid==binding["case"] and s.get("effect"):
                self.journal.require_verified(s["effect"])
        verified = self.checked.get(key,{}).get("status")=="passed"
        row = self.journal.resume(binding["caller"],rows,binding["return_check"],verified)
        self.checked = {key:value for key,value in self.checked.items() if key[0]!=case}
        self.returns[binding["caller"]] = deepcopy(row)
        return row

    def check(self, case, step, facts):
        if self.roles[case] != self.journal.auth["role"] or "read" not in self.journal.auth["allowed"]:
            raise ValueError("Missing role or read permission")
        spec = self.steps[case,step]
        self.checked.pop((case,step),None)
        # Other sessions can hold the same call. Verify completion at read
        # time, so an observation cached before approval cannot be reused.
        for parent in self.steps.values():
            binding = parent.get("call")
            if not binding or binding["case"]!=case:
                continue
            returning = binding["return_check"]==case+"."+step
            if returning:
                self.returns.pop(binding["caller"],None)
                for (cid,_), prior in self.steps.items():
                    if cid==case and prior.get("effect"):
                        self.journal.require_verified(prior["effect"])
            if returning or any(c["expected"]==binding["object_ref"] for c in spec["checks"]):
                original = self.journal.require_call(binding)
                stable = original.get("stable_id")
                if stable is not None and (not facts or any(f.get("stable_id")!=stable for f in facts)):
                    raise ValueError("Missing or changed called object")
        result = _results(self.route,spec,facts)
        for row in self.returns.values():
            if row["resume"]==case+"."+step and row.get("stable_id") is not None:
                if not facts or any(f.get("stable_id")!=row["stable_id"] for f in facts):
                    raise ValueError("Missing or changed stable identity on return")
        self.checked[case,step] = deepcopy(result)
        return result

    def reserve(self, case, step, values):
        """Invoke just before the effect. Recheck preconditions after every restart."""
        spec = self.steps[case,step]
        if self.roles[case] != self.journal.auth["role"] or not spec.get("effect"):
            raise ValueError("Expected a permitted action for this role")
        if values!=self.values:
            raise ValueError("Attempt parameters changed")
        previous = []
        returned = None
        for (cid,sid),step_spec in self.steps.items():
            if cid==case and sid==step:
                break
            if cid==case and step_spec.get("effect"):
                previous.append(step_spec["effect"])
            if cid==case and step_spec.get("call"):
                returned=step_spec["call"]["caller"]
                if returned not in self.returns:
                    raise ValueError("Require fresh return: "+returned)
                resume = self.returns[returned]["resume"]
                if resume.startswith(case+".") and resume!=case+"."+step:
                    result = self.checked.get((case,resume[len(case)+1:]))
                    if not result or result["status"]!="passed":
                        raise ValueError("Recheck resume position: "+resume)
        for parent in self.steps.values():
            call = parent.get("call",{})
            if call.get("case")==case:
                self.journal.require_call(call)
                readings = list(self._object_readings(case,step))
                if not readings or self.checked.get((case,readings[-1]),{}).get("status")!="passed":
                    raise ValueError("Verify the called object before writing")
        for prior in spec.get("before",()):
            evidence = self.checked.get((case,prior))
            if not evidence or evidence["status"]!="passed":
                raise ValueError("Recheck "+prior)
            bound = self.steps[case,prior].get("bind")
            if bound and (bound not in values or not any(r.get("actual")==values[bound] for r in evidence["results"])):
                raise ValueError("Dynamic value differs at "+prior)
        reservation = self.journal.begin(spec["effect"],after=previous,returned=returned)
        # No evidence gathered before the operation proves its postconditions.
        self.checked.clear()
        self.returns.clear()
        return reservation

    def _object_readings(self,case,step):
        for (cid,key), spec in self.steps.items():
            if (cid,key)==(case,step):
                break
            if cid==case and any(c["expected"]==self.journal.auth["target"] for c in spec["checks"]):
                yield key


def replay_sample(items, selection, approval, reader):
    """The trusted caller resolves read permission and provides a read-only reader."""
    permitted = (approval and approval.get("mode")=="read" and approval.get("approval_ref")
                 and approval.get("selection")==selection and approval.get("snapshot")==fingerprint(items)
                 and approval.get("project") and approval.get("environment")
                 and approval.get("safe_start") is True and callable(reader))
    bounded = [dict(item,mode="blocked") if item["id"] in selection and
               (not permitted or item.get("business") not in ("通过","covered") or
                any(item.get(k,approval[k])!=approval[k] for k in ("project","environment")))
               else item for item in items]
    return sample(bounded,selection,reader)
