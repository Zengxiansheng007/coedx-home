"""Reconcile one already observed GitHub object into confirmed source indexes; never uses the network."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from tools.requirement_index import SOURCE_DIRS, _write, ident, load_index, require, save_index


@contextmanager
def _lock(path):
    # A stable OS advisory lock is released on process death. Keep its inode across users of the lock.
    key = hashlib.sha256(os.fsencode(os.path.normcase(str(path.resolve())))).hexdigest()
    lock = Path(tempfile.gettempdir()) / ("coedx-requirement-" + key + ".lock")
    with lock.open("a+b") as handle:
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def _binding(value):
    topic, version = ident(value["topic_id"]), ident(value["version"])
    repository, kind, number = value["repository"], value["kind"], value["number"]
    require(isinstance(repository, str) and re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repository)
            and repository.split("/")[1] not in {".", ".."}, "invalid GitHub repository")
    require(kind in {"issue", "pull"} and type(number) is int and number > 0, "invalid object identity")
    skills = value["skills"]
    require(isinstance(skills, dict) and skills and set(skills) <= SOURCE_DIRS.keys(), "invalid source skill scope")
    scope = {}
    for skill, clauses in skills.items():
        require(isinstance(clauses, list) and clauses and len(set(clauses)) == len(clauses), "invalid clause scope")
        scope[skill] = sorted(ident(c) for c in clauses)
    return dict(topic_id=topic, version=version, repository=repository.lower(), kind=kind, number=number, skills=scope)


def _object(binding, obj):
    repo, kind, number = (binding[key] for key in ("repository", "kind", "number"))
    part = "issues" if kind == "issue" else "pull"
    url = obj["url"]
    require(isinstance(url, str) and re.fullmatch(r"https://github\.com/(?i:" + re.escape(repo) + rf")/{part}/{number}", url)
            and type(obj["number"]) is int and obj["number"] == number, "GitHub response does not match identity")
    require(type(obj["id"]) is int and obj["id"] > 0, "missing GitHub database ID")
    title = obj["title"]
    require(isinstance(title, str) and title.strip() and not any(ord(c) < 32 or ord(c) == 127 for c in title),
            "invalid GitHub title")
    require(obj["state"] in ({"open", "closed"} if kind == "issue" else {"open", "closed", "merged", "draft"}),
            "invalid verified object state")
    return dict(service="github", repository=repo, kind=kind, number=number, id=obj["id"],
                url=url, title=title, state=obj["state"])


def reconcile(repo, journal, binding, observed=None, *, creation=False):
    """Journal before indexing. With no new observation this resumes only the known local receipt."""
    repo, journal = Path(repo).resolve(), Path(journal).absolute()
    require(journal == journal.resolve() and not journal.is_relative_to(repo), "private receipt outside checkout required")
    binding = _binding(binding)
    with _lock(journal):
        destination = hashlib.sha256(os.fsencode(os.path.normcase(str(repo)))).hexdigest()
        receipt = {"schema_version": 1, "source_checkout": destination, "binding": binding, "object": None,
                   "targets": dict.fromkeys(binding["skills"], "pending"), "status": "unverified"}
        if journal.exists():
            receipt = json.loads(journal.read_text(encoding="utf8"))
            require(receipt["schema_version"] == 1 and receipt["binding"] == binding
                    and receipt.get("source_checkout") == destination and set(receipt["targets"]) == set(binding["skills"]), "journal belongs to another handoff")
            if receipt["object"] is not None:
                _object(binding, receipt["object"])
        def persist():
            _write(journal, json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")

        if observed is not None:
            obj = _object(binding, observed)
            previous = receipt["object"]
            require(previous is None or previous["id"] == obj["id"], "verified object identity changed")
            # A duplicate creation delivery predates any later readback in this journal.
            if previous != obj and (previous is None or not creation):
                receipt.update(object=obj, targets=dict.fromkeys(binding["skills"], "pending"), status="pending")
        persist()
        if receipt["object"] is None:
            return receipt

        for skill, clauses in binding["skills"].items():
            if receipt["targets"][skill] == "indexed":
                continue
            try:
                with _lock(repo / SOURCE_DIRS[skill] / "references/requirements-index.json"):
                    index = load_index(repo, skill)
                    rows = [r for r in index["versions"] if
                            (r["topic_id"], r["version"]) == (binding["topic_id"], binding["version"])]
                    require(len(rows) == 1 and set(clauses) <= {c["id"] for c in rows[0]["clauses"]},
                            "confirmed applicable edition unavailable")
                    records = rows[0]["deliveries"]
                    obj = receipt["object"]
                    matches = [i for i, r in enumerate(records) if r["url"].lower() == obj["url"].lower()]
                    require(len(matches) <= 1, "duplicate historical object")
                    delivery = dict(obj, clauses=clauses)
                    if matches:
                        prior = records[matches[0]]
                        require(prior.get("id") == obj["id"], "source object ID mismatch")
                        records[matches[0]] = delivery
                    else:
                        records.append(delivery)
                    # Always finish both representations, even if JSON survived a prior failure.
                    save_index(repo, skill, index)
            except (OSError, ValueError, KeyError, TypeError):
                continue
            receipt["targets"][skill] = "indexed"
            persist()
        receipt["status"] = "complete" if set(receipt["targets"].values()) == {"indexed"} else "pending"
        persist()
        return receipt
