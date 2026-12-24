# cuagui-aliasvault-001：AliasVault 强 GUI 三阶段题

自托管密码管理器 AliasVault 上的三张连续工单，React 19 网页端、TypeScript 导入引擎、Rust WASM 保险库核心、.NET 10 API 和 PostgreSQL 15 数据库都在任务容器里。工单以 Mara Voss（自由译者，从商业密码管理器 Keeply 迁回自己的 AliasVault 实例）的口吻写成，只出现在桌面的“Support ticket”窗口里，工单图片是唯一的需求来源。智能体（`desktop`）只能通过 `python3 /opt/cua/gui.py` 截图和操作鼠标键盘，用 `appctl` 部署自己写的代码；网站、数据库和构建产物归 `app` 用户，显示、浏览器与下载目录归 `gui` 用户，工单归 `ref` 用户。

## 概况

| 项 | 内容 |
| --- | --- |
| 上游 | [aliasvault/aliasvault](https://github.com/aliasvault/aliasvault)，AGPL-3.0 |
| 初始状态 | `7e7cd6f31`（主分支 2026-11-19 快照；React 19 + Vite 8 网页端、TS 客户端、Rust WASM、.NET 10、PostgreSQL 15），`git archive` 导出，一个提交，没有历史 |
| 参考解 | 上游 PR #2010 切片 1（前 19 个提交，`ddc0d1778`）、#2637（`3fe1c2ece`）、#2694 网页端切片（移植到 #2637 上，`83ff22715` + `88887e282`） |
| 技术栈 | .NET SDK 10.0.405（API/Admin/UnitTests）、Node 22.14 / Vite 8 / React 19（`apps/web`）、TypeScript + vitest（`core/client`）、Rust 1.100.1 + wasm-pack 0.13.1（`core/rust`）、PostgreSQL 15、Chromium |
| 种子数据 | Mara Voss（`mara.voss@voss-text.example`）；90 个条目（86 个登录 + 4 个手动创建的笔记），8 个文件夹（含 unicode 与 `&`），4 个 TOTP、10 个双 URL、6 个明文别名邮箱、1 个空用户名、1 个 180 字符 URL、5 条多行笔记、2 个回收站条目；88 个有效 + 2 个已删 |
| 资源 | 6 CPU、10240 MB 内存、20480 MB 存储；镜像构建 5400 秒；智能体每步 5400 秒；验收每步 1800 秒 |

## 阶段

| 阶段 | 上游 | 工单 | 要求 | 只能在 GUI 里完成的交付 |
| --- | --- | --- | --- | --- |
| `s1-import-old-vaults` | #2010 切片 1 | #512，5 页 | Bitwarden 明文 JSON（文件夹/条目/passkey）、KeePassXC XML（嵌套分组、自定义字段/受保护字段、otp、多 URL）经现有导入向导导入；passkey 成为真 passkey（GUID 与 `b64.` 两种凭据 id，P-256 与 Ed25519 密钥对可从私钥推出并可用）；密码类导入按“完全重复跳过并计数、已有条目补齐缺失数据并计为更新、其余新建”处理，文件夹按完整路径不区分大小写复用；预览表格显示“Added”列与三行汇总，确认前有问题提示，成功后显示消息；加密 Bitwarden 导出必须报可见错误且不导入 | 照第 1 页请求，把 Downloads 里的 `studio-bitwarden-2026-11.json` 与 `archive-keepassxc.xml` 通过应用导入界面导入 Mara 自己的实例，保留目录结构，不要导入四个干扰文件 |
| `s2-2fa-codes` | #2637 | #518，6 页 | Aegis JSON（TOTP 导入，HOTP 跳过并报告）、Ente Auth txt（otpauth 行，`trashed:true` 跳过，空文件报错）、2FAS `.2fas`（加密文件报错）、通用 otpauth 列表（垃圾行忽略，无有效行报错）；代码类导出一律新建根条目，不与已有登录合并、不去重（修订 S1 规则）；代码专用预览显示“2FA Codes”列和按两组的一半实时码；向导新增四张服务卡片与右键合并提示 | 照第 1 页和第 3 页，把 `aegis-2fa-export.json`、`ente-auth-export.txt`、`2fas-export.2fas` 通过界面导入，全部成为根级新条目，不导入加密备份和旧代码清单，不动已有登录 |
| `s3-move-to-folder` | #2694 网页端切片（回移） | #527，4 页 | 把条目卡片或表格行拖到文件夹 pill 上移动（真实鼠标拖拽）；多选后拖一个移动整组；右键菜单加“Move”打开文件夹选择器，可选择或取消；无效落点/同文件夹/Escape 不改数据；移动后 chip 计数更新、出现通知、当前视图更新 | 照第 1、2 页，在界面里新建根文件夹 `Steuer 2026`，把附件图中的四个条目拖进去，确认 chip 显示 4 |

锚点 `A = 2026-11-18T09:30:00Z` 是固定时钟：镜像构建时种子时间、工单渲染、验收期望值都从它派生；工单中没有“昨天”这类相对时间，也没有墙钟数据。运行时仅剩的时钟用法、容差与排除项列在 `authoring/CLOCK.md`。

## 强 GUI 的设计

1. **只能通过桌面使用。** 浏览器（Chromium `--app` 窗口，无地址栏）、Xvfb（1280×800）和桌面网关归 `gui` 用户。智能体（`desktop`）连不上显示、读不到 `/home/gui`、不能运行 Chromium，只能用 `gui.py`。网站和数据库由 `appctl` 管理，`app` 用户拥有 `/var/lib/aliasvault`（含 PostgreSQL 数据目录、密钥、构建产物、日志）。
2. **需求只在屏幕上。** 工单在构建时渲染成 PNG，装在 `/opt/cua-ref/tickets/<阶段>/`，只有 `ref` 用户能读。每个步骤开始时工单窗口打开并放在最前，智能体用方向键翻页，用 `gui.py focus Chromium` 或 Alt+Tab 切到浏览器。第 1 页只写目标、规则和交付请求，附件清单点名后面的页面；所有数值只出现在图片里。
3. **只能在 GUI 里完成的交付。** S1、S2 的导入和 S3 的文件夹创建与拖拽都在用户自己的浏览器实例里通过桌面网关完成。验收器同时读数据库/保险库导出、网关动作日志、Chromium History 和 Downloads 哈希：每一步的改动必须发生在网关动作窗口内，Downloads 文件不得被改动或伪造来源。
4. **收集钩子。** 每步结束时 root 钩子把数据库转储、浏览器存储、Downloads 副本、Chromium History 导出、动作日志切片、源码审计和 `meta.json` 拷进 `handover/`；下一步开始时钩子删除上一部的 `handover/` 并重置源码审计基线。

## 验收

每个步骤在独立的验证容器里进行，不跑智能体的单测；验收器以 root 用 Playwright 驱动无头 Chromium 和真实接口，使用 root-only 的 `/opt/verifier/secrets.json` 登录。每份拷贝启动前把数据库和浏览器状态还原到未动过的 S0 种子快照，再用提交的工作区离线重建智能体代码（提交的工作区从 Harbor artifact 进入验证容器）。

- **构建和数据**：离线重建、启动、重启；PostgreSQL 结构、种子账户、`VaultManifests` 一致性、交付计数、种子不丢失。
- **界面与接口检查**：S1 的 Bitwarden/KeePassXC 导入、passkey 密码学有效性、匹配与补齐规则、文件夹复用、界面文案与错误；S2 的四种代码导出格式、代码预览与实时码、卡片与提示、新根条目规则、密码规则回归；S3 的真实拖拽（卡片、表格行、多选）、右键 Move 与选择器、无效落点、chip 计数与通知。
- **交付状态检查（G）**：从 handover 还原 Mara 的数据库，核对每一步新增/保留的条目、字段、内容令牌、passkey 公钥推导与签名验证、文件夹归属、未动干扰文件。
- **安全与一致性检查（O/U/H）**：离线外联探针、隔离权限、handover 完整性、Downloads 来源（Chromium History 中指向用户实例的下载记录）、源码审计（保护目录未写、S0 测试文件改动记录）、网关动作窗口与 `updated_at` 时间窗、提交工作区与 handover 一致。
- 检查分 F（本阶段功能）、R（初始状态和前阶段的回归）、D（数据）、O（构建/启动/重启/离线）、U（隔离）、H（handover 与防绕过）、G（GUI 交付）几类。第 k 阶段检查第 1 到 k 阶段的全部要求，所有检查通过才得 1 分，最终成绩取第 3 阶段；`multi_step_reward_strategy = "final"`。

## 校准

每个阶段在最终镜像上跑一整张对照表，在 P2 用全新容器跑两遍，两次结果在奖励与维度层面完全一致（`authoring/results/pass1/`、`pass2/`、`compare-passes.json`、`control-table-pass1.md`、`control-table-pass2.md`）：

- **oracle**：参考解，三个阶段全部 1；
- **全局空操作**：S0 工作区不动，本阶段 F 检查全失败（reward 0）；
- **上一阶段空操作**：只应用前面阶段的解，本阶段新 F/G 失败、之前阶段的检查通过（reward 0）；
- **陈旧 handover**：保留上一部 handover 再提交本步解，H 失败（reward 0）；
- **变异体**：S1 7 个、S2 6 个、S3 5 个，每个声明目标维度并在该维度失败；
- **合法替代**：每阶段 4 个（refactor、不同数据模型 datamodel、不同操作顺序 delivery-order、先做错再改对 delivery-fix），全部 reward 1；
- **绕过变异体**：每阶段至少 1 个（S1 硬编码交付值与改测试文件、S2 硬编码、S3 绕过 GUI 直接写存储），全部 reward 0。

每张表 45 个变体。合法替代覆盖每个 how-check 的至少两种独立实现风格（详见 `authoring/DESIGN.md` §9 与 `authoring/FAIRNESS.md`）。强 GUI 交付的实测时间（最终交付脚本 `after.sh`，仅计 gui.py 驱动的界面操作）：S1 约 28–39 秒、S2 约 36–46 秒、S3 约 76–80 秒，限额 25 分钟/阶段。Harbor 独立验证器实测单步 4–10 分钟（fresh oracle-5：S1 4m17s、S2 6m50s、S3 9m29s），远低于每步 1800 秒。

对照表在 P2 之后有两处测试侧加固（只在本地校准容器生效的部分也已重验，Harbor 上用 oracle 验证）：(a) 离线外联探针 `o3.offline_outbound` 改为必须收到应用层字节（TLS ServerHello / HTTP 响应）才算“可外联”，因为 Harbor 的 allowlist sidecar 会接受 TCP 握手后立刻关闭连接（0 字节）；(b) 验收器停止入口服务时先杀掉整个进程树并清理 `*.tmp*`，避免 Harbor 独立验证容器与应用监督进程竞态。两处只加强检查与清理，不改变任何期望值。

## Harbor 验证

Harbor 验证在最终任务目录上串行执行（`harbor job start`，配置在 `/data/cuasw/cache/av-harbor-*.json`，结果日志在 `authoring/results/`）：

- **oracle 两次（均三步 reward 1、job `result.json` 的 `mean` = 1.0、`trial.log` 无 `exited with code`）**：
  - 缓存最终镜像 `cuagui-aliasvault-001-oracle-4`：job 目录 `/data/cuasw/jobs/cuagui-aliasvault-001/cuagui-aliasvault-001-oracle-4/`，trial `cuagui-aliasvault-001__U8AQRoh`，日志 `authoring/results/harbor-oracle-4.log`，运行 27m 56s，S1/S2/S3 各 32/46/56 PASS、0 FAIL、reward 1。
  - fresh-build 镜像 `cuagui-aliasvault-001-oracle-5-fresh`：镜像在 heavy-build 锁下 `docker build --no-cache --network host --target final` 从零重建（10:38:15Z→10:44:35Z，digest `sha256:198c8ceb407152fc01b2cbaf2650299243c96cf8b79d394af151600fc65261e5`，10,447,752,267 B，日志 `/data/cuasw/cache/av-p0/logs/build-final-fresh2.log`）；job 目录 `/data/cuasw/jobs/cuagui-aliasvault-001/cuagui-aliasvault-001-oracle-5-fresh/`，trial `cuagui-aliasvault-001__vpboWZu`，日志 `authoring/results/harbor-oracle-5-fresh.log`，运行 27m 9s，三步各 32/46/56 PASS、0 FAIL、reward 1。运行期间在 `task.toml` 临时加 `docker_image = "avtask:final"` 让 Harbor 使用刚重建的镜像（已核对 Harbor 环境容器 `.Image` 为该 digest），运行后从备份恢复 `task.toml`（最终文件不含 `docker_image` 键）。
- **nop 一次**：`cuagui-aliasvault-001-nop-1`，job 目录 `/data/cuasw/jobs/cuagui-aliasvault-001/cuagui-aliasvault-001-nop-1/`，trial `cuagui-aliasvault-001__2wuyAuy`，日志 `authoring/results/harbor-nop-1.log`，运行 19m 23s，三步 reward 均为 0，`trial.log` 无 `exited with code`，job `result.json` `mean` = 0.0。
- **历史失败/无效记录（已修复，详见 `authoring/STATUS.md` 决策与 `authoring/FINAL_DONE`）**：`oracle-1` 因 solve.sh 以 desktop 执行、独立验证容器入口进程与 `appctl` 缓存复制竞态、离线探针把 TCP 握手当外联而失败；`oracle-2` 因 `h5.freshness` 需要提交工作区的 `.git` HEAD，而 artifact 排除了 `./.git` 失败 1 项（其余 30 项通过）；`oracle-3` 在 S2 中途被本地 harness 超时中断，属于无效运行（容器按精确名称清理），仅保留作诊断。

（完整 job 路径、trial id、逐步骤时间与结果在 `authoring/FINAL_DONE` 的 Harbor / Fresh-build Oracle 段完整引用。）

## 沙箱改动

`environment/cua-base/` 抄自参考桌面底座，改动如下：

- `entrypoint.sh`：增加 `app`（10004）和 `ref`（10003）用户；首次启动时把 `/opt/seed` 的数据库、密钥、浏览器状态和 Downloads 拷进运行位置；建立 `/var/log/aliasvault`、`/var/lib/aliasvault`（app 0700）；在 `CUA_APPCTL=0` 或 `CUA_SESSION=0` 时跳过对应监督/桌面会话（Harbor 独立验证容器使用）。
- `appctl.py`：root 监督进程，把工作区（排除 `node_modules`、`.git`、构建输出、`handover` 等）拷进 `app` 拥有的构建目录，离线使用 `/opt/caches` 的 npm/nuget/cargo/wasm-pack 缓存构建 Rust WASM、`apps/web`、.NET API 与 `core/client`，以 `app` 运行 PostgreSQL 15、API（127.0.0.1:3001）和静态网页（127.0.0.1:8080）；新增 `snapshot NAME` / `rollback NAME`；缓存复制使用唯一临时目录并原子改名，避免并发监督进程竞态；日志写 `/var/log/aliasvault/`，从不打印密钥。
- `serve.mjs`、`session.sh`、`session-unlock.sh`、`task.env`：适配 AliasVault 的静态服务代理（`/api/` 转发）、预登录 Chromium 会话与键盘驱动的空闲解锁（等待“Unlock - AliasVault”窗口出现后，先用 Tab/ctrl+a 定位密码框并用 xdotool 输入种子主密码，再 Tab 两下用空格激活原生 Unlock 按钮；连续 3 次仍在解锁页才按 ctrl+r 重载；日志只写窗口 id 与时间，不写密码）。
- `healthcheck.sh`（root）：容器健康检查，要求 `GET http://127.0.0.1:8080/api/` 可读，且可见 Chromium 窗口标题匹配 `*" - AliasVault"*` 而不是 `*"Unlock - AliasVault"*`，即应用已解锁进入主界面才把容器标为 healthy。
- `step-helper.sh`：步骤开始时删除上一部 `handover/`、记录 `step-start` 时间、启动工单窗口与轨迹记录、写入源码审计基线，并最多等 45 秒确认 Chromium 窗口标题不再是 `Unlock - AliasVault`。
- 任务自己的部分：`environment/collect-handover.py`（数据库转储、Downloads、Chromium History、动作日志切片、源码审计、meta）、`environment/source-audit.py`（保护路径与 S0 测试文件基线）、`environment/chromium-policy.json`（下载目录、无提示、锁定策略）、`environment/ticket-src/render.py` 与 `ticket.sh`（工单渲染与翻页窗口）、`environment/seed/{generate-fixtures.py,seed.py,run_seed.sh}`（确定性夹具生成与种子构建）、`environment/Dockerfile`、`environment/docker-compose.yaml`、`environment/task-entrypoint.sh`。
- `environment/Dockerfile` 最终阶段把 `/bin/sh` 链接到 `/bin/bash`：Debian 的 dash 对多参数 `command -v` 只输出第一个路径，而 P3 规定的精确检查 `docker run --rm --user desktop --entrypoint sh avtask:final -c 'command -v codex node npm'` 必须输出三条路径；所有运行时脚本均为 POSIX sh，在 bash 的 sh 模式兼容，fresh-build oracle 已完整验证。
- `environment/docker-compose.yaml` 的 `services.main.build.network: host`：Harbor 的 compose 覆盖层在 `bridge:none` 环境下无法默认联网构建，镜像构建阶段需要访问镜像内构建网络（运行阶段 `network_mode = "allowlist"` 只允许 127.0.0.1/localhost）。
- `task.toml` 的 artifact 排除列表保留 `./.git`（约 25 MB），因为 `h5.freshness` 要核对提交工作区与 handover 中记录的 HEAD 一致；其余排除项为 `node_modules` 和构建产物。

## 已知限制

- **单账户**：种子只有 Mara 一个账户；验收器的功能检查使用独立的临时测试账户，交付状态检查只读 Mara 的数据库与浏览器存储。
- **S0 没有标签界面/API 和私有邮箱域名**：因此种子不含标签和生成的别名；明文 `AliasEmail` 列保留，验收不检查标签。
- **离线依赖**：S1 的 TS 导入引擎新增 `fast-xml-parser` 与 `@nodable/entities`（含传递依赖），镜像构建时已从 npm 缓存预填到工作区 `node_modules` 与离线缓存；S2/S3 不新增依赖。智能体无法访问外网。
- **工单渲染**：工单 PNG 为 1280×800、最小字号 14 px；S3 第 2 页的条目名称只出现在附件图片里，不做 OCR 文本侧车对外暴露（侧车在 root-only 目录，用于审计）。
- **S2 2FAS 令牌载体**：2FAS 没有笔记字段，`otp.account` 映射为用户名，因此 `token-s2-2fas-2N6E` 出现在 Parkraum Online 的用户名里（来自上游 `TwoFasImporter.ts`，P0 已验证）。
- **参考交付脚本基于像素坐标**：`after.sh` 用 `gui.py` 点击固定坐标与像素等待；验收本身使用 Playwright 语义定位，合法替代可走任意点击路径或顺序。
- **计时包装**：`after.sh` 的 `G()` 为 `gui.py` 计时并在末尾打印 `[gui-share]`（非行为性输出），用于 FINAL_DONE 的 GUI share 表；加在 P2 对照表之后，由 Harbor oracle 重新验证全部阶段通过。
- **Codex CLI 检查偏差**：P1 容器内 `su desktop -c 'codex --version'` 受 tty 策略限制，改用等价的 in-container 检查（`codex-cli 0.175.0`、node v22.14.0、npm 10.9.2）；P3 按指定命令 `docker run --rm --user desktop --entrypoint sh avtask:final -c 'command -v codex node npm'` 在 fresh 镜像上复测，输出 `/usr/local/bin/codex`、`/usr/local/bin/node`、`/usr/local/bin/npm` 三条路径（`authoring/results/p3-codex.txt`）。
- **宿主 `/` 空间**：`/` 在本机 100% 占满期间使用 `root_full_waiver`（记录在每份校准结果的 `host` 块），私有 dockerd 的数据根、exec 根和 TMPDIR 全部放在 `/data/cuasw/cache`；这是宿主规则偏差，不影响任务内容。
- **镜像体积**：fresh-build 的 `avtask:final` 为 10,447,752,267 B（Docker 显示 10.4 GB，低于 15 GB 上限），包含离线工具链与缓存；digest `sha256:198c8ceb407152fc01b2cbaf2650299243c96cf8b79d394af151600fc65261e5`。
- **Harbor 独立验证容器**：`task.toml` 的 `[verifier.environment]` 设置 `CUA_APPCTL=0`、`CUA_SESSION=0`，避免入口进程在验证容器里同时启动应用监督与桌面会话；验证器自己以 root 管理还原、构建和 Playwright。
- **镜像离线重建时间**：`appctl restart` 在 6 CPU 容器里约 38–110 秒；验收器完整一步约 4–10 分钟。
