"""Isolated EX-01 cases. All data and permissions in these tests are synthetic."""
import json

import pytest

from scripts.ui_test_core.case_intake import bind_values, fingerprint, plan_cases


def controls(text):
    return dict(target="名称", wait="列表加载完成", stop="对象不唯一时停止",
                checks=[dict(id="name", expected=text, source="演练规则 1")])


def tca(tmp_path):
    md = tmp_path / "cases.md"
    md.write_text("""# 评审副本
- 版本：A
- 演练项目
  - 文件
    - P3 查看名称
      - 用例编号：C
      - 业务条件 / 角色：作者
      - 业务条件 / 初始状态：列表
      - 测试步骤
        - 步骤 1：选择文档
          - 参数/数据：名称：海风
          - 预期
            - 名称正确
            - 验证点：读取本行
        - 步骤 2：查看记录
          - 参数/数据
            - 无
          - 预期
            - 名称正确
            - 验证点：读取详情
""", encoding="utf8")
    row = dict(id="C", title="查看名称", priority="P3", module_path=["演练项目", "文件"],
               context=dict(role=[dict(text="作者")], initial_state=[dict(text="列表")]), steps=[
                   dict(id=step, operation=op, data_refs=data, expected=[dict(text="名称正确")],
                        verification=[dict(text=read)])
                   for step, op, data, read in (("A", "选择文档", ["name"], "读取本行"),
                                                ("B", "查看记录", [], "读取详情"))])
    candidate = dict(content_version="A", cases=[row])
    (tmp_path / "candidate.json").write_text(json.dumps(candidate), encoding="utf8")
    agent = tmp_path / "agent.json"
    agent.write_text(json.dumps(dict(format="tca.agent-review.v1", case_ids=["C"],
                                     cases={"C": dict(priority="P3", steps={"steps": ["A", "B"]}, data_refs=["name"])},
                                     content_version="A", candidate="candidate.json")), encoding="utf8")
    request = dict(selection=["C"], project="演练项目", module="文件", version="A",
                   environment="offline", actions=["read"],
                   steps={"C.A": controls("名称正确"), "C.B": controls("名称正确")})

    def read(path, version, cid):
        assert (path, version, cid) == (agent, "A", "C")
        return dict(content_version="A", case=row, data={"name": dict(id="name", object_ref="名称", value="海风")})

    return md, agent, request, read


@pytest.mark.parametrize("old,new", [
    ("名称正确", "名称未知"), ("读取本行", "读取详情"), ("选择文档", "不要选择文档"),
    ("名称：海风", "名称：北风"), ("P3 查看名称", "P2 查看名称"),
    ("版本：A", "版本：B\n- 前版 A"), ("角色：作者", "角色：读者")])
def test_tca_binds_human_claims_data_and_actions_to_their_actual_step(tmp_path, old, new):
    md, agent, request, reader = tca(tmp_path)
    valid = plan_cases(md, agent, request, resolver=reader)
    assert not valid["gaps"]
    md.write_text(md.read_text(encoding="utf8").replace(old, new, 1), encoding="utf8")
    assert plan_cases(md, agent, request, resolver=reader)["gaps"]
    assert valid["cases"][0]["data"]["name"]["value"] == "海风"
    assert valid["sources"]["candidate"] == fingerprint((tmp_path / "candidate.json").read_bytes())

def legacy(tmp_path):
    from test_execution_bridge import material
    return material(tmp_path)


@pytest.mark.parametrize("fault, affected", [
    ("changed_action", "NEW.01"), ("extra_step", "NEW"), ("changed_claim", "CHECK.01"),
    ("moved_call", "NEW.01"), ("role", "NEW.01"), ("other_scope", "NEW.01"),
    ("changed_resume", "NEW.01"), ("bad_selection", "selection"), ("empty_step", "CHECK.01"),
    ("switched_order", "selection"), ("bad_ref", "NEW.01"), ("wrong_ref", "NEW.01"),
    ("unlisted_ref", "NEW.01"), ("empty_check", "NEW.01"), ("typo", "NEW.99"),
])
def test_fail_closed_for_mixed_or_missing_material(tmp_path, fault, affected):
    md, agent, request = legacy(tmp_path)
    source = md.read_text(encoding="utf8")
    info = request["steps"]["NEW.01"]
    if fault == "changed_action":
        md.write_text(source.replace("01 提交资料", "01 提交资料并自动通过"), encoding="utf8")
    if fault == "extra_step":
        md.write_text(source.replace("  - 01 提交资料", "  - 00 新增动作\n  - 01 提交资料"), encoding="utf8")
    if fault == "changed_claim":
        request["steps"]["CHECK.01"]["checks"][0]["expected"] = "标题相反"
    if fault == "empty_step":
        request["steps"]["CHECK.01"] = {}
    if fault == "moved_call":
        info["call"]["caller"] = "CHECK.01"
    if fault == "role":
        info["call"]["role"] = "未经选择的角色"
    if fault == "other_scope":
        info["call"]["selection"] = ["NEW"]
    if fault == "changed_resume":
        info["call"]["resume"] = "CHECK.01"
    if fault == "bad_selection":
        request["selection"] = ["CHECK", "CHECK"]
    if fault == "switched_order":
        body = json.loads(agent.read_bytes())
        body["cases"].reverse()
        agent.write_text(json.dumps(body), encoding="utf8")
    if fault in {"bad_ref", "wrong_ref", "unlisted_ref"}:
        original = tmp_path / "extra.json"
        original.write_text(json.dumps({"audience": "review" if fault == "bad_ref" else "execution",
                                        "version": "v1", "steps": {"CHECK.01": info}}), encoding="utf8")
        info["ref"] = "r1"
        if fault != "unlisted_ref":
            request["references"] = [dict(id="r1", audience="execution", path=original.name,
                                          sha256=fingerprint(original.read_bytes()))]
    if fault == "empty_check":
        info["checks"] = [dict(id="X", expected=None, source="PRD")]
    if fault == "typo":
        request["steps"]["NEW.99"] = controls("忽略")
    plan = plan_cases(md, agent, request)
    assert affected in str(plan["gaps"])


def test_explicit_executor_reference_opens_only_the_bound_step(tmp_path):
    md, agent, req = legacy(tmp_path)
    path = tmp_path / "ref.json"
    key = "CHECK.01"
    path.write_text(json.dumps(dict(audience="execution", version="v1",
                                    steps={key: req["steps"][key]})), encoding="utf8")
    req["references"] = [dict(audience="execution", id="rule", path=path.name,
                              sha256=fingerprint(path.read_bytes()))]
    req["steps"][key] = {"ref": "rule"}
    result = plan_cases(md, agent, req)
    assert not result["gaps"]
    assert result["cases"][1]["steps"][0]["target"] == "资料名"
    path.write_text("{}", encoding="utf8")
    assert key in str(plan_cases(md, agent, req)["gaps"])

def test_binding_receipt_is_checked_when_reopened(tmp_path):
    receipt = tmp_path / "bound.json"
    templates = {"name": "{mmdd}资料{suffix}", "title": "{mmdd}资料"}
    first = bind_values(receipt, "T", templates, 1729987200003)
    assert first == bind_values(receipt, "T", templates, 1739987200044)
    edited = json.loads(receipt.read_bytes())
    edited["values"]["name"] = "replaced"
    receipt.write_text(json.dumps(edited), encoding="utf8")
    with pytest.raises(ValueError):
        bind_values(receipt, "T", templates, 1739987200044)


def test_bind_once_check_before_effect_and_carry_return_binding(tmp_path):
    md, agent, req = legacy(tmp_path)
    req["templates"] = {"name": "{mmdd}资料{suffix}"}
    req["steps"]["NEW.01"]["bind"] = "name"
    req["steps"]["CHECK.01"].update(effect="approve", reentry="先确认尚未审批")
    plan = plan_cases(md, agent, req)
    assert plan["gaps"] == []
    assert plan["templates"] == req["templates"]
    assert plan["cases"][0]["steps"][0]["call"]["caller"] == "NEW.01"
    assert plan["cases"][1]["steps"][0]["reentry"] == "先确认尚未审批"
    for field, value in [("bind", "name"), ("before", ["99"]), ("reentry", "")]:
        req["steps"]["CHECK.01"][field] = value
        assert "CHECK.01" in str(plan_cases(md, agent, req)["gaps"])
        del req["steps"]["CHECK.01"][field]
    req["steps"]["CHECK.01"]["reentry"] = "先确认尚未审批"
    req["steps"]["NEW.01"]["call"]["params"]["name"] = "$typo"
    assert "NEW.01" in str(plan_cases(md, agent, req)["gaps"])


def test_missing_or_duplicate_arguments_stop_without_throwing(tmp_path):
    md, agent, req = legacy(tmp_path)
    original = agent.read_bytes()
    for value in (b"", b"{}", b"[]", b'{"version":"v2", "version":"v1", "cases":null}'):
        agent.write_bytes(value)
        result = plan_cases(md, agent, req)
        assert result["gaps"] and result["plan_sha256"]
    agent.write_bytes(original)
    req["steps"]["NEW.01"]["checks"] = [None]
    assert "NEW.01" in str(plan_cases(md, agent, req)["gaps"])


def test_module_path_numbering_and_review_only_original_are_not_interchangeable(tmp_path):
    md, agent, req, reader = tca(tmp_path)
    human = md.read_text("utf8")
    for original, altered in (("演练项目", "另一项目"), ("- 文件", "- 账户"),
                              ("步骤 1", "步骤 2"), ("测试步骤", "特殊前置操作")):
        md.write_text(human.replace(original, altered, 1), encoding="utf8")
        assert plan_cases(md, agent, req, resolver=reader)["gaps"]
    md.write_text(human, encoding="utf8")
    body = json.loads(agent.read_bytes())
    agent.write_text(json.dumps(dict(body, audience="review")), encoding="utf8")
    assert plan_cases(md, agent, req, resolver=reader)["gaps"]


def test_invalid_value_request_never_creates_a_receipt(tmp_path):
    path = tmp_path / "binding.json"
    with pytest.raises(ValueError):
        bind_values(path, "T", {"name": "invalid {unknown}"}, 1729987200003)
    assert not path.exists()


def write_catalog(agent, human, entries):
    body = dict(kind="case", object="演练", format="reviewed-authoring.v1", entries=entries)
    agent.write_bytes(json.dumps(body, ensure_ascii=False, indent=2).encode())
    out = ["# 总功能测试用例", "", "<!-- agent.json " + fingerprint(agent.read_bytes()) + " -->"]
    for cid, item in entries.items():
        out.append(f"- {cid} · {item['version']}")
        out.extend("  " + line for line in item["business"].splitlines())
    human.write_bytes(("\n".join(out) + "\n").encode())


def catalog(tmp_path):
    """Isolated companion using the reviewed-authoring.v1 wire format."""
    trace = tmp_path / "trace.json"
    draft = tmp_path / "draft.md"
    rows = []
    lines = ["# 演练", "- 版本：7", "- 文件", "  - 共用 进入目录", "    - 参数/数据：根", "    - 预期结果：已进入"]
    shared = [dict(id="共用", action="进入目录", data="根", expected="已进入")]
    entries, controls_by_step = {}, {}
    scope = ["A", "B"]
    for cid in scope:
        step = dict(id="01", action="读文件" + cid, data=cid, expected=cid + "可读")
        rows.append(dict(id=cid, title="P0-阅读" + cid, steps=[step]))
        start = len(lines) + 1
        business = [f"- P0-阅读{cid}", f"  - 用例编号：{cid}", f"  - 01 读文件{cid}",
                    f"    - 参数/数据：{cid}", f"    - 预期结果：{cid}可读"]
        lines.extend("  " + line for line in business)
        entries[cid] = dict(module="文件", version="7", selection=scope, business="\n".join(business),
                            lines=[start, len(lines)], entry=rows[-1], shared=shared, files={},
                            approvals=[dict(task="演练", version="7", scope=scope, receipt="a"*64,
                                            actions=["approve_review", "write_back"], approved=scope)],
                            results=[dict(id=cid, item=cid, category="独立结果", locator=cid+".01",
                                          quote=step["expected"])])
        controls_by_step[cid + ".共用"] = controls("已进入")
        controls_by_step[cid + ".01"] = controls(step["expected"])
    draft.write_text("\n".join(lines), encoding="utf8")
    trace.write_text(json.dumps(dict(version="7", cases=rows, shared=shared)), encoding="utf8")
    for item in entries.values():
        item["draft"] = dict(path=str(draft), sha256=fingerprint(draft.read_bytes()))
        item["trace"] = dict(path=str(trace), sha256=fingerprint(trace.read_bytes()))
    agent = tmp_path / "agent.json"
    human = tmp_path / "总功能测试用例.md"
    request = dict(selection=scope.copy(), project="演练项目", module="文件", version="7",
                   environment="offline", actions=["read"], role="作者", start="起点", steps=controls_by_step)

    def write_pair():
        write_catalog(agent, human, entries)

    write_pair()
    return human, agent, request, entries, write_pair


def test_reviewed_catalog_reads_matching_published_selection_and_shared_steps(tmp_path):
    md, agent, req, entries, _ = catalog(tmp_path)
    req.update(selection=["B"], steps={k: v for k, v in req["steps"].items() if k.startswith("B.")})
    plan = plan_cases(md, agent, req)
    assert plan["gaps"] == []
    assert [row["id"] for row in plan["cases"]] == ["B"]
    assert [step["id"] for step in plan["cases"][0]["steps"]] == ["共用", "01"]
    assert plan["sources"]["agent"] == fingerprint(agent.read_bytes())
    assert plan["sources"]["trace"] == entries["B"]["trace"]["sha256"]
    assert plan["originals"]["draft"] == entries["B"]["draft"]["path"]
    assert plan["cases"][0]["steps"][1]["line"] == entries["B"]["lines"][0] + 2


@pytest.mark.parametrize("fault,affected", [
    ("wrong_version", "B"), ("different_scope", "B"), ("reversed", "selection"), ("unapproved", "B"),
    ("no_entry", "B"), ("removed_step", "B.01"), ("other_action", "B.01"), ("changed_common", "B.共用"),
    ("changed_business", "B"), ("missing_original", "trace"), ("different_draft", "draft"),
    ("human", "catalog"), ("agent", "catalog"), ("unknown", "X"), ("answer_only", "B.01"),
])
def test_reviewed_catalog_rejects_mixed_scope_missing_steps_and_tampering(tmp_path, fault, affected):
    md, agent, req, entries, write_pair = catalog(tmp_path)
    row = entries["B"]
    if fault == "wrong_version":
        row["version"] = "8"
    if fault == "different_scope":
        row["selection"] = ["B"]
    if fault == "reversed":
        req["selection"].reverse()
    if fault == "unapproved":
        row["approvals"] = []
    if fault == "no_entry":
        row["entry"] = None
    if fault == "removed_step":
        row["entry"]["steps"] = []
        req["templates"] = {"dynamic": "{mmdd}"}
    if fault == "other_action":
        row["entry"]["steps"][0]["action"] = "写文件B"
    if fault == "changed_common":
        row["shared"] = []
    if fault == "changed_business":
        row["business"] = row["business"].replace("读文件B", "写文件B")
    if fault == "missing_original":
        (tmp_path / "trace.json").unlink()
    if fault == "different_draft":
        (tmp_path / "draft.md").write_bytes(b"changed")
    if fault == "unknown":
        req["selection"] = ["X"]
    if fault == "answer_only":
        req["steps"].pop("B.01")
        row["results"][0]["execution"] = controls("B可读")
    write_pair()
    if fault == "human":
        md.write_bytes(md.read_bytes() + b"x")
    if fault == "agent":
        agent.write_bytes(agent.read_bytes().replace(b'"version": "7"', b'"version": "9"'))
    gaps = plan_cases(md, agent, req)["gaps"]
    assert any(affected in gap for gap in gaps), gaps
    assert not any("missing binding step" in gap for gap in gaps)


def test_reviewed_native_candidate_rechecks_steps_and_originals_through_its_reader(tmp_path):
    draft, index, request, reader = tca(tmp_path)
    native = reader(index, "A", "C")
    md, agent = tmp_path / "reviewed.md", tmp_path / "reviewed.json"

    def ref(path):
        return dict(path=str(path), sha256=fingerprint(path.read_bytes()))

    lines = draft.read_text(encoding="utf8").splitlines()
    files = {"xmind.md": ref(draft), "agent.json": ref(index), "candidate.json": ref(tmp_path / "candidate.json")}
    item = dict(module="文件", version="A", selection=["C"], business="\n".join(lines[2:]),
                lines=[3, len(lines)], entry=native, draft=ref(draft), files=files, shared=[],
                approvals=[dict(task="演练", version="A", scope=["C"], receipt="a"*64,
                                actions=["approve_review", "write_back"], approved=["O"])],
                results=[dict(id="O", item="C", category="独立结果", quote="名称正确")])
    entries = {"C": item}
    write_catalog(agent, md, entries)
    valid = plan_cases(md, agent, request, resolver=reader)
    assert not valid["gaps"]
    assert valid["cases"][0]["level"] == "P3"
    assert "reader" in str(plan_cases(md, agent, request)["gaps"])
    item["entry"] = json.loads(json.dumps(native))
    item["entry"]["case"]["steps"].pop(0)
    write_catalog(agent, md, entries)
    missing = plan_cases(md, agent, request, resolver=reader)
    assert "C.A" in str(missing["gaps"]) and "C.B" not in str(missing["gaps"])
    assert not missing["cases"]
    item["entry"] = native
    write_catalog(agent, md, entries)
    (tmp_path / "candidate.json").write_bytes(b"{}")
    assert "candidate.json" in str(plan_cases(md, agent, request, resolver=reader)["gaps"])
