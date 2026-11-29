---
name: jsbridge-test-report
description: Use when asked for JSBridge 测试报告、JS API 执行总报告、失败及待确认报告或复测汇总。把安卓、鸿蒙、iOS 的已有执行证据转为固定格式的离线 HTML。
---

# JSBridge 测试报告

1. 确认交付用例范围、用例版本、实跑平台、设备和证据来源。采用已确认的业务预期。需要判断但契约未定时标为待确认，契约已定但缺少观察时标为待取证。
2. 按[输入与判定规则](references/report-contract.md)把证据整理成 JSON。以完整用例执行为单位归并同次调用，按运行时间选最新记录。逐独立证据区分实际入参、页面回参、产物和接收端记录。根据预期与实测判定，即使页面返回失败，也要核对有无实收。需要沿用历史判定时，先核对同平台、预期和执行条件的可比性并写明依据。
3. 用 Python 3.10+ 调用 [生成与校验入口](scripts/report.py)，由[固定模板](assets/report.html)生成两份报告。

## Validation

```powershell
python -B <skill>/scripts/report.py <input.json> --output <review-directory>
python -B <skill>/scripts/report.py <input.json> --output <review-directory> --check
```

把每份 HTML 单独复制到空临时目录，禁用网络，确认列、统计、截图放大和折叠区可用。对照源证据抽查结论与最新运行，在最终交付中注明缺失证据、版本和复用历史结论的情况。

## Safety

生成分享件前审查正文、JSON 和实际截图，去除凭据、隐私、生产数据和原始媒体 Base64。敏感内容无法安全审查时，保留缺口说明并省略对应内容。只处理已有证据。执行、修改源记录或对外发送均需来自用户的相应授权。
