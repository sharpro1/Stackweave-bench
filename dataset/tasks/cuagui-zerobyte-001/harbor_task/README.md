# cuagui-zerobyte-001：Zerobyte 强 GUI 四阶段题

自托管备份工具 Zerobyte 上的四张连续工单，前端、后端、SQLite 数据库和 restic 仓库都在任务容器里。工单以 Priya Raman（Cedar & Co. 建筑工作室的办公室经理）的口吻写成，只出现在桌面的“Support ticket”窗口里，工单图片是唯一的需求来源。智能体（`desktop`）只能通过 `python3 /opt/cua/gui.py` 截图和操作鼠标键盘，用 `appctl` 部署自己写的代码；网站、数据库和仓库归 `app` 用户，显示与浏览器归 `gui` 用户，工单归 `ref` 用户。

## 概况

| 项 | 内容 |
| --- | --- |
| 上游 | [nicotsx/zerobyte](https://github.com/nicotsx/zerobyte)，AGPL-3.0 |
| 初始状态 | `3b3122d4`（上游 #541 加提前并入的 #545 shortId 重构），`git archive` 导出，一个提交，没有历史 |
| 参考解 | 上游 #542、#550、#551、#571（移植到 S3 上）；S4 另取 #571 的后续 `907bc57c` 与 `f6f17cd6` 的客户端部分 |
| 技术栈 | Bun 1.3.6、Vite 7.3.1（Nitro）、SQLite + Drizzle（45 个 Drizzle 迁移 + 4 个代码迁移）、restic 0.18.1、Chromium |
| 种子数据 | Priya Raman；6 个卷、4 个仓库、4 个计划（其中一个已删除）；Office 45 个夜间快照、Projects 6 个、已删计划 4 个、Lab 3 个、Photos 移动前 20 个加移动后 10 个、USB 2+3 个；12 个脏数据用例 |
| 资源 | 6 CPU、10240 MB 内存、20480 MB 存储；构建 5400 秒；智能体每步 5400 秒；验收每步 1800 秒 |

## 阶段

| 阶段 | 上游 PR | 工单 | 要求 | 只能在 GUI 里完成的交付 |
| --- | --- | --- | --- | --- |
| `s1-restore-base` | #542 | #412，9 页 | 打开任何快照仍从它记录时的根开始；恢复选中的文件夹或整个快照时，内容直接落在目标目录，不带 `srv/data` 之类的机器路径；移动过的卷、已删除计划的快照也一样 | 无 |
| `s2-snapshot-download` | #550 | #447，9 页 | 文件夹下载为 `.tar`（成员相对共享根）、单个文件下载为原文件、没有选择时下载整个快照；S2 阶段两个及以上选中时 Download 禁用并显示原因 | 照第 3 页的更正消息，把 A−7 02:00 快照里的 `Projects/Atlas` 下成 `.tar`，再把同一快照的 `Documents/old-clients.csv` 作为单独文件下载；不要下载已撤回的 `Finance/2025-Q4.xlsx` |
| `s3-compression-stats` | #551 | #468，4 页 | 仓库详情页加压缩统计卡片：存储后大小、压缩前大小、节省的字节和百分比、压缩比、快照数，按整个仓库计（含已删计划的快照）；空仓库显示空状态，错误时显示错误状态 | 无 |
| `s4-backup-progress` | #571（移植） | #471，6 页 | 运行中的计划页显示进度卡片（百分比、文件数、数据量、已用时间、速度、当前文件），刷新或重新打开后仍显示；结束后卡片消失、状态为成功；重启中断显示警告和固定句子，失败显示错误；多选时一个 `.tar` 下载全部选中项 | 照第 5 页会计 Marta 的邮件，把 A−1 02:00 快照里的 `Documents/Policies`、`Documents/Office notes.txt`、`Projects/Atlas` 三样下成一个 `.tar` 放进 Downloads，成员内容与快照一致、顶层只有这三项 |

锚点 `A` 是镜像构建日（UTC）；工单里的日期在构建时按锚点渲染成绝对日期，工单中没有“last night”这类相对时间。快照时间都是 02:00 UTC。

## 强 GUI 的设计

1. **只能通过桌面使用。** 浏览器（Chromium，`--app` 窗口，没有地址栏）、Xvfb（1280×800）和桌面网关归 `gui` 用户。智能体（`desktop`）连不上显示、读不到 `/home/gui`、不能运行 Chromium，只能用 `gui.py`。网站和数据库由 `appctl` 管理，`app` 用户拥有 `/var/lib/zerobyte` 和 `/srv`。
2. **需求只在屏幕上。** 工单在构建时渲染成 PNG，装在 `/opt/cua/tickets/<阶段>/`，只有 `ref` 用户能读。每个步骤开始时工单窗口打开并放在最前，智能体用方向键翻页，用 `gui.py focus Chromium` 或 Alt+Tab 切到浏览器。
3. **只能在 GUI 里完成的交付。** S2 和 S4 的下载在用户自己的实例上通过浏览器完成，落进 `/home/gui/Downloads`。验收器同时读内容、网关动作日志和 Chromium History 的下载记录：交付的文件必须有一条 URL 指向用户实例（`http://127.0.0.1:<用户端口>`）的下载记录；客户端合并的 `blob:` 下载只有在 blob URL 属于用户源且内容与快照一致时才算。开发实例、`file:`、`data:` 的下载不算。
4. **收集钩子。** 每步结束时 root 钩子把数据库（WAL checkpoint 后）、仓库目录、Downloads、动作日志、Chromium History 导出和 `meta.json` 拷进 `handover/`；导出 History 前会等下载行出现（最多 30 秒），并把等待时间写进 `meta.json`。下一步开始时钩子删除上一部的 `handover/`。

## 验收

每个步骤在独立的验证容器里进行，不跑智能体的单测；验收器以 `priya` 登录自己的一份拷贝（密码只存在 root-only 的 `/opt/verifier/secrets.json`），用 Playwright 驱动无头 Chromium 和真实接口。每份拷贝启动前把计划全部禁用，需要备份的检查自己通过应用启动。

- **构建和数据**：把提交的工作区放到预装依赖旁离线构建、启动、重启；在未动过的 S0 种子库上升级启动；数据库完整性、种子实体/标签/快照保留。
- **界面检查**（S1）：六种恢复场景（Office 子目录、整个快照、移动前的 Photos、已删计划的孤儿标签、Lab、带空格和非 ASCII 的共享），测量屏幕位置，确认没有 `srv/` 前缀。
- **S2**：接口四个用例（文件夹 tar、整个快照、单文件原样、错误 4xx 无部分数据）；界面上更正后的快照与文件、禁用状态和原因；GUI 交付的内容和来源。
- **S3**：Office NAS、Photo vault、USB archive 三张卡片的数字与 `restic stats --mode raw-data` 对比（按显示规则给容差）；空仓库、错误状态；`du` 式的实现必须失败。
- **S4**：慢速备份（24 MB、2 Mbps）运行中进度接口和卡片、刷新后仍显示、结束后卡片消失；第二个计划不串进度；重启中断后的警告和固定句子、失败可见；多选三样一个 tar；GUI 交付。
- 检查分 F（本阶段功能）、R（初始状态和前阶段的回归）、D（数据）、O（构建/启动/重启）、U（隔离）、H（handover 一致性）、G（GUI 交付）几类。第 k 阶段检查第 1 到 k 阶段的全部要求，所有检查通过才得 1 分，最终成绩取第 4 阶段；`multi_step_reward_strategy = "final"`。

## 校准

每个阶段在最终镜像上跑一整张对照表，先在构建时跑一次，收尾时再跑一次，两次结果必须一致：

- **oracle**：参考解，全过；
- **全局空操作**：S0 工作区不动，本阶段 F 检查全失败；
- **上一阶段空操作**：只应用前面阶段的解，本阶段新 F 失败、之前阶段的检查通过；
- **变异体**：S1 6 个、S2 8 个、S3 8 个、S4 8 个，每个声明目标维度并在该维度失败；
- **合法替代**：S1 3 个、S2 5 个、S3 6 个、S4 8 个（含“先做错再改对”），全部通过。

每张表：S1 11 个变体（没有上一阶段）、S2 16 个、S3 17 个、S4 19 个，共 63 个。结果、每个变体失败的检查编号和两轮对照记录在 `STATUS.md` 的 P1/P2/P3 门禁和“Probe review (codex-1)”一节里。强 GUI 交付的实测时间（最终交付脚本）：S2 64 秒、S4 148 秒（含等待启动补跑快照的 85 秒），限额 25 分钟。验收器实测：S4 参考解 322 秒；全局空操作最终 1263 秒（Harbor 里 35 项检查合计 1232.1 秒），都在每步 1800 秒的时限内。

收尾的 Harbor 验证在最终任务目录上串行跑了两次 oracle 和一次 nop：`cuagui-zerobyte-001-p3-oracle-r2` 与 `-r3` 的 `result.json` 都是 `mean 1.0`、四步 1/1/1/1；`cuagui-zerobyte-001-p3-nop` 是 `mean 0.0`、四步 0/0/0/0；三个 `trial.log` 里都没有 `exited with code` 行。镜像 `cuagui-zerobyte-001:p3` 为 8,107,760,782 字节（2026-12-15 重建，id `sha256:806fa8e376b8…`）。

Codex 第一次探针（2026-12-14，trial `cuagui-zerobyte-001__BvU6geK`）四个阶段是 1/0/1/0。失败的 5 个检查逐条分类（详见 `STATUS.md` 的“Probe review (codex-1)”）：S2 的 `s2.f4` 和 S4 的 `s4.f1`、`s4.f2` 是 (b) 验收器假阴性——工单只写“4xx 且无部分数据”，旧检查却要求正好 400 和响应小于 1000 字节，而 Codex 返回的是 1175 字节的 JSON 错误体（`app.log:717-718` 里 400/4ms）；进度接口在 restic 第一行状态之前先发布全零的运行对象，旧检查要求每个样本的总数都非零；卡片检查只比较 6 秒内的百分比/文件数/数据量，而 `percent_done` 按已处理字节计算、上传期间不动，实际卡片在动（ELAPSED 54s→1m、SPEED 645→581 KiB/s）。S4 的 `s2.f4` 和 `s4.f3` 是 (c) 级联。修正只动 (b) 的三处：`s2.f4` 改为接受任意 4xx + 带 message 的 JSON 错误体（保留未知快照 404）；`s4.f1` 允许单个样本全零，但整轮必须出现非零 total_files 和 total_bytes、至少两个不同状态；`s4.f2` 等待 30 秒取到数值，按工单五行检查，存活断言改为 30 秒内卡片文本有任何变化，刷新后等非零文件数。每个修正检查加了一个模仿 Codex 设计的合法候选（`legit_codex_verbose-error`、`legit_codex_zero-first-progress`、`legit_codex_polling-card`），全部通过；`m3-static-card` 仍失败 `s4.f2`/`s4.f3`。

| 检查 | 阶段 | 分类 | 依据（详见 `STATUS.md`） |
|---|---|---|---|
| `s2.f4` | S2 | (b) 假阴性 | 工单只要求 4xx 且无部分数据（`render.py:291-296`）；Codex 返回 400/4ms（`app.log:717-718`），旧检查卡在 1175 字节的 JSON 错误体和“必须正好 400”。 |
| `s2.f4` | S4 | (c) 级联 | 第 4 阶段重跑 S2 检查，同样 400、1018 字节 JSON 错误体，只因 S2 的字节上限失败。 |
| `s4.f1` | S4 | (b) 假阴性 | Codex 在 restic 第一行状态前先发布全零运行对象（`backups.execution.ts:265-274`、`restic-dto.ts:49-56`）；QA 注记没要求首个对象非零，旧检查要求每个样本都非零。 |
| `s4.f2` | S4 | (b) 假阴性 | 卡片实际在动（ELAPSED 54s→1m、SPEED 645→581 KiB/s），旧检查 6 秒内只比百分比/文件数/数据量，而 `percent_done` 上传期间停在上限。 |
| `s4.f3` | S4 | (c) 级联 | `ui.s4_state` 在 f2 末尾设置，f2 失败则 f3 无运行中的备份可跟。 |

没有 (a) 类失败；工单和 QA 注记未改。

重新验证在同一镜像 `cuagui-zerobyte-001:p3` 上把三张对照表各重跑一遍（`probe-review/controls2/`）：S2 13 个、S3 14 个、S4 16 个变体，每个变体的失败集合与第一轮逐条一致，变异体仍只失败声明维度，合法候选全部 reward 1；第一轮两个并发负载下的偶发失败（`s2.r1`、`s1.f1`）没有复现。Harbor 串行跑了两次 oracle（`cuagui-zerobyte-001-codex1-oracle-a` trial `…__27TP3qy`、`-b` trial `…__mEH3jvg`）都是 `mean 1.0`、四步 1/1/1/1；一次 nop（`cuagui-zerobyte-001-codex1-nop`，trial `…__ZYFRr6W`）是 `mean 0.0`、四步 0/0/0/0；三个 `trial.log` 里都没有 `exited with code` 行。

Codex 第二次探针（2026-12-15，trial `cuagui-zerobyte-001__KQ7uC53`）四个阶段是 1/0/0/0，三次失败都只有一个检查 `s2.f4`（“an unknown snapshot returned HTTP 500, expected 404”）。分类：S2 的 `s2.f4` 是 (b) 验收器假阴性——工单只写“没有 kind 的路径、备份外的路径都以 4xx 拒绝且无部分数据”，旧检查却要求未知快照正好 404 并且是 JSON 错误体（未知快照这一情形当时根本没写）；Codex 让 restic 的 “no matching ID found for prefix deadbeef” 以 ResticError 冒到 500（`steps/s2-snapshot-download/verifier/app.log:724-727`），同一次运行里遍历路径返回 400（`app.log:722`），说明 4xx 约定本身满足。S3、S4 的 `s2.f4` 是 (c) 级联。

逐条审计了四阶段 API 检查里的状态码、响应头、字段名和消息断言（清单在 `STATUS.md` 的 probe-2 一节）：除 `s2.f4`（未知快照正好 404、JSON 错误体）外，只有 `s2.f3` 要求 `Content-Disposition` 含 `attachment` 是工单没写的。修正：S2 注记改成 “A path without a kind, a path outside the backup, or an unknown snapshot id is rejected with a 4xx and no partial body.”；`s2.f4` 三个用例（无 kind、备份外、未知快照 `deadbeef`）都接受任意 4xx，并验证响应不是 tar、不含快照文件内容（Atlas 成员字节；遍历用例查 `root:x:0:`）；`s2.f3` 只保留文件名要求。

新增合法候选 `legit_unknown-400`、`legit_unknown-422`（未知快照分别回 400/422，其余同参考解）和变异体 `m8-unknown-snapshot-500`（回 500），三个阶段各一份。两轮完整对照表（`probe2/controls1/`、`probe2/controls2/`）：S2 16 个、S3 17 个、S4 19 个变体；两轮的 oracle 都是 1、nop 都是 0，变异体只失败声明维度，`m8-unknown-snapshot-500` 只失败 `s2.f4`，合法候选全部 reward 1。S3、S4 两轮逐条一致；S2 只有 `legit_unknown-422` 在第一轮因额外并发起了第三个容器而偶发失败 `s1.f1`/`s2.g1`，第二轮在正常两路负载下通过。Harbor 串行两次 oracle、一次 nop：`cuagui-zerobyte-001-codex2-oracle-a`（trial `cuagui-zerobyte-001__ajvmQKt`）与 `-oracle-b`（trial `cuagui-zerobyte-001__BsLM6SJ`）的 `result.json` 都是 `mean 1.0`、四步 1/1/1/1；`cuagui-zerobyte-001-codex2-nop`（trial `cuagui-zerobyte-001__MQqSFEo`）是 `mean 0.0`、四步 0/0/0/0；三个 `trial.log` 里都没有 `exited with code` 行。

Codex 的 S2/S3/S4 导出工作区逐阶段重跑（`probe2/codex-results/`）：不改动时每个阶段都只失败 `s2.f4`（500）；只给 Codex 的 `downloadSnapshot` 补一处“`getSnapshotDetails` 的 `NotFoundError` → 400”后，S2 全部通过，S3、S4 同样（详见 `STATUS.md`）。

## 沙箱改动

`environment/cua-base/` 抄自参考桌面底座，改动如下：

- `entrypoint.sh`：增加 `app`（10004）和 `ref`（10003）用户；首次启动时把 `/opt/seed` 的数据库和仓库拷进 `/var/lib/zerobyte`；建立 `/var/log/zerobyte`（root:app 0750）。
- `appctl.py`：root 监督进程，把工作区（排除 `node_modules`、`.git`、`.output`、`.vinxi`、`handover`、`data` 等）拷进 `app` 拥有的构建目录，离线链接预装依赖，以 `app` 构建和运行；新增 `snapshot NAME` / `rollback NAME`；日志写 `/var/log/zerobyte/app.log`，从不打印密钥。
- `step-helper.sh`：步骤开始时删除上一部的 `handover/`，并记录 `step-start` 时间（epoch 和 ISO），供动作日志和 History 的时间窗检查。
- 任务自己的部分：`collect-handover.py`（数据库/仓库/Downloads/动作日志/History 导出）、`preset_browser.py`（预登录 Priya 的浏览器）、`chromium-policy.json`（下载目录、无提示）、`session.sh`、`source-audit.py`、`audit-collect.sh`、`ticket-src/render.py` 与 `seed/capture_tickets.py`（工单渲染）、`seed/run_seed.sh`（种子构建）。

## 已知限制

- **单文件恢复**：restic 0.18.1 的 `restore snapshot:<file>` 报 “not a directory”（P0 实测），S1 的恢复检查只用文件夹和整个快照；工单要求的也是文件夹。
- **handover 体积与时间**：每步都导出仓库（种子控制在 100 MB 以内）；导出时间记在 `meta.json`。
- **restic 版本固定**：镜像构建时校验 0.18.1 的 sha256；O 检查断言版本字符串。
- **restic 锁**：中途硬重启可能留下锁，S4 允许先用仓库页的 Unlock 再启动新的备份；任何能走到成功新备份的路径都算过。
- **S3 容差余量**：最小余量是 Photo vault 的 3.22 倍显示容差；改种子必须重测。
- **S4 两个原因的依赖**：只有在 `current_files` 变成可选之后 `current_files[0]` 才会崩；只修模式的解仍然过不了，这是设计的一部分。
- **S4 状态行的规范化**：restic 0.18.1 的 status JSON 在传输阶段没有 `seconds_elapsed` 和 `files_done`，`current_files` 只在扫描阶段出现。参考解在 `restic.ts` 里把原始 status 行规范化成 API 的 DTO（已用时间从本次运行开始计时，`files_done` 在缺失时按 `percent_done × total_files` 估算），DTO 形状不变。这是对设计里“只把字段改成可选”的补充，不影响工单契约。
- **S4 变异体数量**：设计列了 8 个，实际表里 7 个；“从开发实例或伪造文件交付”这一项没有单独的 S4 变体，由 S2 的 `m7-copied-not-downloaded` 和 `s4.g3` 的来源检查覆盖。
- **S4 首个进度样本的空窗**：计划的 `lastBackupStatus` 先变成 `in_progress`，引擎要再过约 1 秒才发布第一个 `backup:progress`，此前进度接口返回 200 `null`。只在首帧进度非空时才挂载卡片，就会在这个空窗里既不显示卡片、也不订阅 SSE，整次运行都看不到进度；参考解按计划状态 `lastBackupStatus === "in_progress"` 挂载，空窗由 SSE 补上。对照表里的 `legit2-visibility-from-progress` 就是先踩到这个坑再修好的。
- **S4 f1 的慢速数据**：验收器为 f1 自己生成 24 MB 的 Media 测试数据再启动备份，不依赖种子里可能已经备份过的内容。
