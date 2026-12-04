# 连接、token、网络

实例、Console 登录、申请及口令流程见 [Hub 接入与认证](../../../hardware/rerun-hub/references/saas-access.md)。

## 连接和取数权限

- SDK 使用环境表的 gRPC 地址 `RERUN_HUB_URL`；Console 和 `/hub/v1` 使用同区域的 `RERUN_HUB_HTTP`。Staging、生产 US/EU 从办公网/VPN 访问，且四区均强制使用 `rerun+https://`（本地预览保留 `rerun+http://`）。
- 取数申请最小的 `viewer` 权限，并按 Console 指引签发目标项目的 Notebook 只读口令。将口令由宿主私有注入为 `RERUN_HUB_TOKEN`。使用同区域 `GET /hub/v1/me` 核对身份，再用 SDK probe 核对可见数据集及兼容性。注意 `GET /hub/v1/datasets` 与可见列表按权限过滤返回空结果而非 `403`，与明确鉴权/权限拒绝（`401`/`403`）及单资源 `404` 区分排查。
- 训练的 dataloader 另需 `export REDAP_TOKEN="$RERUN_HUB_TOKEN"`，供 worker 自建客户端。

## 网络

SDK 取数时，Hub 只返回 chunk 位置和对象的**预签名 URL**，数据字节由 SDK 直接对对象存储发 Range 请求拉取。所以跑取数的机器要能直连对象存储：
- 办公网预览：同一主机上的 MinIO（端口 19000）
- US：S3 / Linode
- CN：腾讯云 COS

连得上 Hub 却连不上桶，表现是取数超时或失败。服务端强制经 Hub 转发（FetchChunks）时结果相同，只是更慢。预签名 URL 默认 300 秒过期，拿到就能下载，不能外传。

## 版本

`client.version_info().version` 必须是 `0.38.1`，与本地 `rerun-sdk` 一致。不一致就停下来，不要试别的版本。
