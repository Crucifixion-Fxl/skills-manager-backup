# 圈人条件

将用户要求转换为 `validate_audience_query` 和 `create_audience_query` 接受的结构化 `criteria`。

1. 读取已认证 Project 的 `get_query_capabilities`，使用响应中的 `registry_version`、逻辑关系、字段、值类型和操作符。
2. 将每项条件映射到已公布的 `relation_id`、`field_id` 和操作符，使用契约支持的分组组合条件。
3. 验证完整条件。若某项要求不受支持，应说明缺少的语义路径，不得静默丢弃。
4. 使用 `name`、已验证的 `criteria` 和 `idempotency_key` 创建圈人计划。

根节点包含 `schema_version=audience-criteria-v1`、在线返回的 `registry_version` 和 `where` 表达式。
字段谓词包含 `kind=field`、`relation_id`、`field_id`、`operator`，以及需要时携带的对应类型值。
聚合谓词包含 `kind=aggregate`、在线边的 `edge_id`、该边公布的 `aggregate_id`、`operator`，
以及需要时的 `value` 或 `values`；可选 `where` 仅用于过滤该边子表的行。
先从同一已认证 Project 的在线边读取指标的 `function`、`field_id`、`value_type` 和 `operators`，
再构造请求；不自行拼接函数、物理列或表达式，不从示例臆造指标 ID。
关系存在性使用 `kind=relationship`、已公布的 `edge_id`、`quantifier=exists|not_exists` 和必填 `where`。
关系路径以同一 Project 当前能力中的逻辑 `edges` 为准：从 `audience_profile` 出发，
每层选择 `from_relation` 与当前关系一致的边，在该边 `to_relation` 的 `where` 中使用字段；
若在线继续公布了可到达的下一条边，可在此 `where` 内嵌套 `relationship`。
不能跳过中间关系、反转边、引用另一条路径的字段，或因元数据中有表而自行补边。
仅能力已公布且平台验证通过的路径可执行；缺少路径就说明不支持，不拼接 SQL 或物理表名。
聚合仍只能使用从 profile 出发的边；聚合的子表 `where` 只过滤该表字段，不能嵌套关系或聚合。
分组、边、null 和值的精确结构，以已安装原生操作的 schema 或完整仓库 clone 中的 Project OpenAPI 为准。

## 设备角色与包装条件

若在线能力公布了“用户 → 设备角色 → 设备包装”的逻辑路径，把角色条件和包装条件
放在同一条路径内：外层关系的 `where` 同时包含该设备的角色谓词与内层包装关系。
不能把“管理设备 A”和“设备 B 的包装符合”分成两个独立存在条件，再解释为同一台设备满足。
关系和字段 ID 必须读取在线能力；本示意不是固定白名单，也不证明某 Project 已开放这些能力。

管理员、被分享者或不限角色由用户目标决定，使用在线公布的角色字段，按已核实的取值语义填写；
不臆造 `admin` / `shared` 字面量或强制默认角色。
包装缺失或歧义不能推断为某个销售版本，硬件订阅款也不能用当前服务订阅状态替代。

“排除所有拥有指定角色及包装设备的用户”应对完整匹配路径使用最外层 `not_exists`，
其内部仍表示指定设备及包装匹配。只把内层包装改成 `not_exists` 表示“存在另一台不匹配设备”，
多设备用户可能仍有目标设备，不能用它替代排除整个人群。

支持的指标函数为 COUNT/SUM/MIN/MAX/AVG，但某项是否可执行仍由在线能力决定。
COUNT(*) 统计匹配行，COUNT(column) 只统计非空值，空集合都返回 0；
SUM/MIN/MAX/AVG 对空集合或全 NULL 返回 NULL，不自动转成 0。
“没有记录”和“记录中的值为空”不能混为一谈；仅使用指标公布的比较或 `is_null` 操作符。
聚合用于筛选 profile 成员，不会把聚合值作为成员明细输出。

[画像筛选](audience-profile-selection.md)解释业务含义；[Project 圈人查询](project-query.md)说明不支持路径的接入与执行流程。
[已审阅基线](project-query-whitelist.md)是带日期的参考，当前同一 Project 的能力才是权威依据。

用业务语言解释圈定人群，并展示聚合预览人数。Platform 提供范围约束并执行物理查询。
不要请求或构建 SQL、表名、tenant ID 或服务商请求载荷。
