"""Recover a product publication after an interrupted multi-file replacement."""
import base64
import hashlib
import json
import os
import tempfile
from pathlib import Path

from point_module_links import checked
from review_bundle import AGENT, ORIGINAL_AGENT, PRODUCT_RECORDS, RESERVATION, fingerprint

JOURNAL = ".point-transaction.json"


def replace(path, contents):
    checked(path).parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def digest(content):
    return hashlib.sha256(content).hexdigest() if content is not None else None


def current(path):
    return checked(path).read_bytes() if path.exists() else None


class Publication:
    """Only constructed while both the product and bundle locks are held."""
    def __init__(self, location, bundle, module, version, scope_id):
        product = Path(location["product_dir"])
        points = Path(location["target"])
        self.journal = checked(product / JOURNAL)
        self.reservation = checked(bundle / RESERVATION)
        self.identity = [str(product), str(bundle), module, version, scope_id]
        self.targets = {
            "module": points.parent / "模块" / (module + ".md"), "points": points,
            "cases": product / "test-case" / "总功能测试用例.md",
            "ledger": product / ".point-publication.json", "target": Path(location["record"]),
            "snapshot": bundle / ORIGINAL_AGENT, "bindings": bundle / PRODUCT_RECORDS,
            "agent": bundle / AGENT,
        }

    def case_index(self, total):
        return self.targets["cases"].parent / ".case-map-index" / (digest(total) + ".json")

    def recover(self):
        owner = current(self.reservation)
        if owner is not None and json.loads(owner) != self.identity:
            raise ValueError("该双读者目录有未完成的发布，请先重试原发布命令")
        if self.journal.exists():
            document = json.loads(self.journal.read_bytes())
            batch = document["batch"]
            if document["hash"] != fingerprint(batch) or batch["identity"] != self.identity:
                raise ValueError("该产品有未完成的发布，请核实记录并重试原发布命令")
            rows = batch["files"]
            if not isinstance(rows, dict) or not rows:
                raise ValueError("未完成发布的文件清单无效")
            targets = dict(self.targets)
            if "case_index" in rows:
                targets["case_index"] = self.case_index(base64.b64decode(rows["cases"]["bytes"], validate=True))
            todo = []
            for key, row in rows.items():
                path = checked(targets[key])
                data = base64.b64decode(row["bytes"], validate=True)
                existing = digest(current(path))
                if digest(data) != row["after"] or existing not in (row["before"], row["after"]):
                    raise ValueError("中断发布后的文件已被另外修改，请核实：" + str(path))
                if existing != row["after"]:
                    todo.append((path, data))
            for path, data in todo:
                replace(path, data)
            self.journal.unlink()
        self.reservation.unlink(missing_ok=True)

    def commit(self, writes):
        keys = {path: key for key, path in self.targets.items()}
        total = self.targets["cases"]
        if total in writes:
            keys[self.case_index(writes[total])] = "case_index"
        files = {}
        for path, data in writes.items():
            before = current(checked(path))
            if before != data:
                files[keys[path]] = dict(before=digest(before), after=digest(data),
                                         bytes=base64.b64encode(data).decode("ascii"))
        if files:
            batch = dict(identity=self.identity, files=files)
            replace(self.reservation, json.dumps(self.identity).encode())
            replace(self.journal, json.dumps(dict(batch=batch, hash=fingerprint(batch))).encode())
            self.recover()
