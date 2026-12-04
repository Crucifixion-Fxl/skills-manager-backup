---
name: addx-nexus-usage
description: AddX Nexus Repository 使用指南。访问 nexus-sg.addx.live 下载或上传制品、申请上传账号、创建 repository、选择 blob store、排查 Nexus SG 部署和权限问题时使用。
---

# addx-nexus-usage

AddX SG Nexus Repository Manager 使用指南。只记录公司内部地址、权限规则、repository/blob store 约束和常用上传方式；Sonatype Nexus 官方 API 细节按需查官方文档。

## Description

首次接入/变更扫描与日常认证入口见 [SaaS 接入](references/saas-access.md)；已有平台业务契约与授权门禁仍在本 Skill 维护。

| 项目 | 信息 |
|------|------|
| 服务地址 | `https://nexus-sg.addx.live/` |
| 产品版本 | Sonatype Nexus Repository Manager 3 社区版 |
| 登录方式 | 不支持飞书 SSO；上传账号由负责人发放 |
| 下载权限 | 内网白名单内支持匿名下载 |
| 维护人 | [周旭兆（@xzhou1）](https://gitlab.addx.ai/xzhou1) |
| 上传权限 | 向维护人申请；CI Job 使用团队账号 |
| 服务仓库 | `https://gitlab.addx.ai/DEV/nexus-sg.git` |
| ArgoCD 仓库 | `https://gitlab.addx.ai/DEV/argocd-apps.git` |

## 按任务选择入口

| 使用角色 | 操作与入口 |
| --- | --- |
| 普通使用者 | 查找、下载或安装指定版本。先确认项目提供的消费地址、包坐标或文件路径，再按格式使用客户端。[下载制品](#匿名下载制品) · [PyPI 安装](references/ci-publish.md#从-pypi-安装) |
| GitLab 项目维护者 | 确认制品格式、目标仓和发布分支或标签，申请或确认已有发布账号，配置项目 CI 变量和发布规则，并验证实际上传与同版本安装。[确认发布和消费入口](references/ci-publish.md#确认发布和消费入口) · [配置 GitLab 项目](references/ci-publish.md#配置-gitlab-项目) · [验收发布](references/ci-publish.md#验收发布) |
| Nexus 管理员 | 分配 hosted 仓，核对 CI 账号能否复用，按需创建账号和角色，治理已有账号的授权。[管理员 API 鉴权](references/saas-access.md#本机管理员-api-鉴权) · [选择和授权发布账号](references/ci-publish.md#选择和授权发布账号) · [已有账号撤权与验收](references/ci-publish.md#已有账号撤权与验收) · [制品清理](references/ci-publish.md#制品清理) |

按当前任务选择入口，并核对操作者在目标系统对目标项目或仓库的实际权限。同一个人可以承担多个角色，每项管理操作分别核对 GitLab 或 Nexus 权限。

## Rules

### 访问和认证

- Nexus 社区版无法接入飞书 SSO。用户说"无法飞书登录"时，不要按 SSO 问题排查。
- 允许访问 Nexus 的内网客户端可匿名下载已开放的制品。下载失败时，先核对消费地址、目标包版本、网络和仓库读取权限。
- 上传制品需要目标仓的发布权限。个人上传向维护人申请。CI Job 使用获准为该项目发布的团队账号；已有账号满足授权范围时可复用。
- 凭证只能放在本地环境变量、GitLab CI Variables、Vault 或其他受控密钥系统中；禁止写入代码、Dockerfile、README、脚本或日志。

建议环境变量。新 CI 统一使用 `NEXUS_USER` / `NEXUS_PASSWD`；历史 Java 模板可能使用 `NEXUS_PASS`，遇到旧项目时按现有变量名兼容，不要盲目改动已运行的 CI。

```bash
export NEXUS_URL="https://nexus-sg.addx.live"
export NEXUS_USER="<upload-user>"
export NEXUS_PASSWD="<upload-password>"
```

### Repository 和 blob store 红线

上传制品前必须确认目标 repository：

1. 必须使用自己创建或团队分配的 repository。
2. 不要把不同团队、不同项目的制品混到不相关 repository。
3. AddX 发布目标使用分配的 hosted repository；proxy 和 group 用于消费。
4. 新建 repository 时，blob store 必须选择 `s3-*`，禁止选择 `default`。

普通上传账号不一定有 repository 创建权限。没有创建权限时向维护人申请创建或分配 repository，不要为了绕过权限复用公共 repository。

`default` 是 Nexus 本地 PVC 存储，容量受 Kubernetes PVC 限制；`s3-*` 使用 S3 bucket，更适合制品长期存储、容量增长和后续扩展。发现用户准备向 `default` 对应的 repository 上传新制品时，先停下来提醒其改用 `s3-*` blob store 的 repository。

### 匿名下载制品

允许访问 Nexus 的内网客户端可匿名下载已开放的制品。在 Nexus 页面浏览或搜索时可选 `Continue without login`，安装依赖时使用项目指定的索引。原始文件可按版本路径下载：

```bash
curl -fL -o artifact.tar.gz \
  "${NEXUS_URL}/repository/<repo>/<path>/artifact.tar.gz"
```

### Raw 和 Maven 上传制品

Raw hosted repository 支持直接上传文件。使用 curl 时，由受控密钥系统提供 netrc 文件，或在 Job 中用 `NEXUS_USER` 和 `NEXUS_PASSWD` 生成只供当前用户读取的临时 netrc 文件，并在 Job 结束时清理。文件只配置目标 Nexus 主机，将路径通过 `NEXUS_NETRC_FILE` 传给 curl。

```bash
curl --fail --netrc-file "${NEXUS_NETRC_FILE:?NEXUS_NETRC_FILE is required}" \
  --header 'Content-Type: application/gzip' \
  --upload-file ./artifact.tar.gz \
  "${NEXUS_URL}/repository/<your-raw-hosted-repo>/<team>/<project>/<version>/artifact.tar.gz"
```

Maven hosted repository 优先使用 Maven 工具发布，避免只上传 `.jar` 导致 POM、metadata 或坐标信息缺失：

```bash
mvn deploy:deploy-file \
  -Durl="${NEXUS_URL}/repository/<your-maven-hosted-repo>/" \
  -DrepositoryId="<server-id-in-settings>" \
  -DgroupId="com.addx" \
  -DartifactId="my-lib" \
  -Dversion="1.0.0" \
  -Dpackaging="jar" \
  -Dfile="./my-lib-1.0.0.jar" \
  -DpomFile="./pom.xml"
```

如果必须用 curl 操作 Maven repository，只把它当作路径形态示例；正式发布前必须确认 POM、metadata、checksum 和 Maven 坐标完整，否则消费端可能无法解析依赖。

`<server-id-in-settings>` 必须在 Maven `settings.xml` 的 `<servers>` 中配置，凭证从 `NEXUS_USER` / `NEXUS_PASSWD` 注入，不要写进 `pom.xml`。

执行上传前，替换：

- `<your-raw-hosted-repo>` / `<your-maven-hosted-repo>`：自己的 hosted repository 名称。
- `<team>/<project>/<version>`：团队、项目和版本路径。
- 文件名和版本号：必须与实际制品一致。

CI Job 中使用团队账号发布 `.tar.gz` 的示例：

```bash
test -n "${CI_COMMIT_TAG}" || { echo "CI_COMMIT_TAG is required; use this job only in tag pipelines"; exit 1; }

curl --fail --netrc-file "${NEXUS_NETRC_FILE:?NEXUS_NETRC_FILE is required}" \
  --header 'Content-Type: application/gzip' \
  --upload-file "${ARTIFACT_PATH}" \
  "${NEXUS_URL}/repository/${NEXUS_REPOSITORY}/${CI_PROJECT_PATH}/${CI_COMMIT_TAG}/${ARTIFACT_NAME}"
```

其他制品按实际格式设置 `Content-Type`。自定义上传客户端的请求头核验见 [Raw 上传与排查](references/ci-publish.md#raw-上传与排查)。

非 tag pipeline 不要直接复用这个路径模板；需要 snapshot 或 branch 版本时，先明确版本命名规则。

### 部署和配置溯源

Nexus SG 服务由 GitOps 管理：

- `DEV/nexus-sg`：Nexus 服务自身的 Dockerfile、Kubernetes manifests、overlay、Ingress、PVC、S3 bucket 等声明式配置。
- `DEV/argocd-apps`：ArgoCD Application 声明，负责把 `nexus-sg` 对应 overlay 部署到目标集群。

排查部署问题时，先看 ArgoCD Application `nexus-sg-sg-devops` 的 sync/health，再回到 `nexus-sg` 仓库检查期望状态。Nexus UI 内创建的 repository、blob store、账号等运行时配置不等同于 Git 仓库声明，变更前要确认配置来源。

### 常见排查

| 现象 | 优先检查 |
|------|----------|
| 匿名下载 401/403 | 是否在内网白名单/VPN/Runner 允许网络内；URL 是否指向正确 repository |
| 上传 401/403 | 账号是否有目标 repository 上传权限；是否误传 proxy/group repository |
| 上传成功但不符合规范 | repository 是否属于自己或团队；blob store 是否为 `s3-*` |
| CI 上传失败 | 核对实际发布 Job、HTTP 状态、团队账号和变量注入。Raw PUT 错误见 [Raw 上传与排查](references/ci-publish.md#raw-上传与排查) |
| 存储容量问题 | 先确认 repository 使用的 blob store；`default` 走 PVC，`s3-*` 走 S3 |

## Examples

### Bad

```bash
# 把个人账号写进脚本，且上传到不明确的公共 repository
curl -u "alice:plain-password" --upload-file app.tar.gz \
  "https://nexus-sg.addx.live/repository/releases/app.tar.gz"
```

问题：凭证明文落盘，repository 归属不清，未确认 blob store 是否为 `s3-*`。

```text
新建 repository 时选择 blob store: default
```

问题：`default` 使用本地 PVC，不适合作为新制品仓库的默认存储。

### Good

```bash
export NEXUS_URL="https://nexus-sg.addx.live"

curl --fail --netrc-file "${NEXUS_NETRC_FILE:?NEXUS_NETRC_FILE is required}" \
  --header 'Content-Type: application/gzip' \
  --upload-file ./release.tar.gz \
  "${NEXUS_URL}/repository/team-example-raw/team-example/service-a/1.2.3/release.tar.gz"
```

执行前已确认：

- `team-example-raw` 是团队自己的 hosted repository。
- repository 使用的 blob store 是 `s3-*`。
- CI 使用团队账号，凭证来自受控变量或密钥系统。

远端读取模式分别记录：经 SSH 租约调用本机 companion，只证明远端租约可用；不能当作开发机直接访问 Nexus 的原生 API。需要直接原生闭环时，本机和开发机分别访问目标 REST API，比对明确字段并对照网页。匿名仓库列表读取不等于个人身份、私有仓库或上传权限；不要下载 proxy 制品制造读取样本，因为下载可能填充缓存。

网页的 Continue without login 匿名模式与账号密码登录并存，按实际实例分别核验权限。匿名模式只证明公开可见仓库/组件范围，不能证明个人身份或私有仓库授权；缺少本人凭据不阻断已允许的公开读取，将认证范围单独记为未覆盖。网页输入账号密码不代替原生 Basic/CI 凭据，也不单凭输入框推断已部署 LDAP realm；保留平台原生认证契约，不猜上传、删除或管理权限。

组件元数据可用官方 GET /service/rest/v1/components?repository=<已确认仓库>，并用实际返回组件 ID 读取 /components/{id}，只投影仓库、格式、分组、名称、版本和资产数，不访问 downloadUrl 或文件内容。单页有 continuationToken 时不把该页数量当仓库总数；游标不写日志。网页搜索须加仓库范围，关键词精确短语仍可能跨多个版本且展示有上限，选择与原生结果相同的实际版本再对照详情。仓库列表、单页组件、单个详情分别记录范围；anonymous 元数据不证明个人身份或私有授权。当前 UI 可能并存旧 ExtJS 隐藏 DOM 与新界面，优先目标可见可访问树，避免旧隐藏表格冒充当前结果；只提取所需元数据，不保存完整列表快照或下载链接。

## 平台服务协作

- Buzz **devops** · `@运维需求处理`。先用相关 skill 自查、自助，做不了的运维、SRE 需求和问题带着证据来：仓库和权限、构建和流水线、镜像、ArgoCD、Vault 权限和密钥、Apollo，以及云资源、网络、DNS、证书、集群和节点、日志和监控平台、线上故障；Agent 自行处理或分发，做不了时转负责人季润丰、吕强、丁哲炜。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
