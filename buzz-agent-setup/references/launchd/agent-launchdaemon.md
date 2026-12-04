# 常驻 Agent 进程（macOS arm64 `launchd`）

本页是 [runtime-setup.md](../runtime-setup.md)「用持久用户单元托管 Agent 进程」的 macOS 等价做法。canonical `run-agent.py`、两文件包、0600 env、白名单环境和 recovery 键的要求完全相同，只把 systemd 用户单元换成 `launchd`。GitLab → Buzz 同步定时器见同目录 [README.md](README.md)，不要和本页混用。

## 1. launcher 在 macOS 上接受什么

- 只在 Apple silicon（`uname -m` 为 `arm64`）上支持。Intel Mac、Rosetta 下的 x86_64 Python 都会被拒绝。
- `BUZZ_ACP_BINARY` 必须是**单架构** 64 位 arm64 Mach-O 可执行文件：`MH_EXECUTE`，有且只有一个 `LC_MAIN`，动态链接器是 `/usr/lib/dyld`，入口在可执行段内。universal（fat）文件、x86_64、dylib、旧式 `LC_UNIXTHREAD` 入口、脚本和 ELF 一律拒绝。Linux 上仍只接受 ELF，Mach-O 会被拒绝。
- 回读：`lipo -archs <buzz-acp>` 只输出 `arm64`；`codesign --verify --strict <buzz-acp>` 通过（Apple silicon 不运行未签名的 arm64 代码）；`shasum -a 256 <buzz-acp>` 写进 `BUZZ_ACP_BINARY_SHA256`。拿到的是 universal 包时，先 `lipo -thin arm64 -output <新路径> <原文件>`，再做上面三项回读。
- macOS 没有 `fexecve`。launcher 在同一个 fd 上校验摘要和格式后，先确认 canonical 路径仍指向同一个 inode（dev、ino、size、mtime、ctime 都一致），再按路径 exec。路径和每一级父目录都已经过 owner/mode 检查，所以只有 agent 自己的 uid 或 root 能在两步之间替换文件。

## 2. 主机前提

- 每个 Agent 一个独立 macOS 用户（`sysadminctl -addUser`），不和人共用账户。这就是 runtime-setup「更强的做法」里说的独立 Unix 用户。
- `/usr/bin/python3` 来自 Command Line Tools，要先安装。回读：`/usr/bin/python3 -I -c 'import sys; print(sys.version)'` 不低于 3.9。
- `buzz-acp`、adapter、wrapper 和 `BUZZ_AGENT_SAFE_PATH` 里的每个目录，都必须由 root 或 agent 用户所有，且组和其他人不可写。Homebrew 的 `/opt/homebrew` 属于安装它的管理员用户，对独立 agent 用户来说**不可信**，不要把二进制放那里，也不要加进 safe PATH。
- env 里显式写 `BUZZ_AGENT_SAFE_PATH`（默认值含 `/usr/local/bin`，在 Apple silicon 上常常不存在，launcher 会拒绝启动）和 `LANG=en_US.UTF-8`（macOS 不一定有 `C.UTF-8`）。
- 家目录在 `/Users/<user>`。env、prompt、workdir 的路径都写 canonical 形式；不要经过 `/var`、`/tmp` 这类指向 `/private/...` 的符号链接。

## 3. LaunchDaemon 模板

agent 用户通常不登录图形界面，所以用 system 域的 LaunchDaemon，再用 `UserName` 降权，而不是 `gui/<uid>` 的 LaunchAgent。把 `<user>`、`<name>` 换成实际短名，保存为 `/Library/LaunchDaemons/ai.addx.buzz-agent.<name>.plist`。plist 里没有 secret，也没有 `EnvironmentVariables`：secret 只由 launcher 从 0600 env 读取。

<!-- template:agent-launchdaemon-plist -->
```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>ai.addx.buzz-agent.&lt;name&gt;</string>
  <key>UserName</key>
  <string>&lt;user&gt;</string>
  <key>GroupName</key>
  <string>staff</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/python3</string>
    <string>-I</string>
    <string>/Users/&lt;user&gt;/.config/buzz/agents/run-agent.py</string>
    <string>&lt;name&gt;</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <dict>
    <key>SuccessfulExit</key>
    <false/>
  </dict>
  <key>ThrottleInterval</key>
  <integer>10</integer>
  <key>Umask</key>
  <integer>63</integer>
  <key>ProcessType</key>
  <string>Background</string>
  <key>StandardOutPath</key>
  <string>/Users/&lt;user&gt;/.config/buzz/agents/&lt;name&gt;.log</string>
  <key>StandardErrorPath</key>
  <string>/Users/&lt;user&gt;/.config/buzz/agents/&lt;name&gt;.log</string>
</dict>
</plist>
```

- `KeepAlive.SuccessfulExit=false` 对应 systemd 的 `Restart=on-failure`；`ThrottleInterval` 是重启间隔下限。
- `Umask` 是十进制，63 即 `0077`。
- 不写 `WorkingDirectory`：launcher 自己 `chdir` 到已校验的 checkout。

## 4. 安装与读回

以 agent 用户安装两文件包（与 runtime-setup 第 5 节相同），并预建日志文件：

```bash
sudo -u <user> -H sh -c 'umask 077; touch ~/.config/buzz/agents/<name>.log'
```

以管理员安装 plist 并启动：

```bash
sudo install -o root -g wheel -m 0644 ai.addx.buzz-agent.<name>.plist /Library/LaunchDaemons/
plutil -lint /Library/LaunchDaemons/ai.addx.buzz-agent.<name>.plist
sudo launchctl bootstrap system /Library/LaunchDaemons/ai.addx.buzz-agent.<name>.plist
sudo launchctl print system/ai.addx.buzz-agent.<name>      # state = running，有 pid
ps -o user=,command= -p <pid>                              # 用户是 <user>，命令是 buzz-acp --relay-url ...
tail -n 50 /Users/<user>/.config/buzz/agents/<name>.log
```

日志里出现 `run-agent: launch contract failed` 时，进程会按 `ThrottleInterval` 反复重启。先 `bootout` 停下，再逐项核对第 1、2 节，不要放宽检查。

改了 env 或 prompt 后重启：`sudo launchctl kickstart -k system/ai.addx.buzz-agent.<name>`，然后重新核对 pid 和启动日志。

## 5. 停用与回滚

```bash
sudo launchctl bootout system/ai.addx.buzz-agent.<name>
sudo launchctl print system/ai.addx.buzz-agent.<name>      # 预期找不到
sudo rm /Library/LaunchDaemons/ai.addx.buzz-agent.<name>.plist
```

回滚 launcher 时按两文件包一起换回上一个已验证 release，再 `bootstrap`。退役时 env、prompt、日志的处理与 runtime-setup「9. 退役 Agent」相同。

## 6. 已知缺口

- 自动恢复控制器（`install_agent_recovery.py`、`recovery_controller.py`）和本机对齐审计（`audit_local_alignment.py`）目前只支持 systemd。macOS 上 launcher 仍要求 `BUZZ_ACP_RECOVERY_REVISION`，也会建好 `~/.local/state/buzz-recovery/<name>/runtime`，但没有控制器在重启后续接会话。上线前把这一点写进该 Agent 的验收记录。
- 本页模板没有在每个 macOS 版本上逐一验证。首次在一台主机上使用时，保存 `sw_vers`、`launchctl print` 脱敏输出、plist 与 launcher 的 SHA-256、`lipo -archs` 和 `codesign --verify` 结果。
