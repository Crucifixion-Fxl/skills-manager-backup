# Git submodule 级别计算器输入

只接受可信 reviewer 的独立固定取证；这是级别计算器，不是作者合规自证接口。
所有字段必填，不接受额外字段、豁免、政策覆盖或作者指定的审查时间。

```json
{
  "schema_version": 1,
  "root_project": "SYS/consumer",
  "root_head": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "change_kind": "code",
  "scan_complete": false,
  "limitations": ["Nested dependencies were not inspected"],
  "findings": [{
    "id": "sdk-submodule",
    "status": "confirmed",
    "mechanism": "gitlink",
    "active": true,
    "dependency_project": "unknown",
    "submodule_path": "vendor/sdk",
    "origin": "existing",
    "configuration": "Root tree retains submodule, independent of CI initialization",
    "gitlink_evidence": [{
      "path": "vendor/sdk",
      "mode": "160000",
      "object_sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
      "root_head": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }],
    "flow_evidence": [],
    "remediation": "Remove the submodule and consume immutable versioned artifacts"
  }]
}
```

- `change_kind`：code/documentation/unknown；`status`：confirmed/uncertain。
- `mechanism`：gitlink/runtime_submodule/not_submodule/unknown。gitlink 表示固定 head
  保留的 submodule 对象；其证据为 tree 元数据，不伪造文件行号。
- `active`：true/false/null。保留 gitlink 必须为 true，不能以默认未初始化标 false；
  runtime_submodule 可在固定事实证明路径不可达时为 false。
- `dependency_project`：可读仓库身份或 unknown。确认 root gitlink 不以成功展开外仓或
  确认 URL 为前提；未知外仓名字不改变已证明的 submodule 机制。
- `submodule_path`：相对 root 的路径；不能包含 `..`、绝对路径或 Windows 驱动器。
- `gitlink_evidence`：数组，每项恰有 path/mode/object_sha/root_head；path 必须等于
  submodule_path，mode 为字符串 `160000`，两个 SHA 为完整固定提交。
- `flow_evidence`：沿用跨仓源码计算器的 path/line/root_head/observation 字段。动态
  submodule 调用或已排除候选的 confirmed 结论必须有非空、绑定 head 的文件证据；
  reviewer 仍需按规则独立证明真实注册/获取及支持调用链，不能仅凭命令关键字填 confirmed。
- `origin`：new/modified/existing/unknown；configuration/remediation 为非空说明。

confirmed gitlink 必须有真实 gitlink 证据；有 gitlink 证据不能伪装成 not_submodule 或
inactive。uncertain、机制/活跃性未知使结果保持 incomplete，不进入红线。
`scan_complete=false` 必须解释 limitations；完整无候选允许 findings=[]。
纯文档已知存量只告警，适用性 unknown 不阻断且 incomplete；已确认代码红线不会因
其他范围未知而降级。没有消费类型豁免字段，头文件/制品/测试数据 submodule 均适用。
