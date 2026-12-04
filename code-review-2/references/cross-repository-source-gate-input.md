# 跨仓源码依赖级别计算器输入

只接受可信 reviewer 独立取证后的事实。输入不能证明自身可信，不是供作者提交的合规声明。
所有 evidence 路径都相对固定 root，`root_head` 必须与顶层相同；若事实来自子仓/包体，
先由 reviewer 在对应能力内核验，并将 root 绑定的获取/消费事实写入 observation。
所有字段必填；不接受额外字段，包括 policy/豁免覆盖。

```json
{
  "schema_version": 1,
  "root_project": "SYS/launch_monitor",
  "root_head": "b27aa781c3858835b067c02cb6012b3f249b0df4",
  "change_kind": "code",
  "scan_complete": false,
  "limitations": ["Nested SDK dependencies were not inspected"],
  "findings": [
    {
      "id": "algorithm-source",
      "status": "confirmed",
      "dependency_project": "ALGO/hcwm/devicealgokit",
      "active": true,
      "consumption": "implementation_source",
      "origin": "existing",
      "configuration": "GS001, host tests",
      "acquisition_evidence": [
        {
          "path": ".gitmodules",
          "line": 4,
          "root_head": "b27aa781c3858835b067c02cb6012b3f249b0df4",
          "observation": "Declares external algorithm source at apps/soc/algo/vendor/algokit"
        }
      ],
      "consumption_evidence": [
        {
          "path": "apps/soc/CMakeLists.txt",
          "line": 2832,
          "root_head": "b27aa781c3858835b067c02cb6012b3f249b0df4",
          "observation": "Compiles algokit/src/runtime/trigger_grid_associator.cpp into host tests"
        }
      ],
      "remediation": "Consume versioned host/target libraries and public interfaces"
    }
  ]
}
```

`change_kind` 为 code/documentation/unknown；`status` 为 confirmed/uncertain；`active`
为 true/false/null；`origin` 为 new/modified/existing/unknown（仅供归因，不豁免存量）。
`consumption` 为 implementation_source/prebuilt/public_interface/ci_template/same_repository/unknown。
包身份用可追溯的 `namespace/name`；未知写 unknown，confirmed 项不能使用未知身份。
confirmed 项必须有非空获取和消费证据；uncertain 项可为空，不能用于伪造 confirmed。
`scan_complete=false` 必须解释 limitations；任何 uncertain、未知活跃性/消费方式或适用性都会
使输出保持 incomplete，即使输入误填 true。没有候选的完整扫描允许 findings=[]。

结果为 level/每项 level、blocking、scan_complete、limitations、phase、review_at 与 blocking_from。
level=none 只表示该项不构成本专项问题，不是整个 MR 通过。active=false 的已证实死路径不阻断。
不存在以作者 JSON 传入豁免、关闭规则或修改时间的接口。
