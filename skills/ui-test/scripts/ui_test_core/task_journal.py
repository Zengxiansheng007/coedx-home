"""Durable operation identity above per-attempt runner budgets.

The caller owns authorization, browser operations and observations. A process dying
after begin leaves an unresolved action. A new executor cannot reset that action.
"""
from contextlib import contextmanager
import json
import sqlite3
import uuid


def packed(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False)


class TaskJournal:
    def __init__(self, path, grant):
        self.path = path
        self.auth = json.loads(packed(grant))
        required = ("task","project","environment","plan","target","policy","role","run","attempt","strategy")
        if not all(grant.get(k) for k in required) or not isinstance(grant.get("allowed"), list):
            raise ValueError("Missing task or permission scope")
        if grant["strategy"] not in ("explore","explore-chrome"):
            raise ValueError("Unknown execution strategy")
        self.task = grant["task"]
        self.attempt = {k: grant[k] for k in ("run","attempt","strategy","role")}
        identity = {k:grant[k] for k in ("project","environment","target","policy","plan")}
        identity["plan"] = grant.get("task_plan",grant["plan"])
        self.attempt["plan"] = grant["plan"]
        identity["values_sha256"] = grant.get("values_sha256")
        with self._transaction() as db:
            db.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, task TEXT, "
                       "kind TEXT, name TEXT, attempt TEXT, payload TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP)")
            previous = self._last(db,"task",self.task)
            if previous is None:
                self._append(db,"task",self.task,identity)
            elif previous != identity:
                raise ValueError("Task scope changed")

    @contextmanager
    def _transaction(self):
        db = sqlite3.connect(self.path, timeout=15)
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def _append(self, db, kind, name, payload):
        db.execute("INSERT INTO events(task,kind,name,attempt,payload) VALUES(?,?,?,?,?)",
                   (self.task,kind,name,packed(self.attempt),packed(payload)))

    def _last(self, db, kind, name):
        row = db.execute("SELECT payload FROM events WHERE task=? AND kind=? AND name=? "
                         "ORDER BY seq DESC LIMIT 1",(self.task,kind,name)).fetchone()
        return json.loads(row[0]) if row else None

    def events(self):
        with self._transaction() as db:
            return [dict(seq=seq,kind=k,name=n,attempt=json.loads(a),payload=json.loads(p),at=t)
                    for seq,k,n,a,p,t in db.execute("SELECT seq,kind,name,attempt,payload,at "
                                                    "FROM events WHERE task=? ORDER BY seq",(self.task,))]

    def _check(self, op):
        if op not in self.auth["allowed"]:
            raise ValueError("Operation outside current permission")
        if self.auth["strategy"] == "explore" and not self.auth.get("model_scope"):
            raise ValueError("Missing current model scope")

    def begin(self, op, *, after=(), returned=None):
        self._check(op)
        with self._transaction() as db:
            current = self._last(db,"operation",op)
            if current and current["state"] != "not-triggered":
                raise ValueError("Already attempted or unknown: " + op)
            for dep in set(after) | set(self.auth.get("dependencies",{}).get(op,())):
                if (self._last(db,"operation",dep) or {}).get("state") != "verified":
                    raise ValueError("Unconfirmed dependency: " + dep)
            for caller in (returned,self.auth.get("requires_return",{}).get(op)):
                if caller and not self._last(db,"return",caller):
                    raise ValueError("Missing verified return")
            reservation = dict(op=op, nonce=uuid.uuid4().hex, owner=self.attempt)
            self._append(db,"operation",op,dict(reservation=reservation,state="reserved"))
            return reservation

    def _current(self, db, reservation):
        op = reservation["op"]
        self._check(op)
        event = self._last(db,"operation",op)
        if not event or event["reservation"] != reservation or reservation["owner"] != self.attempt:
            raise ValueError("Stale operation reservation")
        return event

    def dispatch(self, reservation):
        """Claim the current reservation immediately before invoking the browser."""
        with self._transaction() as db:
            old = self._current(db,reservation)
            if old["state"] != "reserved":
                raise ValueError("Operation no longer available")
            self._append(db,"operation",reservation["op"],dict(old,state="dispatching"))

    def record(self, reservation, state, evidence):
        transitions = {"reserved":{"unknown"}, "dispatching":{"triggered","unknown"}, "triggered":{"feedback","verified","unknown","failed"},
                       "confirming":{"confirmed","unknown"}, "confirmed":{"feedback","verified","unknown","failed"},
                       "feedback":{"verified","failed","unknown"}}
        with self._transaction() as db:
            event = self._current(db,reservation)
            if state not in transitions.get(event["state"],()) or not evidence:
                raise ValueError("Invalid transition or evidence")
            self._append(db,"operation",reservation["op"],dict(event,state=state,evidence=evidence,
                         triggered=event.get("triggered",False) or state=="triggered"))

    def confirm(self, reservation, target, policy):
        """Only for an actual confirmation dialog. Reserve before pressing OK."""
        with self._transaction() as db:
            current = self._current(db,reservation)
            if (current["state"] != "triggered" or target != self.auth["target"]
                    or policy != self.auth["policy"]):
                raise ValueError("Unverified or repeated confirmation")
            self._append(db,"operation",reservation["op"],dict(current,state="confirming",target=target,policy=policy))

    def resolve(self, op, state, evidence):
        """Use the host's read-only reconciliation evidence, never a timeout alone."""
        with self._transaction() as db:
            old = self._last(db,"operation",op)
            if (not old or not isinstance(evidence,dict)
                    or evidence.get("read_only") is not True or not evidence.get("receipt")
                    or evidence.get("reservation") != old["reservation"]
                    or evidence.get("target") != self.auth["target"]
                    or evidence.get("outcome") != state
                    or evidence.get("owner_stopped") is not True
                    or old["state"] in ("verified","failed","not-triggered")
                    or state not in ("verified","not-triggered","failed")
                    or (state=="not-triggered" and old.get("triggered"))):
                raise ValueError("Cannot reopen operation")
            self._append(db,"operation",op,dict(old,state=state,reconciliation=evidence))

    def require_verified(self, op):
        with self._transaction() as db:
            if (self._last(db,"operation",op) or {}).get("state")!="verified":
                raise ValueError("Unconfirmed dependency: " + op)

    def require_call(self, binding):
        with self._transaction() as db:
            actual = self._last(db,"call",binding["caller"])
            if not actual or any(actual.get(k)!=v for k,v in binding.items()):
                raise ValueError("Missing or mismatched call")
            return actual

    def call(self, binding, *, stable_id=None):
        required = ("caller","case","version","selection","params","role","object_ref","return_check","resume")
        if (not all(binding.get(k) for k in required) or binding["role"] != self.auth["role"]
                or binding["case"] not in binding["selection"] or binding["object_ref"] != self.auth["target"]):
            raise ValueError("Incomplete or mismatched call")
        with self._transaction() as db:
            previous = self._last(db,"call",binding["caller"])
            if previous:
                raise ValueError("Recover original call")
            self._append(db,"call",binding["caller"],dict(binding,stable_id=stable_id))

    def resume(self, caller, rows, check, approved):
        with self._transaction() as db:
            call = self._last(db,"call",caller)
            if (not call or approved is not True or call["return_check"] != check
                    or self.auth["role"] != call["role"] or not self.auth["allowed"]):
                raise ValueError("Return or remaining permission unconfirmed")
            matches = [r for r in rows if r["name"] == call["object_ref"]]
            if len(matches) != 1 or (call["stable_id"] is not None and matches[0].get("id") != call["stable_id"]):
                raise ValueError("Object ambiguous or changed")
            result = dict(call, stable_id=matches[0].get("id", call["stable_id"]), row=matches[0])
            old = self._last(db,"return",caller)
            if old and old.get("stable_id") is not None and result["stable_id"] != old["stable_id"]:
                raise ValueError("Returned identity changed")
            self._append(db,"return",caller,result)
            return result

    def seal(self, stage, receipt):
        with self._transaction() as db:
            old = self._last(db,"sealed",stage)
            if not receipt or (old and packed(old) != packed(receipt)):
                raise ValueError("Receipt missing or changed")
            if not old:
                self._append(db,"sealed",stage,receipt)

    def publish(self, stage, publisher):
        with self._transaction() as db:
            receipt = self._last(db,"sealed",stage)
            if not receipt:
                raise ValueError("Stage not sealed")
        # The publisher receives no operation callback and only the frozen receipt.
        result = publisher(receipt)
        with self._transaction() as db:
            self._append(db,"published",stage,dict(stage=stage))
        return result
