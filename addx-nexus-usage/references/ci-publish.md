# Nexus CI 接入与发布

适用实例为 Nexus SG Community Edition。2026-11-27 回读确认，`3.92.0-03` 实例已有表中六种格式的 hosted 仓。管理账号和角色使用该实例的 UI 或 Basic Auth REST API。发布认证按客户端和实例已启用的认证方式核对，Sonatype User Token 不适用于本实例。下表提供接入路径，各格式的实际发布与安装由项目按后文验收。[实例仓库列表](https://nexus-sg.addx.live/service/rest/v1/repositories) · [版本与认证](saas-access.md#部署版本与官方入口)

## 确认发布和消费入口

- 记录制品格式、目标 hosted 仓、包坐标或版本路径、负责团队、发布 ref 和实际消费地址。AddX 在已分配的 hosted 仓发布，proxy 缓存上游，group 为消费者聚合索引。新建仓使用 `s3-*` blob store。正式版本应保持不可变，确认目标仓的部署策略。Maven 的 snapshot 策略按项目单独确认。[Nexus 仓库管理](https://help.sonatype.com/en/repository-management.html) · [AddX 仓库规则](../SKILL.md#repository-和-blob-store-红线)
- 使用 group 消费时，回读成员和顺序。验证内部包、同名包和已有消费路径的解析结果。group 的读取权限与成员仓直连权限分别核对。AddX 的匿名下载面向允许访问 Nexus 且目标入口已授权匿名读取的内网客户端。[Sonatype 权限说明](https://help.sonatype.com/en/privileges.html)

| 格式 | 发布方式 | 消费验收 |
| --- | --- | --- |
| PyPI | `twine upload` 到 hosted 仓根地址 | 从项目使用的 `/simple/` 索引安装指定包版本。[Sonatype PyPI](https://help.sonatype.com/en/pypi-repositories.html) |
| Raw | HTTP PUT 上传到 hosted 仓的固定版本路径 | 从消费地址下载指定路径的文件，与发布产物比对 SHA-256。[Sonatype Raw](https://help.sonatype.com/en/raw-repositories.html) |
| Maven | Maven 或 Gradle 发布构件、POM 和对应元数据 | 用 Maven 或 Gradle 从消费仓按坐标解析指定版本。[Sonatype Maven](https://help.sonatype.com/en/maven-repositories.html) |
| npm | `npm publish` 指向项目使用的 npm hosted registry，核对包的 scope 和发布 registry | 按项目的 registry 配置安装指定包版本。[Sonatype npm](https://help.sonatype.com/en/npm-registry.html) |
| Dart Pub | `dart pub publish` 使用项目在 `pubspec.yaml` 配置的 `publish_to` | 从项目指定的 hosted 地址解析依赖，检查 `pubspec.lock` 的来源和版本。[Sonatype Pub](https://help.sonatype.com/en/pub-repositories.html) |
| NuGet | `dotnet nuget push` 指向目标 hosted 源，按该实例和客户端配置发布认证 | 从消费项目配置的 NuGet 源还原指定包版本，核对实际来源。[Sonatype NuGet](https://help.sonatype.com/en/nuget-repositories.html) |

Raw 和 Maven 的发布示例见 [Nexus Skill](../SKILL.md#raw-和-maven-上传制品)。

### Raw 上传与排查

- Raw PUT 直接发送文件字节，并按格式显式设置 `Content-Type`，例如 `.tar.gz` 使用 `application/gzip`。Python `urllib` 在带请求体且未指定该头时会默认使用 `application/x-www-form-urlencoded`。自定义上传客户端应在 MR 中测试最终准备发送的方法、路径、请求头和请求体，可用本地 HTTP 接收端验收。
- 发布失败时记录 HTTP 状态和脱敏后的错误摘要，保留可关联的请求时间、方法及目标路径。管理员用这些信息对照 Nexus 的 `request.log` 和 `nexus.log`，判断失败发生在认证、权限检查、请求解析还是仓库写入。
- saas-access 首次 Raw PUT 已识别 CI 账号，响应为 HTTP `500`。服务端同时记录 `400: Unable to parse form content`，原因是 gzip 字节被声明为表单。该故障应修正上传客户端的请求头，保留现有账号授权和严格内容类型校验。[根因回执](https://gitlab.addx.ai/engineering/skills/-/issues/485#note_1231285)

## 选择和授权发布账号

本节由有相应权限的 Nexus 管理员执行。GitLab 项目维护者提供项目路径、制品格式、目标仓、发布 ref 和负责团队。管理员回传发布仓、消费地址、账号 ID 和授权范围，凭据通过受控渠道交付。

1. 确认 GitLab 项目完整路径、目标 hosted 仓、发布分支或标签和负责团队。先查项目的 `NEXUS_USER` 和团队已有发布账号记录，再在 **Security → Users / Roles** 或下述 API 核对账号状态、绑定角色及实际权限。账号已启用、权限范围适合本次发布，且该项目和发布 ref 已获准使用该凭据时，可以复用。缺少符合条件的账号时，创建项目专用 CI 账号。
2. 管理员在 **Security → Roles → Create Role** 创建 Nexus 角色，给目标仓授予下表中的实需权限。在 **Security → Users → Create local user** 创建账号并绑定发布角色。凭据配置后启用账号，回读状态与角色。
3. API 操作使用有相应管理权限的账号和 HTTP Basic Auth，从[管理员 API 鉴权](saas-access.md#本机管理员-api-鉴权)注入凭据。通过 `GET /service/rest/v1/security/roles/{id}` 和 `GET /service/rest/v1/security/users?userId=<账号>&source=default` 对账。按 [实例 Swagger](https://nexus-sg.addx.live/service/rest/swagger.json) 的请求结构，使用 `POST /service/rest/v1/security/roles` 和 `POST /service/rest/v1/security/users` 创建缺少的对象。更新用对应资源的 `PUT`，基于回读结果保留其余角色绑定和必要字段。写入结果不明确时先回读再决定是否重试。

共享仓需要细粒度授权时，按目标格式验证 Content Selector 对实际请求的匹配，并检查账号的其他角色是否仍授予更广权限。PyPI 上传向仓库根地址发 POST，请求路径没有包名，Content Selector 无法限制 PyPI 上传的包名。需要隔离 PyPI 发布权限时，按授权边界分配独立 hosted 仓及角色。[Sonatype Content Selectors](https://help.sonatype.com/en/content-selectors.html)

### 选择仓库权限

日常发布给目标 hosted 仓授予 `repository-view` 的 `read`，再按客户端操作选择写权限。仓库级权限覆盖整个目标仓。

| 权限 | 授权条件 |
| --- | --- |
| `read` | 下载制品和发布后回读。 |
| `add` | 客户端需要新增制品。Nexus SG 已验收 PyPI 上传使用 `add` + `read`。 |
| `edit` | 客户端需要通过 HTTP PUT 写入或更新制品。Nexus SG 已验收 Raw PUT 使用 `edit` + `read`。同版本可否覆盖还受仓库部署策略约束。 |
| `browse` | Job 确实需要浏览仓库或搜索制品时授予。调用 Search API 时也需核对 `nx-search-read`。 |
| `delete` | 日常发布不授予。按[制品清理](#制品清理)处理。 |

日常发布角色排除 `nx-admin`、通配仓库权限和仓库配置写权限。如果发布 Job 确实要读取仓库配置，经核对后只授予指定仓的 `repository-admin:read`。例如 Lab App 发布前读取 `devt-drivers` 的配置，核对 Blob Store 是否为 `s3-*`。[Sonatype 权限说明](https://help.sonatype.com/en/privileges.html) · [DEVT 权限验收](https://gitlab.addx.ai/DEVT/devium-lab-app/-/pipelines/447934)

### 新建账号与角色命名

| 对象 | 命名 | GolfMetrics 示例 |
| --- | --- | --- |
| 项目专用 CI 账号 ID | `<项目名>-ci` | `golfmetrics-ci` |
| 项目发布角色 ID | `<项目名>-<制品格式>-publisher` | `golfmetrics-pypi-publisher` |

项目名取 GitLab 项目路径的最后一段，转成小写，将连续的非字母数字字符替换为一个连字符，并去除首尾连字符。制品格式使用 Nexus 的格式标识，例如 `pypi` 或 `maven2`。

创建前按完整 ID 查重。发现可复用的账号或角色时沿用原 ID。同名对象不适合复用时，按相同规则将完整 GitLab 命名空间转为前缀后重新查重，例如 `algo-golfmetrics-ci` 和 `algo-golfmetrics-pypi-publisher`。仍重名时，由维护人确认唯一 ID 后创建。在接入工单记录 GitLab 项目、负责团队、账号 ID、角色 ID 和目标仓。密码通过受控渠道配置。

## 已有账号撤权与验收

1. 盘点涉及的 GitLab 实例、组和项目级变量。记录查询范围、变量来源、环境作用域、受保护状态和可确认的账号 ID，兼容 `NEXUS_PYPI_USER`、`NEXUS_NPM_USER` 等既有变量名。结合发布 Job 及其调用脚本核对生效的项目、ref、目标仓和操作。无法访问的项目、隐藏且无法回读的账号值以及尚未核实的历史使用方标为待核实，由项目维护者核对。凭据留在受控存储。
2. 核对 Nexus 账号的直接及继承角色。按真实发布路径补齐必要的仓库权限，再撤掉实例级和多余的授权，回读账号角色。
3. 撤权后逐仓核对实际需要的操作，记录账号、项目和 Job、目标仓、实际操作、提交 SHA 和结果。按[验收发布](#验收发布)用实际发布身份在隔离版本或新路径验证上传和同版本回读。只消费的仓库验证实际读取路径。尚未执行的操作标为待验证。用同一账号调用管理员接口的只读探针，例如 Nexus SG 的 `GET /service/rest/v1/security/roles/nx-admin`，预期返回 403。

例如 Task #8 的 `embed-ci` 验收中，`embed_artifacts_s3` 有上传和回读证据，`embed-toolchain-s3` 的证据仅覆盖读取。后续接到 `embed-toolchain-s3` 的 Raw PUT 请求时，需要单独回读该仓的 `edit` 权限并验证实际写入。[Task #8 验收](https://gitlab.addx.ai/DEV/nexus-sg/-/work_items/8#note_1224981)

## 配置 GitLab 项目

本节由有项目配置权限的 GitLab 项目维护者执行。使用账号密码的发布流程，在 **Settings → CI/CD → Variables** 将 Nexus 登录账号 ID 填入 `NEXUS_USER`，对应的密码填入 `NEXUS_PASSWD`。例如 GolfMetrics 的 `NEXUS_USER` 是 `golfmetrics-ci`，发布角色 `golfmetrics-pypi-publisher` 在 Nexus 的账号页面绑定。使用格式专用认证时，按该客户端和 Nexus 实例启用的方式注入凭据。

两个变量均设为 `Protected`，关闭变量展开，密码设为 `Masked and hidden`。按项目约定为用户名启用 `Masked`，例如 GolfMetrics。使用环境范围时，在发布 Job 声明匹配的 `environment`，例如环境 `nexus-pypi` 对应 `environment: nexus-pypi`。同时核对项目实际的保护分支、保护标签以及发布 Job 的触发规则。[GitLab CI 规则](../../gitlab-ci/SKILL.md#安全) · [GitLab CI/CD 变量](https://docs.gitlab.com/ci/variables/)

## 验收发布

由 GitLab 项目维护者验证发布流水线和同版本消费。Nexus 管理员负责排查目标仓配置和账号授权。

1. 用项目约定的受保护 ref 跑实际发布 Job，记录 commit SHA、流水线、Job、包坐标或版本路径。单独确认发布 Job 成功，尤其是设置了 `allow_failure` 的 Job。MR 的构建或请求测试通过时，仍需验收实际发布。
2. 在目标 hosted 仓回读发布的版本和制品。格式和交付流程支持时，核对资产摘要与 CI 构建输出一致。
3. 从实际消费入口在干净环境下载、解析或安装同一版本。Raw 仓已开放匿名读取时，使用匿名请求下载固定路径，并与发布产物比对 SHA-256。涉及 group 或代理时，核对解析到的制品与 hosted 上的发布一致。区分凭据回读、Nexus 上传和消费验收的结果。

结果未知或上传只完成一部分时，先回读版本及资产。已发布的同版本制品保持不可变，补发或换版本按项目规则处理。

### Raw 制品更新示例

以 `example-cli` 从 `1.2.3` 更新到 `1.2.4` 为例。在受保护 ref 构建新包，将下面的仓库名替换为项目获准发布的 Raw hosted 仓。按[上传示例](../SKILL.md#raw-和-maven-上传制品)准备发布账号的 netrc 文件。`ALLOW_ONCE` 禁止覆盖已发布路径。

```sh
artifact=example-cli-1.2.4.tar.gz
artifact_url="https://nexus-sg.addx.live/repository/team-example-raw/example-cli/1.2.4/${artifact}"
curl --fail --netrc-file "${NEXUS_NETRC_FILE:?set the publisher netrc path}" \
  --header 'Content-Type: application/gzip' --upload-file "$artifact" "$artifact_url"
```

发布成功后，在可匿名读取该仓且已安装 `curl` 和 `shasum` 的干净环境中，将 `ARTIFACT_URL` 设为同一个新版本 URL，并与 CI 构建记录中的 `EXPECTED_SHA256` 比对。

```sh
curl --disable --fail --output verified-example-cli-1.2.4.tar.gz \
  "${ARTIFACT_URL:?set the versioned download URL}" &&
  printf '%s  %s\n' "${EXPECTED_SHA256:?set the build SHA-256}" \
    verified-example-cli-1.2.4.tar.gz |
  shasum -a 256 -c -
```

校验通过后，将消费方配置或 lockfile 更新到 `1.2.4` 的 URL 和已核验的 SHA-256，再跑消费验证。保留仍被引用的 `1.2.3`，需要回滚时可切回该版本的 URL 和摘要。

## 制品清理

### 选择清理身份

- 一次性清理由管理员按获批清单代删，或用独立维护身份执行。使用 Content Selector 限定范围时，先按实际删除接口核验权限匹配。
- 清理 Job 确需复用发布账号时，沿 CI 入口和调用脚本核实发往 Nexus 的 `DELETE` 请求，记录目标仓和证据链接，再按明确批准的范围授权。识别 Runner 本地文件清理，例如 Lattice 发布脚本在上传结束后用 `deleteSync()` 清理本地临时压缩包。核对角色的直接及继承权限和受影响账号。仓库级 `repository-view` 的 `delete` 覆盖整个目标仓，绑定该角色的账号均受影响。记录项目、账号、角色、仓库、权限、负责人，以及授权期限或回收条件。授权后回读角色与账号绑定。[Lattice 发布脚本](https://gitlab.addx.ai/platforms/lattice/-/blob/b1ecdc2e0b0d11079089c9a73b8168e1a720124d/tools/nexus_publish/bin/nexus_publish.dart#L195)

### 核对清单并验收

1. 在关联 Issue 记录可访问的批准清单链接或 GitLab Job 制品链接、清单 SHA-256、目标仓和条目数。删除前核对清单与仓库现态。按资产 ID 删除时，逐项核对 ID、仓库、路径和制品摘要。检查仍被发布清单或产品组合引用的制品，确认保留范围。
2. 按已核对的条目执行。重试前回读当前状态，区分已删除、已不存在和仍待处理的条目。无法匹配的条目交回清理负责人核对。
3. 回读清理结果，在 Issue 记录清单摘要、实际删除数、已不存在数、保留资产核验结果和执行回执。临时权限用完后收回并回读。已结束的一次性清理可用原回执核对。

`embed-ci` 的清理 Job 实际只在 `embed_artifacts_s3` 上执行 DELETE。获批后，管理员为 `embed-raw-publisher` 补上 `nx-repository-view-raw-embed_artifacts_s3-delete` 并回读绑定。重试时先核验清单指定的 132 项保留资产，随后删除 86 项。删除后逐项确认目标路径返回 404，并确认其余 817 项资产未变。[授权回执](https://gitlab.addx.ai/DEV/nexus-sg/-/work_items/8#note_1228529) · [清理 Job](https://gitlab.addx.ai/EM/build/t33a-t32proa_build/-/jobs/3365271)

### 删除单个资产或整个组件版本

在已安装 `curl` 和 `jq` 的 Bash 环境中操作。使用已有清理授权的身份，将只包含 Nexus SG 凭据的受控 netrc 路径注入 `NEXUS_NETRC_FILE`。用 `GET /service/rest/v1/assets?repository=<仓库名>` 或 `GET /service/rest/v1/components?repository=<仓库名>` 定位已批准条目。有 `continuationToken` 时用同名查询参数继续分页。将选定的 ID 填入 `ASSET_ID` 或 `COMPONENT_ID`。[Nexus SG 实例 Swagger](https://nexus-sg.addx.live/service/rest/swagger.json)

```sh
nexus_api() {
  local endpoint=$1
  shift
  curl --disable --silent --show-error \
    --netrc-file "${NEXUS_NETRC_FILE:?set the maintenance netrc path}" \
    "$@" "https://nexus-sg.addx.live/service/rest/v1/${endpoint}"
}
```

删除单个 Raw 文件时，先读取 Asset ID 对应的仓库、路径和摘要，与[批准清单](#核对清单并验收)逐项核对。

```sh
target=
encoded_id=$(jq -nr --arg id "${ASSET_ID:?set the approved asset ID}" '$id | @uri') &&
  asset=$(nexus_api "assets/$encoded_id" --fail) &&
  printf '%s\n' "$asset" | jq -e '{id, repository, path, checksum}' &&
  target="assets/$encoded_id"
```

删除整个 PyPI 包版本时，先读取 Component ID 对应的仓库、包名、版本及全部资产。只有当整个组件的资产都在批准范围内，才按组件删除。Raw 的版本目录可包含多个独立组件，清理整个 Raw 版本目录时按批准清单逐个处理资产。

```sh
target=
encoded_id=$(jq -nr --arg id "${COMPONENT_ID:?set the approved component ID}" '$id | @uri') &&
  component=$(nexus_api "components/$encoded_id" --fail) &&
  printf '%s\n' "$component" |
    jq -e '{id, repository, format, group, name, version, assets: [.assets[] | {id, path, checksum}]}' &&
  target="components/$encoded_id"
```

选择上述一种查询方式，在同一 shell 中核对当前 `target` 对应的完整影响范围，然后执行删除和只读回查。DELETE 预期返回 `204`，同一身份对该对象的 GET 预期从删除前的 `200` 变为 `404`。再核对批准清单中的各文件路径已不可访问，以及应保留的文件仍可下载且摘要一致。遇到其他状态或结果不明确时，先按[清单回读流程](#核对清单并验收)对账。

```sh
nexus_api "${target:?query the approved target first}" \
  --request DELETE --output /dev/null --write-out 'DELETE HTTP %{http_code}\n'
nexus_api "$target" --output /dev/null --write-out 'GET HTTP %{http_code}\n'
```

### 定期清理

- 定期清理由管理员先在实例管理界面核对策略、预览和任务能力。确认支持后，先预览清理范围，再绑定仓库并配置定时执行。Nexus SG 的版本和已核对能力见[清理能力](saas-access.md#清理能力)。[Sonatype Cleanup Policies](https://help.sonatype.com/en/cleanup-policies.html)

## PyPI 示例

公司共享的 Python SDK 仓为 `internal-pypi-s3`，类型为 PyPI hosted，使用 S3 blob store，已有版本不可覆盖。上传走 hosted 仓根地址，安装走 `/simple/` 索引或指定版本的 wheel 下载链接。PyPI proxy 缓存上游，group 聚合成员索引供消费使用。[共享 PyPI 仓配置](https://gitlab.addx.ai/DEV/nexus-sg/-/issues/4)

发布 Job 在干净工作区构建并检查制品，再用 `twine` 读取 CI 变量：

```sh
python -m build
python -m twine check dist/*
TWINE_USERNAME="${NEXUS_USER:?NEXUS_USER is required}" \
TWINE_PASSWORD="${NEXUS_PASSWD:?NEXUS_PASSWD is required}" \
TWINE_REPOSITORY_URL="https://nexus-sg.addx.live/repository/internal-pypi-s3/" \
python -m twine upload --non-interactive dist/*
```

发布 Job 需预装 `build` 和 `twine`，并使用本次发布构建的 `dist/` 制品。GolfMetrics 的约定是受保护 `main` 发开发版、受保护版本标签发正式版，MR 做构建和测试。正式版和开发版均已完成上传和同版本安装验收。[GolfMetrics 验收](https://gitlab.addx.ai/ALGO/golfmetrics/-/issues/3#note_1224326)

### 从 PyPI 安装

使用方从项目提供的消费索引安装指定版本。在允许访问 Nexus 的内网，开放的索引可匿名使用。通过 wheel 下载链接安装时，依赖沿用消费端配置的索引。

使用 `pypi-group` 的项目可以在干净环境运行以下命令，`PACKAGE_VERSION` 填实际包名和版本。验收时使用单一确认过的索引，避免多个索引之间同名包的解析歧义：

```sh
python -m pip install --no-cache-dir \
  --index-url https://nexus-sg.addx.live/repository/pypi-group/simple/ \
  "${PACKAGE_VERSION:?set package==version}"
```

执行前确认环境没有额外配置的索引和本地包来源。仅验证制品下载时可以使用 `--no-deps`，完整消费验收还要验证依赖可解析。[pip 安装文档](https://pip.pypa.io/en/stable/cli/pip_install/#finding-packages)

若 group 索引找不到已发布版本，先核对包名和版本，再请 Nexus 管理员确认目标 hosted 仓的 group 成员配置。2026-11-27 回读确认 `internal-pypi-s3` 已加入 `pypi-group`，`devium`、`a4x-auth`、`addx-collect-sdk` 的索引均返回 200。[Group 配置](https://nexus-sg.addx.live/#admin/repository/repositories:pypi-group)
