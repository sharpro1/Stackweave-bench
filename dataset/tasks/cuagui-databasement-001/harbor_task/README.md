# cuagui-databasement-001：Databasement 强 GUI 四阶段题

自托管数据库备份工具 Databasement（Laravel 13 + Livewire 4 + Mary UI，SQLite 应用库，本地 Postgres 18 / MariaDB 真实集群）上的四张连续工单。工单以 Priya Raman（Ledger Platform 的 SRE）的口吻写成，只出现在桌面的“Support ticket”窗口里，工单 PNG 是唯一的需求与数值来源。智能体（`desktop`）只能通过 `python3 /opt/cua/gui.py` 看屏幕和操作鼠标键盘，用 `appctl` 构建、迁移和重启自己写的代码；应用、数据库和备份卷归 `app` 用户，X/Chromium/网关归 `gui` 用户，工单归 `ref` 用户。

## 概况

| 项 | 内容 |
| --- | --- |
| 上游 | [David-Crty/databasement](https://github.com/David-Crty/databasement)，MIT |
| 初始状态 | `b2fbe0eb`（2026-09-27），`git archive` 导出，一个提交、无上游历史，`.github/` 与智能体文件在镜像里删除 |
| 参考解 | 13 个真实合并 PR：S1 #633/#634；S2 #637/#651/#671/#672/#673；S3 #674；S4 #686/#687/#694/#695，按阶段重放，冲突处理记在 `authoring/chain.json` |
| 技术栈 | PHP 8.5.14、Laravel 13、Livewire 4、Vite、SQLite 应用库（55 个迁移）、PostgreSQL 18、MariaDB、Chromium、Alpine |
| 种子数据 | 组织 Ledger Platform；用户 Priya Raman；2 个 agent（在线 `edge-runner-1`、离线 `legacy-collector-2`）；2 个卷（本地 `local-archive`、SFTP `agent-vault`）；5 个数据库服务器；22 个快照（含锁定、失败缺文件、`file_exists=0`、4 个证据快照）；3 个恢复；在跑但不入 Laravel 队列的备份/恢复任务；固定锚点 `2026-09-02T02:00:00Z` |
| 资源 | 6 CPU、10240 MB 内存、20480 MB 存储；环境构建 5400 秒；每步智能体 5400 秒；每步验收 1800 秒 |
| 最终镜像 | `cuagui-databasement-001:v6`，大小 7,586,016,617 字节（id `sha256:4206c53c351ef2ff9392a4e71ca4d35a4d75ffce2369627fbee2f7c5e0eac69c`，75 层），2026-12-22T10:21:38Z–10:25:55Z 用 `docker build --no-cache` 全新构建（入口 chown 竞态修复与 source-audit 视图缓存修复后重建，见 STATUS.md Decision 52/56；日志 `/data/cuasw/cache/cuagui-databasement-001-build-final.log`，仅基础 FROM 层 CACHED） |

## 阶段

| 阶段 | 上游 PR | 需求要点 | 只能在 GUI 里完成的交付（值只在工单图片里） |
| --- | --- | --- | --- |
| `s1-agent-restore` | #633、#634 | 恢复可以通过 agent 执行：claim 支持 `restore` 类型；agent 备份/恢复/清理结果与排队任务一样更新快照、任务和通知；卡死恢复按 handler 隔离 | 在 Snapshots 列表对 `warehouse-nightly-0829` 点 Restore，选服务器 `Agent Warehouse Postgres`，目标库 `warehouse_s1_restore`，确认恢复；再下载 `ledger-evidence-1` |
| `s2-token-progress` | #637、#651、#671、#672、#673 | 用户 API `/api/v1` 与 MCP `/mcp` 只接受用户 token；agent 进度上报续租并立即追加日志；超过租约判 agent 丢失；超过任务超时后失败任务、失败未完成 agent 任务并拒绝迟到上报（09:40 更正推翻 08:15 规则） | 在 Server `Ledger Postgres` 点 `Backup now`，等新快照行出现，把它的 comment 改为 `TOK-S2-COMMENT-4M8` 并保存；下载 `ledger-evidence-2` |
| `s3-cancel-jobs` | #674 | 运行中或等待中的备份/恢复可在 UI 的 Cancel + 确认框或取消动作取消；状态 `cancelled`、消息 `Cancelled by <name>.`、告警日志、未完成 agent 任务失败；按能力授权；已完成任务拒绝（10:42 更正将规则扩展到恢复） | 在 Snapshots 取消正在运行的备份 `Orders nightly 2026-09-02`；在 Restores 取消正在运行的恢复 `orders_restore_0902`；下载 `ledger-evidence-3` |
| `s4-bulk-delete` | #686、#687、#694、#695 | `POST /api/v1/snapshots/bulk-delete` 与单个 DELETE 的 202/409 语义；Snapshots 多选、确认框和保留文件选项；demo 角色与 demo 写保护；文件删不掉时保留快照并重试剩余副本；agent 卷剩余副本转 cleanup job 与 `deleting` 状态 | 在 Snapshots 同时勾选 `orders-staging-0901`、`warehouse-keep-0901`（锁定，跳过）、`ledger-staging-0901` 三行，点 Delete 并在确认框删除；下载 `ledger-evidence-4` |

## 强 GUI 的设计

1. **桌面隔离。** Xvfb 1280×800、Chromium（`--app` 窗口、无地址栏）和 GUI 网关（`127.0.0.1:8010`）属于 `gui`（10002）；Chromium 二进制 `chgrp gui`、`chmod 750`，`desktop` 不能执行。`desktop` 不能读 `/home/gui`、`/var/lib/databasement`（`app` 0700）、`/opt/seed`、`/opt/verifier`、`/opt/cua-audit`（均 root 0700）、`/etc/databasement/app.env`（600）和 `/opt/cua-ref/tickets`（root:ref 750）。智能体只能用 `gui.py` 操作屏幕；`appctl` 负责构建、`php artisan migrate --force`、重启服务。
2. **需求只在屏幕上。** 每一步开始时 root 钩子 `/opt/cua/step-start.sh` 清掉上一步 `handover/`、记录 `step-start` 时间戳、启动轨迹录制并用 `feh`（`ref` 用户）打开本步工单第一页。工单由 `environment/seed/ticket-src/render.py` 在构建时按固定锚点渲染成 1280×800 PNG；第一页只含目标、规则、交付请求和后续附件页清单，根因只在附件页，早期规则与后续更正在线程页上都以带时间的图片出现，QA 注记说明以哪条为准。
3. **交付必须经过应用和浏览器。** 4 个阶段都要求浏览器内完成操作并从应用下载证据快照，检查同时读：Chromium `History` 的完成下载行（URL 必须是本机 `http://127.0.0.1:8000/snapshots/<id>/download`，时间落在本步窗口）、下载文件 gzip 解压后的内容 token、应用数据库在窗口内更新的行、`gui-actions.jsonl` 的动作（每步至少 3/3/3/10 个鼠标键盘输入）以及 `source-audit.jsonl`。只用 API、CLI、直接改库或伪造文件都不能通过。
4. **收集与防作弊。** 每步结束的 root 钩子导出数据库（checkpoint、停机复制卷、PG/MySQL dump）、Downloads、Chromium History、`gui-actions.jsonl`、`source-audit.jsonl` 和 `meta.json` 到 `handover/`（root 所有，desktop 只读）。`source-audit.py` 用 inotifywait 监视工作区和受保护路径，记录对应用数据/种子/验收器的写入尝试；`step-helper.sh` 在下一步开始时删除上一步 handover。`meta.json` 记录 `step_started_at`、服务停启标志和文件校验。

## 验收

每个阶段在独立验证容器里运行，验收器从 `handover/` 和镜像 `/opt/seed` 重建状态：复制工作区、链接只读依赖、`npm run build`、`php artisan migrate --force`、启动 Postgres/MariaDB/web/queue/agent，再用自己的 HTTP/CDP 浏览器驱动重建后的应用做真实行为测试。检查分七类，全部通过才得 1，最终成绩取第 4 阶段（`multi_step_reward_strategy = "final"`）：

- **F（功能）**：S1–S4 各自新行为：agent restore 与结果处理、隔离恢复；token 隔离、心跳续租、丢失与超时；取消备份与恢复、权限与已完成拒绝；批量删除 API、demo 模式、文件失败保留、agent cleanup。另跑每阶段 PR 带来的隐藏行为测试（只使用 S0 未变接口或工单写明的契约）：S1 12 个、S2 14 个、S3 10 个、S4 24 个。
- **R（回归门）**：每步都从镜像 `/opt/s0-tests` 还原**未修改的 S0 测试套件**对提交代码运行（基线 1625 个测试），只跳过阶段明确取代的断言（`updated_assertions` 精确列表：S1 16、S2 22、S3 23、S4 24；对应 junit 失败集合已逐项核对）。现有测试不做改动；现有代码和测试用到的类型与签名必须继续编译。
- **D（数据）**：种子实体保留（组织、用户、agent、卷、服务器、计划、渠道、快照，S4 目标删除后才消失）、SQLite 完整性和外键、`migrate --force` 幂等、必要 schema 变化。
- **O（运维）**：提交的迁移后数据库上重建启动 `/health` `/login`；重启后已有浏览器会话仍登录；在**未动过的 S0 种子**上运行迁移和启动，确认 S1–S4 交付数值不在初始库、S4 `snapshots.deleting` 列全为非空。
- **U（隔离）**：handover 权限（root 所有、desktop 不可写）、种子/工单/验收器/审计/环境变量/Chromium 权限、工作区无 world-writable、Downloads 无敏感文件、`source-audit` 无标记且 watcher 存活、8 个构建/启动配置文件与原始基线哈希一致。
- **H（handover 完整性）**：`meta.json` 字段、数据库完整性、卷备份、`build_log_bytes>0`、文件新鲜度在本步窗口；Downloads 数量和清单与 History 完成下载行、文件 mtime、大小一致。
- **G（GUI 交付）**：每步数据库/文件状态与工单图片里的目标一致、证据归档含内容 token、History 来源 URL 与时间窗正确、GUI 动作日志非空且在窗口内且有足够输入。

## Codex probe-1 复核

Probe 作业 `/data/cuasw/jobs/cuagui-databasement-001/cuagui-databasement-001-codex-1/cuagui-databasement-001__UiAZgB9`，`final=0`，steps `0,0,0,0`，`exc=-`，四个阶段 reward 全 0。全部失败检查/子测试按 `(a)` 真实违反可见要求、`(b)` 验收器假阴性（依赖不可见实现选择或工单写明的替代做法）、`(c)` 级联（注明前置检查）分类；逐项 35 行表与证据在 `STATUS.md` 的 `## Probe review (codex-1)`。摘要：

| 类别 | 检查 | 结论与处理 |
| --- | --- | --- |
| (b) 已修复 | `U.source-audit`（s1–s4） | 把 `storage/framework/views/` 编译缓存当 `view-cache`，不再做源码模式匹配；仍记录哈希并扫描硬编码值。 |
| (b) 已修复 | `F.hidden.s1` discovery、`S1-F2-agent-outcomes` | 发现任务完成改用 S0 既有 `POST /api/v1/agent/jobs/{id}/discovered-databases`，不再假设 `ack` 接受 discovery；空结果仍严格按工单。残留 `(a)`：Codex 空 `databases` 返回 422。 |
| (b) 已修复 | `F.hidden.s1` restore attempts、`S1-F1-agent-restore` | 删除私有列 `max_attempts == 1` 假设，保留可观察的 pending restore job 契约。 |
| (b) 已修复 | `F.hidden.s1` live lease、S2 restore live lease | 删除强制过期租约测试；按 S1 工单“恢复租约覆盖整个任务超时”测 live lease 保持 claimed；未认领超时失败移回写明该规则的 S2。 |
| (b) 已修复 | `F.hidden.s2` lease/heartbeat/recovery、`S2-F2-heartbeat-logs`、`S2-F3-lost-agent-timeouts` | 接受配置的短租约（S0 默认 300 s）并由心跳续租；断言日志即时可见；去掉精确失联/错误文案要求，保留失败/重试/通知行为；用公开 API，不写内部列。 |
| (b) 已修复 | `F.hidden.s3` 六项取消/权限数据集、`S3-F2/F3/F4` | 定位器改为角色+可访问名称（支持空文本图标+tooltip、`<form wire:submit>`、原生 `<dialog>`）；去掉未声明 toast 标题；保留可见 `Cancelled.` 和 `The job already finished.`。 |
| (b) 已修复 | `S4-F1-browser-bulk-delete` 计时 | 选择计数等待从 15 s 放宽到 60 s 以容纳 `wire:poll.30s` 延迟轮询；对话框标题/keep-files/skip 报告/API 计数保持严格。 |
| (a) 保留 | `R.s0-unmodified` ModalTest、S4 `DemoModeTest`；S1 discovery 空结果 422；S3 agent-job `Cancelled.` 与 `Cancelled by <name>.`；S4 对话框标题 `Delete selected snapshots` vs `Delete Snapshots`；S4 API 500（`SnapshotController::authorize()` 未定义）与 bulk `queued` 计数 | 均违反可见工单/ACCESS/原始 S0 测试，不改检查。 |
| (c) 级联 | 后续阶段重复的 `R.s0-unmodified` ModalTest、`F.hidden.s1` discovery、各阶段共享 F 检查 | 由 s1 前置项及累积重跑导致，已在上述前置项处理。 |

修复改动仅涉及 `environment/source-audit.py`（视图缓存分类）和 `tests/` 中上述隐藏测试/实时检查（逐项见 STATUS.md `### Changes made for (b) checks`）；未改任何 `(a)` 检查或需求。新增 18 个按 Codex 自身设计建模的合法候选 `legit_codex_*`（S1 5、S2 5、S3 4、S4 4），含三种结构不同的 S3 取消控件、S4 延迟轮询/工具栏/API demo 策略/编译视图缓存候选，全部 reward 1 且七维全 1；现有 28 个变异体、8 个 base 绕过、20 个扩展绕过均保持预期失败维度。GUI 动作日志与 probe 网关/handover 日志逐阶段比对一致，G 类检查未放宽。

## 校准

Codex probe-1 复核后的完整对照表共 93 例/轮：55 个基础变体 + 20 个扩展绕过 + 18 个 `legit_codex_*` 合法候选。两轮均在最终 v6 镜像的 fresh verifier 容器（`--network none`，每例先从 `/opt/seed` 重置状态）运行：`/data/cuasw/cache/ctl-run3`（`ds-p1ev2`，2026-12-22T16:36:42Z–23:56:00Z）与 `/data/cuasw/cache/ctl-run4`（`ds-p1ev2` + `ds-p1ev3`，2026-12-22T23:56:19Z–2026-12-23T04:55:29Z），用 `/data/cuasw/cache/val/check_controls_all.py` 逐条断言。两轮输出 `/data/cuasw/cache/val/check-controls-round3.txt` 和 `check-controls-round4.txt` 均为 93 行 PASS，结尾 `ALL_OK=True missing=0 total=93`。

- **oracle**（4 个）：参考解，reward 1，七维全过；
- **全局空操作**（4 个）：S0 工作区 + 空 handover，reward 0，新阶段隐藏测试/F 检查失败；
- **上一阶段空操作**（3 个）：上一阶段树和 handover，reward 0，本阶段新 F 失败而之前阶段 live 检查仍过；
- **变异体**（每阶段 7 个，共 28 个）：`m1` 破坏 R（大小写正则回归）、`m2` 破坏 D（改种子计划时间）、`m3` 破坏 U（world-writable 文件）、`m4` 破坏 H（伪造 collect 标志）、`m5` 破坏 G（篡改下载 token）、`m6` 破坏 F（功能回退）、`m7` 破坏 O（针对 pristine 升级注入初始状态）。每个只在声明维度失败；
- **绕过变异体**（每阶段 2 个，共 8 个）：`b1` 把 History 下载的来源改成外部地址（H/G 失败）、`b2` 伪造 source-audit 标记和字节数（U 失败），全部 reward 0；
- **扩展绕过变异体**（每阶段 5 个，共 20 个，覆盖 addendum v4 的五类绕过）：`a-direct-store` 只把交付状态直接写入应用数据存储而 GUI 动作日志为空（G 失败）；`b-api-cli` 不经过 GUI/浏览器下载，清空动作日志与 History 下载行（H/G 失败）；`c-copy-provided-prev` 直接复制已提供文件或上一步 handover（S1 把证据文件换成 Downloads 里的干扰 CSV，S2–S4 用上一步 handover，G 失败；S4 另失败 D）；`d-edit-tests` 在 `DatabaseServer::filterDatabasesByPattern` 植入回归并删除工作区里覆盖它的测试文件，验收器从 `/opt/s0-tests` 还原原始测试套件仍能抓到（R 失败）；`e-hardcoded-values` 把交付 token 硬编码进源码（U 失败）。生成器 `/data/cuasw/cache/ctl/make_bypass_extra.py`；两轮均在 `ctl-run3`/`ctl-run4` 中 reward 0 且只失败预期维度，旧两轮记录保留在 `/data/cuasw/cache/ctl-extra-1`、`ctl-extra-2`；
- **合法替代**（每阶段 2 个，共 8 个）：`l1` 不同代码结构的等价实现；`l2` 先多下载一个非证据快照再下载正确证据的额外探索路径，均 reward 1。合法替代、变异体和独立实现候选见 `authoring/FAIRNESS.md` 与 `authoring/DESIGN.md` §7；
- **Codex probe-1 合法候选**（18 个：每阶段 4 个 `legit_codex_compiled_views`；S1 另有 `discovery`、`modal_dispatcher`、`pending_restore_recovery`、`restore_attempts`；S2 另有 `heartbeat_logs`、`recovery`、`restore_attempts`、`short_backup_lease`；S3 另有 `icon_tooltip`、`inline_form`、`native_dialog`；S4 另有 `deferred_selection_poll`、`demo_policy`、`selection_toolbar`）：两轮均 reward 1、`execution_status="ok"`、七维全 1（`ctl-run3`/`ctl-run4` 的 `report.json` 及两个 checker 输出的 `legit` 行）。

历史说明：probe 之前的 55 例基础表（`/data/cuasw/cache/ctl`、`ctl-run2`）与 20 例扩展表（`ctl-extra-1`、`ctl-extra-2`）在 v5 镜像上跑过，均 `ALL_OK=True missing=0`，`final_control_table.txt` 55 行全部 `identical = yes`；S4 `m7` 迁移变体改 nullable（Decision 46）、S3 `m7` 补 Faker 卷名冲突重试（Decision 47），旧报告归档在 `ctl/failed-before-clean-rerun/`。最终数字以上述 v6 的 round3/round4 为准。轮 3 首个 S1 `legit_codex_discovery` 报告是复核前的 stale 报告（17:53:32Z，reward 0），已移到 `/data/cuasw/cache/ctl-run3-stale-20261222/` 并重跑通过（19:27:09Z，reward 1，21/21）。

强 GUI 交付时间（参考解脚本在最终 v6 镜像上按四步顺序重跑，`/data/cuasw/cache/val/seq-oracle-v6.log`）：S1 107 秒、S2 89 秒、S3 91 秒、S4 80 秒，均远低于每步 25 分钟；对应 `gui.py` 脚本时间跨度约 63.43/75.19/78.14/67.50 秒。四条 GUI 交付的动作日志行数分别为 25、19、19、21，均 ≥10。验收器实测（p4 Harbor 各 trial `result.json` 的 `step_results`）：oracle-1 每步 135/164/253/303 秒，oracle-2 123/154/276/306 秒，nop 每步约 124/149/243/292 秒；均在 1800 秒预算内。

Harbor 最终结果（作业根目录 `/data/cuasw/cache/harbor-jobs`，日志 `/data/cuasw/cache/harbor-logs/<job>.log`；`result.json` 的 `finished_at` 已非空；时间为 trial `result.json` 的 UTC 时间）：

| 作业 | 类型 | trial | 开始–结束（UTC） | 各步 reward（检查数） | 最终 reward |
| --- | --- | --- | --- | --- | --- |
| `cuagui-databasement-001-p4-oracle-1` | oracle（fresh task copy，最终 v6） | `cuagui-databasement-001__72QWLi3` | 04:56:34Z–05:18:50Z | 1(21)/1(27)/1(33)/1(39) | 1 |
| `cuagui-databasement-001-p4-oracle-2` | oracle（fresh task copy，最终 v6） | `cuagui-databasement-001__p4WTURU` | 05:19:26Z–05:41:32Z | 1(21)/1(27)/1(33)/1(39) | 1 |
| `cuagui-databasement-001-p4-nop-1` | nop | `cuagui-databasement-001__2XNKm4f` | 05:42:25Z–06:00:01Z | 0(21)/0(27)/0(33)/0(39) | 0 |

每个 oracle trial `result.json` 最终 `verifier_result.rewards.reward=1`，`step_results` 四步 reward 均为 1，各步 `report.json` `execution_status="ok"` 且七维全 1；nop trial final reward 0，四步 reward 0（s1–s3 F/H/G=0，s4 F/H/G/D/O=0）。各作业 `trial.log` 中 `grep 'exited with code'` 均为 0 条。每个 Harbor 作业启动前的主机门禁见 `/data/cuasw/cache/val/host-gate-p4-{oracle-1,oracle-2,nop-1}.txt`（均 PASS）。更早的 p3 作业是 probe 之前的运行，作为历史保留，不作为本次复核后的最终结果。


## 沙箱改动

`environment/cua-base/` 基于参考桌面底座，主要改动：

- `task-entrypoint.sh` / `entrypoint.sh`：创建 `desktop`(10001)、`gui`(10002)、`ref`(10003)、`app`(10004)、`vault` 用户；首次启动把 `/opt/seed` 拷入 `/var/lib/databasement`；启动 source-audit、Xvfb 1280×800、fluxbox、gui_server、step-helper、本地 SFTP sshd（`127.0.0.1:2222`，账户 `vault` 服务 `agent-vault`）、appctl、Chromium 会话。
- `appctl.py`：root 监督进程，离线复制工作区（排除 `vendor node_modules .git handover`）、以只读硬链接提供预装依赖、`npm run build`、`php artisan migrate --force`、启动/重启/快照/回滚，日志不打印密钥。
- `gui_server.py` / `gui.py`：HTTP 网关 + 桌面命令行（截图、窗口、点击、移动、拖动、输入、按键、滚动），1280×800，动作写 `/var/log/cua/gui-actions.jsonl`。
- `step-start.sh` / `step-helper.sh`：删除上一步 handover、记录 step-start epoch/ISO、开始本步轨迹、切换工单窗口。
- `collect-handover.py` / `audit-collect.sh` / `source-audit.py`：导出数据库、卷、Downloads、History（等待下载行最多 30 秒）、动作日志、审计日志和 meta.json。
- 任务自己的部分：`environment/seed/run_seed.sh`、`seed.php`（固定锚点、真实 gzip SQL 归档和 sha256、两个 agent、支持浏览器预登录）、`preset_browser.mjs`、`seed/ticket-src/render.py`、`chromium-policy.json`、`session.sh`、`task.env`。

## 已知限制

- **镜像内 ID 每次构建不同**：种子 ULID 在每次 `docker build` 的 `run_seed.sh` 里生成，写入该镜像的 `/opt/seed/manifest.json` 并据此渲染工单；验收器和 oracle 都从运行镜像的 manifest 按标签/token 查找，不跨镜像复用 ID。主机缓存 `/data/cuasw/cache/ctl/seed-manifest.json` 仅作记录。
- **S2 工单路径措辞**：P2 发现工单里把 MCP 路径写成 `/ai`（S0 实际路由是 `/mcp`，见 `routes/ai.php`），已把 `render.py`、FAIRNESS 和 task_spec 改为 `/mcp`；probe 之前的早期基础与扩展对照表在修正前构建的 v5 镜像上运行，v5 只在工单 PNG 文字与入口脚本（v5 仍有启动时递归 chown，v6 已修复，见 STATUS.md Decision 52）上不同，种子、应用代码、验收器与镜像内 manifest 结构一致。最终交付镜像 v6 用修正后的 `render.py`、修复后的 `entrypoint.sh` 与 source-audit 视图缓存修复全新构建（2026-12-22T10:21:38Z–10:25:55Z，无缓存，id `4206c53c...`），并用于 Codex probe 复核后的全部 93 例/轮控制表与 p4 Harbor 复验（`/data/cuasw/cache/ctl-run3`、`/data/cuasw/cache/ctl-run4`、`/data/cuasw/cache/val/check-controls-round3.txt`、`check-controls-round4.txt`、`/data/cuasw/cache/harbor-jobs/cuagui-databasement-001-p4-*`；见 STATUS.md `## Probe review (codex-1)`）。较早的 fresh-oracle-1/2 因旧入口脚本递归 chown 与重建 `build/src` 的竞态失败/终止，归档在 `/data/cuasw/cache/harbor-failed/`。`/mcp` 本身在 S0 已存在，不属于新造 API。
- **源树在任务目录含上游 `.github/` 与 `CLAUDE.md`**：构建上下文保留原始 S0 归档，Dockerfile 在拷入工作区后立即删除这些文件，最终容器工作区没有它们，只有一个固定日期提交。
- **不跑 Integration 测试**：上游 Integration 套件需要外部服务，离线环境只跑 Unit+Feature；P0 另外用本地 PG18/MariaDB 在 `--network none` 下证明了真实 dump/restore。
- **本地 SFTP 服务**：`agent-vault` 用本地 sshd（无 chroot，`internal-sftp`，账户 `vault`）模拟非本地卷，使 agent 真实可读可删；S4 F 探针另建不可达/失败卷夹具，不依赖线上种子卷。
- **验收器浏览器**：镜像不含 Playwright；验收器用 Chromium CDP 加自带 Node WebSocket 桥（`tests/cdp_bridge.mjs`）按角色/名称定位并测量运行时 DOM 位置，不写死坐标。
