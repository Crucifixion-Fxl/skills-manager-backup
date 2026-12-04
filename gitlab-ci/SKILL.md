---
name: gitlab-ci
description: Create and review .gitlab-ci.yml files based on GitLab CI best practices and company standards. Use when creating CI/CD pipelines for new projects, reviewing existing .gitlab-ci.yml, or optimizing pipeline configuration.
---

# GitLab CI

## 描述

创建和审查 `.gitlab-ci.yml` 文件。基于 GitLab CI 官方最佳实践、DRY/SSOT 设计模式和公司标准。

**适用场景：**

- 为新项目创建 `.gitlab-ci.yml`
- 审查已有的 `.gitlab-ci.yml`
- 优化 CI/CD 流水线性能与可维护性

**创建模式**：确认项目技术栈和部署方式 → 基于下方规则生成配置 → 自查是否符合所有规则。

**审查模式**：读取 `.gitlab-ci.yml` 及 `include:` 引用的文件 → 按规则逐项检查（标注 ID）→ 输出报告：

- 🔴 **必须修复**：违反强制规则
- 🟡 **建议改进**：不符合最佳实践
- 🟢 **可选优化**：进一步优化空间

## Issue lifecycle gate

- 创建或修改项目 CI 配置前，按 [`gitlab-issue-sop` 生命周期契约](../../collaboration/gitlab-issue-sop/references/lifecycle-binding.md) 验证关联 Issue（可跨项目）。只读审查可在缺少 binding 时输出事实，但不得给出可用于 merge/release 的 PASS。
- MR pipeline 的可信 adapter 从 MR 描述中提取完整 `Issue:` URL 作为候选（兼容旧的 `Work Item:` / `Root Issue:` 行），然后实时验证 Issue 可读、有 assignee，且 GitLab 将当前 MR 列为该 Issue 的 related MR。Issue 可以跨项目。不得要求 `Closes`/`Fixes`/`Resolves` 或依赖 `closes_issues` 放行。
- adapter 输出的 `issue_binding` 至少包含 contract version、host、project ID、Issue IID/URL、state、assignee IDs、snapshot digest 和 `verified_at`。分支名、commit message、自由文本裸 `#IID` 或客户端 JSON 不可信。
- 读取 Issue 与 related-MR API 的 adapter 必须使用明确批准、具备最小 read-api 权限的凭据；当前全局 Code Review 使用 `MR_USER_TOKEN`，不得静默回退到能力不足的 `CI_JOB_TOKEN`。
- consumer job 必须 fail closed：binding 缺失、`issue_binding_evidence.status` 非 verified、无 assignee、当前 MR 不在 related MR 中、snapshot 无法核验或 revision 漂移时，不运行会给出通过结论的 review/release Gate。Issue 属于其他项目或 state 为 `closed` 不是拒绝理由（closed 是 release 回流等场景的合法终态）。
- pipeline 完成后只把 terminal pipeline ID/status、exact commit SHA、artifact/report 固定链接和证据边界写回关联 Issue；完整日志保留为 CI artifact。写回需幂等并读回。

## 公司标准

### Runner Tag 规范

默认 tag 与选择规则以 [gitlab-instance-runners](../gitlab-instance-runners/SKILL.md) 为准，这里不另维护清单：

| Tag | 用途 |
|-----|------|
| `runner` | 常规构建/测试（默认） |

使用 `default.tags` 统一设置；需要区域、架构、NAT、GPU 或镜像构建到指定 Harbor 时，按 gitlab-instance-runners
的速查表和 `cicd-developer` 的 `clusters.yaml -> runner_tags` 换成精确 tag：

```yaml
default:
  tags:
    - runner
```

### Docker 镜像规范

通过顶层 `variables:` 统一管理镜像版本，禁止在 job 中硬编码。CI 镜像用 Harbor `base/` 路径
（`HARBOR_REGISTRY` 由 runner 注入），不要直接拉 Docker Hub；`base/` 缺该镜像时先提
`DEV/base-images` 的 `images.yaml` MR 同步：

```yaml
variables:
  PYTHON_IMAGE: ${HARBOR_REGISTRY}/base/python:3.11-slim
  NODE_IMAGE: ${HARBOR_REGISTRY}/base/node:20-slim
  GO_IMAGE: ${HARBOR_REGISTRY}/base/golang:1.22-alpine
```

镜像名与 tag 以目标 Harbor `base/` 实际同步结果为准，上面只示意路径形态。

### ArgoCD GitOps 集成

CI 只负责 Build & Test & Publish，部署通过 ArgoCD GitOps 触发：

- CI 构建镜像 → 推送 Harbor `cicd/<env>-<region>/<app>`（纯 Git SHA tag）
- ArgoCD Image Updater 以 `argocd` write-back 把新 SHA 写回 live Application → ArgoCD 同步到集群
- CI 不写 GitOps 仓库、不持有 Git 写凭据；部署配置、构建 job 模板与 runner tag 由
  [cicd-developer](../cicd-developer/SKILL.md) 生成
- 预览环境：MR 分支自动创建临时 namespace，合并后自动销毁

**红线**：禁止在 CI 中直接 `kubectl apply` / `helm install` 到生产环境。

## 规则

### DRY (Don't Repeat Yourself)

**D1: `default:` 统一公共配置**

`tags`、`image`、`interruptible`、`retry` 等跨 job 公共配置必须放在 `default:` 中，禁止每个 job 重复声明。

**D2: `extends:` 消除 job 重复**

多个 job 共享相同配置时，抽取隐藏 job（`.job-name`）作为基类，子 job 通过 `extends:` 继承。

**D3: YAML 锚点复用数据块**

纯数据（如 `rules:` 条件列表）的重复使用 YAML 锚点（`&anchor` / `*anchor`）。

**D4: `!reference` 选择性复用**

只需复用 job 的某个属性（而非整个 job）时，使用 `!reference [.job, attribute]`。

### SSOT (Single Source of Truth)

**S1: `include:` 引用共享模板**

公司级 CI 模板必须通过 `include:project:` 从 `engineering/ci-templates` 引用，禁止复制粘贴：

```yaml
include:
  - project: engineering/ci-templates
    ref: main
    file:
      - /.gitlab-ci/jobs/<shared-job>.yml  # 例如 sonar-scan.yml
```

**S2: `variables:` 集中管理可变值**

镜像版本、服务名称、区域等可变值必须定义为顶层 `variables:`，禁止在 `script:` 中硬编码。

**S3: `workflow:rules:` 统一流水线触发策略**

在文件顶部使用 `workflow:rules:` 定义何时创建流水线，避免每个 job 各自定义重复的触发条件。

### 结构与现代语法

| ID | 规则 | 严重性 |
|----|------|--------|
| R1 | 使用 `rules:` 代替 `only:/except:`（已废弃） | 🔴 必须 |
| R2 | 使用 `needs:` 构建 DAG 减少流水线耗时 | 🟡 建议 |
| R3 | 定义 `workflow:rules:` 避免重复流水线 | 🟡 建议 |
| R4 | `stages:` 顺序合理（lint → build → test → publish → deploy） | 🟡 建议 |
| R4b | **`stages:` 必须包含 `test`** —— 本实例大多数仓的 `ci_config_path` 指向 `engineering/ci-templates` 的 `entrypoint.yml`，它强制注入 `ci:init` 在 `test` stage。缺 `test` → MR pipeline **创建即 failed，0 job，`yaml_errors: null`，CI Lint 还显示 valid**，极难诊断 | 🔴 强制 |

> **注意：审查 `.gitlab-ci.yml` 时它可能不是真正的入口。** 先查 `ci_config_path`；指向 `engineering/ci-templates` 的仓，其 pipeline 里还有一批**删不掉的注入 job**（`.pre` 的凭据扫描与仓边界检查、`test` 的 `ci:init`、`.post` 的 AI code review）。
> 清单、触发条件与 `global:code-review` 的三档，以 `addx:api-synthetic-monitoring` 的 [`references/ci-templates-contract.md`](../../observability/api-synthetic-monitoring/references/ci-templates-contract.md) 为准——**不要在本 skill 里另写一份**。

### 可靠性

| ID | 规则 | 严重性 |
|----|------|--------|
| R5 | 所有 job 设置合理的 `timeout:` | 🟡 建议 |
| R6 | 网络依赖型 job 配置 `retry:` + `when:` 条件 | 🟡 建议 |
| R7 | 非部署 job 设置 `interruptible: true` | 🟡 建议 |
| R8 | 需要资源清理的 job 使用 `after_script:` | 🟢 可选 |

### 安全

| ID | 规则 | 严重性 |
|----|------|--------|
| R9 | 禁止在 yml 中硬编码密钥/凭证 | 🔴 必须 |
| R10 | 敏感变量使用 CI/CD Variables（masked + protected） | 🔴 必须 |
| R11 | 生产部署 job 限制 `protected` 分支/标签 | 🔴 必须 |

**跨项目获取受保护 CI 脚本**：先核实目标仓库对源项目的 Job Token allowlist 和执行者的读取权限。本 GitLab 实例曾出现同一项目访问关系下，使用 `CI_JOB_TOKEN` 的浅层 Git fetch 成功、Repository Files raw-file API 却返回 404 的情况；不能仅凭 allowlist 推断两种访问方式等价。需要在 job 中运行共享仓库的脚本时，可从受保护分支用短期 `CI_JOB_TOKEN` 做浅层 Git fetch，通过 `GIT_ASKPASS` 从环境变量供给令牌，不把令牌写进 URL、命令参数或日志；固定受信路径并校验脚本摘要后再执行。获取、权限或摘要校验失败时直接阻断，不回退到个人 Token 或未经校验的本地副本。变更上线前，用目标项目的实际 MR 流水线验证访问和失败传播。

### 性能

| ID | 规则 | 严重性 |
|----|------|--------|
| R12 | `artifacts:` 设置 `expire_in:` 避免存储膨胀 | 🟡 建议 |
| R13 | `cache:` 配置正确的 `key:` 和 `policy:` | 🟡 建议 |
| R14 | 大型测试套件使用 `parallel:` 分片 | 🟢 可选 |
| R15 | 部署 job 使用 `resource_group:` 防止并发冲突 | 🟡 建议 |

## 示例

### ❌ Bad

#### 1. 违反 DRY — 大量重复配置

```yaml
build-frontend:
  stage: build
  image: node:20-slim
  tags:
    - sonar-scanner-sg
  script:
    - npm ci
    - npm run build
  rules:
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'

build-backend:
  stage: build
  image: golang:1.22-alpine
  tags:
    - sonar-scanner-sg
  script:
    - go build ./...
  rules:
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'

test-frontend:
  stage: test
  image: node:20-slim
  tags:
    - sonar-scanner-sg
  script:
    - npm test
  rules:
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
```

**问题**：`tags` 重复 3 次（违反 D1），`rules` 重复 3 次（违反 D3），镜像硬编码（违反 S2）。

#### 2. 废弃语法 + 直接部署

```yaml
deploy:
  stage: deploy
  only:
    - main
  script:
    - kubectl apply -f k8s/ --kubeconfig /tmp/kubeconfig
  variables:
    IMAGE: registry.addx.ai/my-service:latest
```

**问题**：使用 `only:` 废弃语法（R1），直接 `kubectl apply` 到集群（ArgoCD 红线），`latest` tag 不可追溯（S2）。

#### 3. 复制粘贴模板

```yaml
# 从其他项目复制的 lint 配置
lint:
  stage: lint
  image: golangci/golangci-lint:v1.55
  script:
    - golangci-lint run
  tags:
    - sonar-scanner-sg
  rules:
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
  allow_failure: true
  # 30 行完全相同的配置在 5 个项目中重复...
```

**问题**：应抽取到 `engineering/ci-templates`（违反 S1），跨项目维护成本高，修改需改 5 处。

### ✅ Good

#### 1. DRY + SSOT 标准写法

```yaml
variables:
  NODE_IMAGE: ${HARBOR_REGISTRY}/base/node:20-slim
  GO_IMAGE: ${HARBOR_REGISTRY}/base/golang:1.22-alpine

default:
  tags:
    - runner
  interruptible: true
  retry:
    max: 2
    when:
      - runner_system_failure

workflow:
  rules:
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
    - if: '$CI_COMMIT_BRANCH == "main"'

.mr-only:
  rules: &mr-rules
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'

include:
  - project: engineering/ci-templates
    ref: main
    file:
      - /.gitlab-ci/jobs/<shared-job>.yml

stages:
  - build
  - test
  - publish

build-frontend:
  stage: build
  image: $NODE_IMAGE
  rules: *mr-rules
  script:
    - npm ci
    - npm run build
  artifacts:
    paths: [dist/]
    expire_in: 1 day

build-backend:
  stage: build
  image: $GO_IMAGE
  rules: *mr-rules
  script:
    - go build ./...

test-frontend:
  stage: test
  image: $NODE_IMAGE
  rules: *mr-rules
  needs: [build-frontend]
  script:
    - npm test
  coverage: '/coverage: \d+\.\d+%/'
```

**优点**：

- `default:` 统一 tags/retry/interruptible（D1）
- YAML 锚点 `&mr-rules` 复用触发条件（D3）
- `variables:` 管理镜像版本（S2）
- `include:` 引用公司模板（S1）
- `workflow:rules:` 统一触发策略（S3）
- `needs:` 加速 DAG（R2）
- `artifacts:expire_in:` 控制存储（R12）

#### 2. 部署（ArgoCD GitOps）

不要在业务仓 CI 里写部署 job（包括克隆 GitOps 仓库改 tag 再 push）：这需要 Git 写凭据，且与
Image Updater `argocd` write-back 合同冲突。镜像构建 job（Kaniko、Harbor 路径、runner tag）和
部署配置统一按 [cicd-developer](../cicd-developer/SKILL.md) 的 Build 流程与 `recipes/ci/` 模板生成。

## 豁免

| 场景 | 条件 |
|------|------|
| 极简项目 | 只有 lint/test 无部署需求，可省略 ArgoCD 集成 |
| 遗留项目迁移 | `only:/except:` 迁移期间可暂时保留，需制定迁移计划 |
| 一次性脚本 | 临时 CI job 可简化，需标注 `# TODO: cleanup` |

## References

- [GitLab CI/CD YAML syntax reference](https://docs.gitlab.com/ee/ci/yaml/)
- [GitLab CI/CD pipeline efficiency](https://docs.gitlab.com/ee/ci/pipelines/pipeline_efficiency.html)
- [GitLab CI/CD `rules:` keyword](https://docs.gitlab.com/ee/ci/yaml/#rules)
- [GitLab CI/CD `needs:` keyword](https://docs.gitlab.com/ee/ci/yaml/#needs)
- [GitLab CI/CD `include:` keyword](https://docs.gitlab.com/ee/ci/yaml/#include)

## 平台服务协作

- Buzz **gitsecops** · `@gitsecops-desk`。GitLab、共享 CI、Runner、缓存、CICD 接入与部署平台问题。
- Buzz **devops** · `@运维需求处理`。先用相关 skill 自查、自助，做不了的运维、SRE 需求和问题带着证据来：仓库和权限、构建和流水线、镜像、ArgoCD、Vault 权限和密钥、Apollo，以及云资源、网络、DNS、证书、集群和节点、日志和监控平台、线上故障；Agent 自行处理或分发，做不了时转负责人季润丰、吕强、丁哲炜。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
