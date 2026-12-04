# Buzz Agent 的公司 SaaS 身份接入

## 必做流程与职责

每个新建 Buzz Agent 都必须自动创建平台账号及其 Authentik Service Account，或按用户明确选择关联已有平台账号，再领取凭据、登记运行端 profile 和保存绑定。不能等用户提醒，也不以暂时不用 SaaS 为理由跳过。默认 create；link 必须指定既有 agent_id，失败不改成 create。同一个 Buzz Agent 加入多个 Channel 沿用原绑定；旧 Agent 不因 Skill 更新被自动迁移。

`saas_setup.py` 是本 Skill 的一次性配置入口；平台业务接口、员工认证与领取规则由 [agent-identity](../../../security/agent-identity/SKILL.md) 维护。通用 [authentik-saas-cli](../../../security/authentik-saas-cli/SKILL.md) 负责安装、profile、认证和 SSO，不增加平台专用命令。运行任务按目标 SaaS 的 owner Skill 消费原 Cookie/JWT，业务权限仍在 SaaS 审批。

## 1. 先声明新身份

所有新建入口（本机、开发机和 AX）先在配置端执行；以下命令由 AI 运行，用户表达目标与授权即可：

```text
python3 <本Skill>/scripts/saas_setup.py prepare \
  --agent-name <名称> --directory <绝对路径/0700配置目录> \
  --agent-env <绝对路径/私有目录/名称.env>
```

名称以字母/数字开头，只含字母、数字、下划线或短横线，最长 63 字符。入口先写 `<名称>.saas-required`，再生成独立 Buzz 密钥；只返回公钥/npub 和公开进度。`identity.json` 保存稳定意图和公钥，私钥只在 0600 env。同参数重试复用密钥；检查点丢失或既有未知 env 均停止核对，不另铸身份。此处是配置端的准备标记；实际运行端的 env 和同名标记由第4节 `receive` 安装到 launcher 固定读取的位置，不能用准备目录代替运行端安装。

## 2. 新版 Desktop 的外部 Agent 身份

Buzz Desktop 1.0.9 已验证的入口为 Settings → Security → Authorize external identity。AI 提交上述公钥，核对 owner/社区和官方真实授权范围，再在获准后完成授权并把该 Agent 以 bot 加入目标频道。只把 Agent 自己的 `BUZZ_AUTH_TAG`、`BUZZ_ACP_AGENT_OWNER` 写入其 env；不导出 owner 私钥。

官方此背书没有时间或事件类型限制，持有它的程序还可指挥 owner 的编码 Agent；不能把它解释为“仅允许频道聊天”。这与 SaaS 权限独立。授权或加入新受众仍遵守当次动作的授权要求。已存在的托管/旧版身份的 kind:0/30177 维护方式保留在 [runtime-setup](runtime-setup.md#3-agent-的频道识别和运行策略)，不强迫新版路径导出 owner 私钥来满足旧步骤。

## 3. 自动创建或关联公司账号

配置端先复用员工本人的 CLI profile。平台 Skill 经应用目录选中正式入口，走原 OIDC，使用平台自己的 Cookie/Session；写请求沿用原 Origin 和 CSRF。后台管理 Token 不离开平台，不需要员工证书或 mTLS。若该 profile 当前正在代登录 Agent，平台 Skill 拒绝作为员工操作；须显式恢复本人或选择另一个本人有效 profile，不能偷偷切换、借机器身份开户。

```text
python3 <本Skill>/scripts/saas_setup.py --cli <正式CLI真实绝对路径> \
  --directory <同一0700配置目录> --profile-name <名称> \
  --buzz-pubkey <prepare返回的真实公钥hex> --realm company \
  --mode create --name <用途名称> --agent-env <同一名称.env>
```

关联已有账号改为 `--mode link --agent-id <平台UUID>`；不按同名账号认领。配置端员工可加 `--profile` 和 `--expect-profile-id`，它们不成为运行端身份。创建者默认可领；关联他人账号须由创建者先授予**凭据领取资格**，代登录资格不代替领取资格。

入口保存原请求/幂等键、等待指定 operation 成功与 active/UID/版本确认，重验员工领取资格，将该Agent的机器认证凭据（含用户名、App Password、身份/凭据版本和有效期）保存为私有文件，再在独立 XDG 目录登记机器 profile、实际 login/apps 核验并发布绑定。期间不输出密码、Cookie 或员工认证；普通失败保留检查点。公司绑定 ready 不等于 Buzz worker 已启动。

## 4. 交付到实际运行机器

本机与远程运行端都执行 `export` → `receive`，使用不同的配置端目录与目标端账号目录。远程部署另经已有受控 SSH/AX 文件通道传送交付包；不要手写一次性的复制/登记脚本。配置端可暂存在任意私有目录，但运行端 env 必须是实际系统用户 home 下的 `.config/buzz/agents/<名称>.env`，与 canonical launcher 完全一致；以有效 UID 的系统账号记录为准，不能通过覆盖 `HOME` 改写。路径不符时在创建目标目录、登记 profile 前拒绝。

```text
# 配置端：导出 Agent 自己的交付包
python3 <本Skill>/scripts/saas_setup.py export \
  --directory <配置目录> --agent-env <名称.env> --output-directory <私有交付包目录>

# 运行端（也包括本机）：安装正式CLI及该Skill后，以实际运行的系统用户执行
python3 <本Skill>/scripts/saas_setup.py receive \
  --bundle-directory <目标机私有交付包目录> --directory <目标机0700账号目录> \
  --agent-env <系统账号home>/.config/buzz/agents/<名称>.env --profile-name <同一名称> \
  --cli <目标机正式CLI真实绝对路径>

# 同一目标机中断恢复，不重复创建或领取
python3 <本Skill>/scripts/saas_setup.py recover \
  --directory <同一目标机账号目录> \
  --agent-env <系统账号home>/.config/buzz/agents/<名称>.env \
  --profile-name <同一名称> --cli <同一CLI真实绝对路径>
```

导出目录必须为空或仅包含完全一致的这三个交付文件；遇到额外文件/目录先拒绝，避免连带交付。交付包严格只有 `delivery.json`（允许的公开身份/版本/摘要）、`credentials.json`（该Agent的机器认证凭据，含App Password及身份/版本/有效期）和 `identity.env`（该 Agent 的密钥、owner 公钥与背书），目录 0700、文件 0600。**不交付员工会话、员工 profile、整个 runtime、模型账号或配置端绝对路径/profile ID。**接收端保留自身运行配置，核验公钥、背书、版本、期限和来源摘要，登记实际目标 profile 并立即保存返回 ID；login/apps 核对 UID 后才更新 env、binding 和 ready。

已有 canonical 路径的接收端继续使用原目录和 `delivery-checkpoint.json` 恢复；仅完成配置端 setup 的旧目录仍用原 setup 命令恢复，不能当作接收端 recover。旧候选若把运行 env 接收到了其他路径，不自动移动或改写其检查点：核对原 Agent-only 交付包后，在新的目标账号目录向 canonical env 重新 receive；不得重新开户、领取或覆盖不同公钥的同名旧 Agent。

`receive/recover` 不启动 worker。模型登录及 canonical launcher 的安装沿原流程：helper `buzz_claude_runtime.py` 为 0400，launcher `run-agent.py` 为 0500，同源安装。启动前再检查绑定、实际 Buzz 密钥指纹、机器来源/期限、realm、UID/版本和准确 profile ID；失败不得 exec/订阅/接单。不新增 per-Agent wrapper。AX 的标准 Codex 配置与隔离见 [ax-sandbox](../../../infrastructure/ax-sandbox/SKILL.md#7-部署-buzz-agent)；模型登录成功不能代替真实工具执行。

## 文件与失败恢复

| 文件 | 内容 |
| --- | --- |
| identity.json / 名称.saas-required | 新身份意图/公钥、不可跳过的绑定标记；无私钥 |
| checkpoint.json | 配置端员工/模式/幂等键、平台账号/操作、登记进度与已确认 ID；无密码 |
| delivery.json / delivery-checkpoint.json | 目标端交付身份/摘要、阶段、登记结果与恢复意图；无密码 |
| credentials.json | 该Agent的机器认证凭据，含用户名、App Password及身份/版本/有效期；0600，不输出 |
| identity.env | 该Agent的Buzz私钥、owner公钥与背书；0600，不输出 |
| binding.json / runtime/ | binding.json为不含密码的身份/路径/版本绑定；runtime/为独立CLI config/state/data，其中可含该Agent的认证与SaaS会话，不复制员工profile。 |

以上文件的私有权限不代表应用层加密；当前系统用户、root或可读取备份的主体仍可能取得凭据。只交付该Agent所需文件，凭据不得进入仓库、镜像、聊天、日志或普通回执；平台后台管理Token不离开平台。

配置端重试 create/link 会重验当前员工领取资格；同一 worker env 已绑定其他目录时，在调用平台前拒绝覆盖，继续使用原目录恢复，迁移则使用上述 export/receive。目标接收还固定 CLI 绝对路径、配置模式、XDG路径及 custom 配置路径/内容摘要；已有 env 绑定另一个目录时拒绝重新登记/覆盖。首次无效交付仅留下互斥锁，不算已登记；修正包后可同目录重试。一旦记录实际交付意图，丢检查点仍须停止核对。目标端 `recover` 只使用已合法交付的有效来源，不重新向平台领取，不需要员工认证。撤销领取资格阻止后续领取，不宣称已交付的 App Password 自动失效。

profile 登记前写 started，返回准确 ID 后写 confirmed。结果未知时不重复 add、不按名称猜；AI 核对隔离注册表中的 kind/realm/来源，取得准确 ID 后用原命令加 `--reconcile-profile-id`，仍须真实机器认证。检查点丢失、身份/来源/版本/参数不一致、期限已到或权限异常均停止，不覆盖其他 Agent，不自动换号或续密。默认 App Password 360 天；轮换和运行机器更新后置。

## 验收与证据

本地覆盖准备即拦截、密钥稳定重试、create/link、领取撤权、符号链接/权限、未知登记、目标机恢复不重建、错 UID/版本及旧 Agent 兼容。生产基线和本轮候选的独立目录交付验证分别记录在 [专项报告](https://gitlab.addx.ai/DEV/authentik-identity-sync/-/blob/47da09f48f531a86db03d5a9131065aacb1656a0/docs/requirements/485/validation/buzz-setup/README.md)；候选位于功能分支，尚未随 main 发布。

真实频道验收只给最终业务目的，例如“查看目标 SaaS 当前用户和指定只读资源”，不在提示中教 Skill/CLI/profile。确认真实 mention、实际 worker 工具调用、目录选目标、SaaS 用户/权限和原 Thread 回帖；新 Thread 不等于清空认证缓存。至少一员工两 Agent、跨员工授权/撤权、全部新旧组合仍按 TDD 完整矩阵单独验收，不用一个已成功案例代替。
