"""Two separate material releases for the same independent reviewer."""
import hashlib
import json
from pathlib import Path


def _files(paths):
    if not paths:
        raise ValueError("No source bytes")
    return {str(Path(p).resolve()): hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}


def first_packet(version, steps, reviewer, execution_files):
    if (not version or not reviewer or not steps or
        any(not ids or len(set(ids)) != len(ids) for ids in steps.values())):
        raise ValueError("Require reviewer, actual selection and ordered steps")
    return dict(version=version, selection=list(steps), steps=steps,
                reviewer=reviewer, execution=_files(execution_files))


def _seal(record):
    data = json.dumps({k:record[k] for k in ("packet","findings","raw","sha256")},
                      sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    return hashlib.sha256(data).hexdigest()


def _check_reading(packet, findings, raw):
    expected = [(c,s) for c in packet["selection"] for s in packet["steps"][c]]
    if (not raw.strip() or [(r["case"],r["step"]) for r in findings]!=expected
        or any(r["status"] not in ("通过","需修改","依据不足","环境待核")
               or not r["reason"] or not r["location"] for r in findings)):
        raise ValueError("Missing step reading or evidence")
    if _files(packet["execution"]) != packet["execution"]:
        raise ValueError("Changed selection")


def save_reading(folder, packet, findings, raw):
    _check_reading(packet, findings, raw)
    record = dict(packet=packet, findings=findings, raw=raw.decode("utf8"),
                  sha256=hashlib.sha256(raw).hexdigest())
    record["seal"] = _seal(record)
    with (Path(folder)/"first-reading.json").open("x",encoding="utf8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    return record["seal"]


def _read(folder, packet, reviewer):
    path = Path(folder)/"first-reading.json"
    if not path.exists():
        raise ValueError("First reading not received")
    record = json.loads(path.read_bytes())
    _check_reading(packet, record["findings"], record["raw"].encode())
    if (record.get("seal") != _seal(record) or reviewer != packet["reviewer"] or packet != record["packet"]
            or hashlib.sha256(record["raw"].encode()).hexdigest()!=record["sha256"]
            or _files(packet["execution"])!=packet["execution"]):
        raise ValueError("Different reader, record or draft")
    return record


def second_packet(folder, packet, reviewer, business_files):
    record = _read(folder, packet, reviewer)
    return dict(first=packet, business=_files(business_files), first_seal=record["seal"], first_sha256=record["sha256"])


def finish_review(folder, second, verdicts):
    first = second["first"]
    record = _read(folder,first,first["reviewer"])
    if (second.get("first_seal")!=record["seal"]
            or second["first_sha256"]!=record["sha256"] or _files(second["business"])!=second["business"]
            or list(verdicts)!=first["selection"]):
        raise ValueError("Mixed coverage or changed source")
    result = {}
    for case, item in verdicts.items():
        if not item.get("reason") or not item.get("location") or item.get("business") not in ("通过","依据不足","需修改"):
            raise ValueError("Missing business verdict")
        rows = [r for r in record["findings"] if r["case"]==case]
        status = next(s for s in ("需修改","依据不足","环境待核","通过") if any(r["status"]==s for r in rows))
        result[case] = dict(item,execution=status, blocked=[r["step"] for r in rows if r["status"]!="通过"],
                            first_sha256=record["sha256"], first_seal=record["seal"], steps=rows)
    return result
