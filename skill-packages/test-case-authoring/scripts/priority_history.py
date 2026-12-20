"""Query the actual module first and keep explicit P3 selections throughout P2 authoring."""


def query_priorities(candidates, request):
    selected = {case.get("id") or case["case_id"]: case for case in candidates
                if case.get("priority") in ("P2", "P3")}
    if not selected:
        return {}
    priorities = {identity: case["priority"] for identity, case in selected.items()}
    explicit = request.get("manual_start", {}).get("priorities")
    if ("P3" in priorities.values() or explicit is not None) and explicit != priorities:
        raise ValueError("Explicit P2/P3 selection must match requested case IDs and priorities")
    if explicit and not request["manual_start"].get("actual_reply", "").strip():
        raise ValueError("Explicit selection requires the original reply")
    sources = request.get("history_sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError("Provide module run directories for the P2/P3 history query")
    from evidence_intake import history_reader
    read = history_reader(sources, links=request.get("history_links", ()),
                          bindings=request.get("history_bindings", ()))
    return {identity: read(dict(module=case["module_path"][-1], case_id=identity, priority=case["priority"]))
            for identity, case in selected.items()}


def check_query_identity(batch):
    """Reject regrading or moving an authored case under a different module query."""
    records = batch.get("extension_entry", {}).get("history", batch.get("initial_history", {}))
    for case in batch["cases"]:
        record = records.get(case["id"])
        scope = dict(module=case["module_path"][-1], case_id=case["id"], priority=case["priority"])
        if record and record["requested_scope"] != scope:
            raise ValueError(f'{case["id"]}: requery for the new module or priority')
        if (not record and case["priority"] == "P3" and "extension_entry" in batch
                and case["id"] not in {item["id"] for item in batch["initial_copy_baseline"]["catalog_cases"]}):
            raise ValueError(f'{case["id"]}: P3 requires explicit priority selection and query')
