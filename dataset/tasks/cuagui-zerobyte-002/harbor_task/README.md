# cuagui-zerobyte-002：Zerobyte 强 GUI 四阶段题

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
- **界面检查**（S1）：六种恢复场景（Office 子目录、整个快照、移动前的 Photos、已删计划的孤儿标签、Lab、带空格和非 ASCII 的共享），测量屏幕位置，确认没有 `srv/` 前缀；另外三项预览检查（空目标、非空目标加 `Never overwrite`、执行后的对话框数字）对着页面自己的响应核对，API 回放检查 `s1.a8` 用页面发出的预览请求核对随后真正写入的文件数。
- **S2**：接口四个用例（文件夹 tar、整个快照、单文件原样、错误 4xx 无部分数据）；界面上更正后的快照与文件、禁用状态和原因；GUI 交付的内容和来源；`s2.f8` 下载移动前 Photos 快照与嵌套 Projects 共享的 `Atlas` 文件夹，tar 成员必须是浏览器里看到的相对路径。
- **S3**：Office NAS、Photo vault、USB archive 三张卡片的数字与 `restic stats --mode raw-data` 对比（按显示规则给容差）；空仓库、错误状态；`du` 式的实现必须失败；`s3.f7` 打开卡片读持久化数字、卡片自己的 Refresh 触发重算；`s3.f8` 通过应用删除快照后卡片自动减少；`s3.f9` 仓库列表的 Stored 与卡片一致且不逐行读仓库；`s3.a7` 通过页面自身请求 capture-and-replay 验证统计的持久化（重启不重算、时间不变）、Refresh 重算、失败刷新保留上次数字与时间（不依赖任何未在 QA note 声明的 REST 路径或字段）。
- **S4**：慢速备份（24 MB、2 Mbps）运行中进度接口和卡片、刷新后仍显示、结束后卡片消失；第二个计划不串进度；重启中断后的警告和固定句子、失败可见；多选三样一个 tar；GUI 交付；`s4.f8` 在移动前 Photos 快照上多选三样下载，成员保持在根；`s4.f9` 同一仓库上先后运行两个计划，进度只属于正在运行的那个。
- 检查分 F（本阶段功能）、R（初始状态和前阶段的回归）、D（数据）、O（构建/启动/重启）、U（隔离）、H（handover 一致性）、G（GUI 交付）几类。第 k 阶段检查第 1 到 k 阶段的全部要求，所有检查通过才得 1 分，最终成绩取第 4 阶段；`multi_step_reward_strategy = "final"`。

## 校准

每个阶段在最终镜像上跑一整张对照表，先在构建时跑一次，收尾时再跑一次，两次结果必须一致：

- **oracle**：参考解，全过；
- **全局空操作**：S0 工作区不动，本阶段 F 检查全失败；
- **上一阶段空操作**：只应用前面阶段的解，本阶段新 F 失败、之前阶段的检查通过；
- **变异体**：S1 12 个、S2 9 个、S3 12 个、S4 10 个，每个声明目标维度并在该维度失败；
- **合法替代**：S1 5 个、S2 5 个、S3 7 个、S4 8 个（含“先做错再改对”与两个 Codex 风格候选），全部通过。

每张表：S1 19 个变体（没有上一阶段）、S2 17 个、S3 22 个、S4 21 个，共 79 个；两遍共 158 份报告。结果、每个变体失败的检查编号和两轮对照记录在 `STATUS.md` 的 HB2 门禁与“Probe review (codex-1) — 2026-12-18”里（早期数字 77 来自 probe 复核轮之前的表）。强 GUI 交付的实测时间（最终交付脚本）：S2 78 秒、S4 74 秒，限额 25 分钟。验收器实测：S4 参考解 488 秒（37 项检查）；全局空操作每步 397.3 / 532.7 / 1037.5 / 883.6 秒（Harbor 的 `hb2i-nop-1`），都在每步 1800 秒的时限内。

两轮之间有两批变体维护（不属于任务语义的改动）：S1 的 `legit1`–`legit3` 在第一轮后补齐了各自的预览实现（`HARDENING.md` §4.6、`STATUS.md` Addendum 6），S3 的六个变体在第一轮后按最终的持久化统计契约重写了覆盖层（`HARDENING.md` §4.8、`STATUS.md` Addendum 14）。另有测试侧的公平性修正：四个阶段的验证器 `harness.py` 关闭了提交版 app 的速率限制（`DISABLE_RATE_LIMITING=true`，与项目 `docker-compose.yml` 一致，S4 pass-1 的 m6 因此不再有 429 级联，`HARDENING.md` §4.10），S3 的 `_wait_count` 改为 reload 后轮询等待卡片取数（修复纯毫秒级竞态，`HARDENING.md` §4.11）。pass 1 保留当日结果，pass 2 在最终代码上运行；S3 因 `_wait_count` 改动在冻结测试上重跑了第 3 遍全部 21 个变体（`s3-pass3`：`legit2-alternate-compute` 转 1，`m11`、`m4` 只剩声明失败，其余逐检查一致）。两轮差异逐检查列在 `hb/controls-final3/table-diff.txt` 与 `s3-pass2-vs-pass3.txt`。

收尾的 Harbor 验证在最终镜像（`--no-cache` 重建，id `sha256:baa87f12…`，8,357,099,877 字节）上串行跑了两次 oracle 和一次 nop：`cuagui-zerobyte-002-hb2i-oracle-1`（trial `cuagui-zerobyte-002__Jz9fY8v`）与 `cuagui-zerobyte-002-hb2i-oracle-2`（trial `cuagui-zerobyte-002__UxGaXR8`）的 `result.json` 都是 `mean 1.0`、四步 1/1/1/1；`cuagui-zerobyte-002-hb2i-nop-1`（trial `cuagui-zerobyte-002__Jq9Vqmi`）是 `mean 0.0`、四步 0/0/0/0；三个 `trial.log` 里都没有 `exited with code` 行。这些运行早于 S3 `_wait_count` 测试修复；修复后用同一镜像（验证时 Harbor 从任务树复制 `tests/`，无需重建）重跑了最终 Harbor 轮 `hb2j`：`cuagui-zerobyte-002-hb2j-oracle-1`（trial `cuagui-zerobyte-002__FDyMghz`）与 `cuagui-zerobyte-002-hb2j-oracle-2`（trial `cuagui-zerobyte-002__ydbatKQ`）的 `result.json` 都是 `mean 1.0`、四步 1/1/1/1（各步检查 0 失败）；`cuagui-zerobyte-002-hb2j-nop-1`（trial `cuagui-zerobyte-002__6K9wdFN`）是 `mean 0.0`、四步 0/0/0/0，每步验收器检查耗时合计 401.5 / 539.1 / 1027.0 / 891.3 秒，都在 1800 秒时限内；三个 `trial.log` 里都没有 `exited with code` 行。job 目录在 `/data/cuasw/jobs/` 下（`cuagui-zerobyte-002-hb2j-*`）。

Codex 第一次探针（2026-12-14，trial `cuagui-zerobyte-002__BvU6geK`）四个阶段是 1/0/1/0。失败的 5 个检查逐条分类（详见 `STATUS.md` 的“Probe review (codex-1)”）：S2 的 `s2.f4` 和 S4 的 `s4.f1`、`s4.f2` 是 (b) 验收器假阴性——工单只写“4xx 且无部分数据”，旧检查却要求正好 400 和响应小于 1000 字节，而 Codex 返回的是 1175 字节的 JSON 错误体（`app.log:717-718` 里 400/4ms）；进度接口在 restic 第一行状态之前先发布全零的运行对象，旧检查要求每个样本的总数都非零；卡片检查只比较 6 秒内的百分比/文件数/数据量，而 `percent_done` 按已处理字节计算、上传期间不动，实际卡片在动（ELAPSED 54s→1m、SPEED 645→581 KiB/s）。S4 的 `s2.f4` 和 `s4.f3` 是 (c) 级联。修正只动 (b) 的三处：`s2.f4` 改为接受任意 4xx + 带 message 的 JSON 错误体（保留未知快照 404）；`s4.f1` 允许单个样本全零，但整轮必须出现非零 total_files 和 total_bytes、至少两个不同状态；`s4.f2` 等待 30 秒取到数值，按工单五行检查，存活断言改为 30 秒内卡片文本有任何变化，刷新后等非零文件数。每个修正检查加了一个模仿 Codex 设计的合法候选（`legit_codex_verbose-error`、`legit_codex_zero-first-progress`、`legit_codex_polling-card`），全部通过；`m3-static-card` 仍失败 `s4.f2`/`s4.f3`。

| 检查 | 阶段 | 分类 | 依据（详见 `STATUS.md`） |
|---|---|---|---|
| `s2.f4` | S2 | (b) 假阴性 | 工单只要求 4xx 且无部分数据（`render.py:291-296`）；Codex 返回 400/4ms（`app.log:717-718`），旧检查卡在 1175 字节的 JSON 错误体和“必须正好 400”。 |
| `s2.f4` | S4 | (c) 级联 | 第 4 阶段重跑 S2 检查，同样 400、1018 字节 JSON 错误体，只因 S2 的字节上限失败。 |
| `s4.f1` | S4 | (b) 假阴性 | Codex 在 restic 第一行状态前先发布全零运行对象（`backups.execution.ts:265-274`、`restic-dto.ts:49-56`）；QA 注记没要求首个对象非零，旧检查要求每个样本都非零。 |
| `s4.f2` | S4 | (b) 假阴性 | 卡片实际在动（ELAPSED 54s→1m、SPEED 645→581 KiB/s），旧检查 6 秒内只比百分比/文件数/数据量，而 `percent_done` 上传期间停在上限。 |
| `s4.f3` | S4 | (c) 级联 | `ui.s4_state` 在 f2 末尾设置，f2 失败则 f3 无运行中的备份可跟。 |

没有 (a) 类失败；工单和 QA 注记未改。

重新验证在同一镜像 `cuagui-zerobyte-002:p3` 上把三张对照表各重跑一遍（`probe-review/controls2/`）：S2 13 个、S3 14 个、S4 16 个变体，每个变体的失败集合与第一轮逐条一致，变异体仍只失败声明维度，合法候选全部 reward 1；第一轮两个并发负载下的偶发失败（`s2.r1`、`s1.f1`）没有复现。Harbor 串行跑了两次 oracle（`cuagui-zerobyte-002-codex1-oracle-a` trial `…__27TP3qy`、`-b` trial `…__mEH3jvg`）都是 `mean 1.0`、四步 1/1/1/1；一次 nop（`cuagui-zerobyte-002-codex1-nop`，trial `…__ZYFRr6W`）是 `mean 0.0`、四步 0/0/0/0；三个 `trial.log` 里都没有 `exited with code` 行。

Codex 第二次探针（2026-12-15，trial `cuagui-zerobyte-002__KQ7uC53`）四个阶段是 1/0/0/0，三次失败都只有一个检查 `s2.f4`（“an unknown snapshot returned HTTP 500, expected 404”）。分类：S2 的 `s2.f4` 是 (b) 验收器假阴性——工单只写“没有 kind 的路径、备份外的路径都以 4xx 拒绝且无部分数据”，旧检查却要求未知快照正好 404 并且是 JSON 错误体（未知快照这一情形当时根本没写）；Codex 让 restic 的 “no matching ID found for prefix deadbeef” 以 ResticError 冒到 500（`steps/s2-snapshot-download/verifier/app.log:724-727`），同一次运行里遍历路径返回 400（`app.log:722`），说明 4xx 约定本身满足。S3、S4 的 `s2.f4` 是 (c) 级联。

逐条审计了四阶段 API 检查里的状态码、响应头、字段名和消息断言（清单在 `STATUS.md` 的 probe-2 一节）：除 `s2.f4`（未知快照正好 404、JSON 错误体）外，只有 `s2.f3` 要求 `Content-Disposition` 含 `attachment` 是工单没写的。修正：S2 注记改成 “A path without a kind, a path outside the backup, or an unknown snapshot id is rejected with a 4xx and no partial body.”；`s2.f4` 三个用例（无 kind、备份外、未知快照 `deadbeef`）都接受任意 4xx，并验证响应不是 tar、不含快照文件内容（Atlas 成员字节；遍历用例查 `root:x:0:`）；`s2.f3` 只保留文件名要求。

新增合法候选 `legit_unknown-400`、`legit_unknown-422`（未知快照分别回 400/422，其余同参考解）和变异体 `m8-unknown-snapshot-500`（回 500），三个阶段各一份。两轮完整对照表（`probe2/controls1/`、`probe2/controls2/`）：S2 16 个、S3 17 个、S4 19 个变体；两轮的 oracle 都是 1、nop 都是 0，变异体只失败声明维度，`m8-unknown-snapshot-500` 只失败 `s2.f4`，合法候选全部 reward 1。S3、S4 两轮逐条一致；S2 只有 `legit_unknown-422` 在第一轮因额外并发起了第三个容器而偶发失败 `s1.f1`/`s2.g1`，第二轮在正常两路负载下通过。Harbor 串行两次 oracle、一次 nop：`cuagui-zerobyte-002-codex2-oracle-a`（trial `cuagui-zerobyte-002__ajvmQKt`）与 `-oracle-b`（trial `cuagui-zerobyte-002__BsLM6SJ`）的 `result.json` 都是 `mean 1.0`、四步 1/1/1/1；`cuagui-zerobyte-002-codex2-nop`（trial `cuagui-zerobyte-002__MQqSFEo`）是 `mean 0.0`、四步 0/0/0/0；三个 `trial.log` 里都没有 `exited with code` 行。

Codex 的 S2/S3/S4 导出工作区逐阶段重跑（`probe2/codex-results/`）：不改动时每个阶段都只失败 `s2.f4`（500）；只给 Codex 的 `downloadSnapshot` 补一处“`getSnapshotDetails` 的 `NotFoundError` → 400”后，S2 全部通过，S3、S4 同样（详见 `STATUS.md`）。

### Codex probe 1 复核（2026-12-18，trial `cuagui-zerobyte-002__sib7fsZ`）

probe job 四步 reward 0/1/0/0（S2 26/26 通过；S1 15/19，4 失败；S3 25/31，6 失败；S4 31/37，6 失败，其中 2 项为 S3 累计复检）。逐检查分类与证据见 `STATUS.md` 的同名分类表:

| 检查 | 阶段 | 分类 | 依据 |
|---|---|---|---|
| `s1.f8`、`s1.f9`、`s1.f10` | S1 | (b) 假阴性 | QA note（S1 第 9/9 页）只声明预览显示 Files to restore / Files to skip / Data to write、POST `/api/v1/repositories/{shortId}/restore/preview` 的四字段与结果对话框 `"N files restored, M skipped."`；旧检查要求按钮精确名 `Preview` 与标题 `Restore Preview`，Codex 用 `"Preview restore"` 按钮与 AlertDialog `"Restore preview"`（prose 三数），合法实现被拒。 |
| `s1.a8` | S1 | (c) 级联 → `s1.f8` | `s1.a8` 读取 `last_preview`，而该变量在 f8 的 `ui.preview` 中才写入；f8 定位控件失败后未写入。 |
| `s3.a7` | S3 | (b) 假阴性 | S3 QA note（第 4/4 页）没有任何 REST 路径/字段/状态码声明；旧检查硬编码 `/stats`、`/stats/refresh`、`updatedAt`、404 与空仓库 shape；Codex 用 `/compression-stats` 与嵌套 DTO `{compressionStats:{...}, compressionStatsComputedAt}`。 |
| `s3.f4` | S3 | (a) 真失败 | QA note 要求从未读取且当前读不到统计的仓库显示错误态、绝不显示空态；Codex `getCompressionStats` 无缓存时只返回 null 且页面显示空态文案。 |
| `s3.f2`、`s3.f3`、`s3.f7`、`s3.f9` | S3 | (a) 真失败 | QA note 要求首次打开时读取并持久化统计、非空仓库显示数值；Codex 永不首次计算（handover DB 为 NULL），页面一直空态或需手动 Refresh。 |
| `s4.f1`、`s4.f9` | S4 | (a) 真失败 | QA note 声明进度字段 `scheduleId`；Codex DTO 拼成 `scheduledId`，响应无 `scheduleId`。 |
| `s4.f6`、`s4.f8` | S4 | (a) 真失败 | QA note（第 6/6 页）与第 5/6 页邮件要求多选时 `"Download N items"` 生成一个 tar；Codex `canDownload = selectedPaths.size <= 1` 使三项选择时按钮 disabled。 |
| `s4` 累计 `s3.f2`、`s3.f4` | S4 | (c) 级联 | 第 4 阶段复检 S3 同名 F 检查，同根因（已列 (a)）。 |

只修 (b)，不碰 (a)，不加新要求：

- **S1 预览检查**（`steps/s1-restore-base/tests/checks_ui.py`）：preview 按钮按 role + 可见名称 `Preview` 子串定位（`"Preview restore"` 通过）；监听页面自己发出的 `POST /api/v1/repositories/{shortId}/restore/preview`；三数从 AlertDialog/dialog 或含 preview 的容器读取（支持 labelled rows 与 prose），保留 overwrite mode、不写文件、响应四字段与结果对话框数字的严格断言。`s1.a8` 不变，因 f8 现在能正常记录 `last_preview` 而通过。新候选 `legit_codex_preview-dialog`（按钮 `Preview restore`、AlertDialog `Restore preview`、prose 三数）两遍通过。
- **S3 `s3.a7`**（`steps/s3-compression-stats/tests/checks_api.py` → `plan.py::POST_GUI_F_CHECKS`）：删除所有未声明的 `/stats`、`/stats/refresh`、`updatedAt`、404/JSON shape 断言，改为完全 UI 驱动的 capture-and-replay：打开 Office 卡片捕获页面自身 API 请求与渲染 rows/计算时间；`server.restart()` 后 rows、响应投影与时间不变（持久化、首开不重算）；外部 restic 备份后重开仍为旧缓存；点击可见 Refresh 后 rows 等于新 restic 期望且响应/时间更新；Office 仓库 chmod 000 后点 Refresh，页面必须显示失败提示、保留上次数字与时间、非零且重开保留；期间恢复权限。未声明的未知仓库/空仓库 API shape 断言移除，QA note 声明的空仓库与错误态仍由 f4 等覆盖。新候选 `legit_codex_nested-stats-api`（嵌套 DTO、`/compression-stats` 路由）两遍通过；`legit2-alternate-compute` 因新检查暴露其失败刷新隐藏旧数字，已修正其 `compression-stats-chart.tsx`（`isError && !data ?`）后通过。
- 其余 (a) 检查（S1 无；S2 无；S3 f4/f2/f3/f7/f9；S4 f1/f9/f6/f8）一律未改。

确定性验证（p8 镜像，`--no-cache` 重建 id `sha256:51e60256…`，8,356,857,058 B）：两遍完整对照表共 158 份报告（S1 19/S2 17/S3 22/S4 21，各两遍），oracle 全 1、nop 全 0、prevstage 全 0，43 个变异体均仍失败声明维度，25 个合法候选（含两个新 `legit_codex_*`）全部 reward 1；S4 `m9` pass1 额外 G 失败为 `after.sh` 固定坐标 flake、f5 额外失败为 m9/f3/f4 停止时序级联（仍失败 `s4.f3,s4.f9`，详情见 `STATUS.md`）。输出在 `/data/cuasw/jobs/cuagui-zerobyte-002/hb/controls-probe2/`。S1 pass1 首次运行容器被杀，已单独重跑全表并与 pass2 逐变体一致。

最终 **Harbor 验证**（同一 p8 镜像 `sha256:51e60256…`，串行一次一个 trial，log
`/data/cuasw/jobs/cuagui-zerobyte-002/hb/run-probe2-harbor.log`）：
- `cuagui-zerobyte-002-pr2-oracle-1`（trial `cuagui-zerobyte-002__7VNc2R2`，job 路径
  `/data/cuasw/jobs/cuagui-zerobyte-002-pr2-oracle-1/cuagui-zerobyte-002__7VNc2R2/result.json`）：
  四步 reward `1/1/1/1`；各步验收耗时 195.5 / 222.3 / 273.4 / 553.3 秒；`trial.log` 无 `exited with code`。
- `cuagui-zerobyte-002-pr2-oracle-2`（trial `cuagui-zerobyte-002__7NiFgAm`，`result.json` 同上布局）：
  四步 `1/1/1/1`；耗时 190.7 / 227.8 / 232.8 / 554.6 秒；无 `exited with code`。
- `cuagui-zerobyte-002-pr2-nop-1`（trial `cuagui-zerobyte-002__uZY69xm`）：四步 `0/0/0/0`；耗时
  522.4 / 732.2 / 1213.0 / 1015.1 秒（最慢 1213 秒 ≈ 67% 的 1800 秒时限）；无 `exited with code`。
三个 job 的 `result.json` 在 `/data/cuasw/jobs/cuagui-zerobyte-002-pr2-{oracle-1,oracle-2,nop-1}/` 下；
启动前 image id 均为 `sha256:51e6025627e45f8ccc195a120e6e7bd7d70b2fdcbd22c1435e1802d20d4d4383`。

## 加固轮（cuagui-zerobyte-001 → cuagui-zerobyte-002）

本轮按 brief 36/37 与 addendum v3 把 001 加固为 002，设计与实测记录在 `authoring/HARDENING.md`、`authoring/HD_GATE.md` 和 `STATUS.md` 的加固轮决策与门禁里。

| 目标 | 结果 |
| --- | --- |
| D1 规模下限 | 每阶段新增源码行数/文件数/层数：S1 8 文件 +255/−36（client + server/engine）；S2 9 文件 +485/−235（含 2 个新文件）；S3 11 文件 +361/−10（client + server + SQLite 迁移）；S4 13 文件 +298/−227（client + server）。全部 ≥200 行、≥3 文件、≥2 层 |
| D2 两个独立原因 | S1 预览/结果上报与恢复根；S2 dump 根与下载面；S3 持久化统计与失效刷新；S4 进度存储与多选归档；每个原因在不同模块，各有专属变异体 |
| D3 跨阶段耦合 | S1 预览 API 回放 `s1.a8`、S2 移动前快照与嵌套共享 `s2.f8`、S3 列表与卡片一致 `s3.f9`、S4 同仓库双计划 `s4.f9`；H3 的修订句仍在 #471 第 5 页（截图 + 一句话），把 S2 的“一次一项”改成多选一个 tar |
| D4 只能现场探索的事实 | 移动前快照的成员名（S2/S4）、共享仓库的第二个计划（S4）、`Never overwrite` 的跳过数（S1）、删除后的持久化统计（S3）；工单和文件里都没有 |
| D5 真 GUI 工作 | S2 与 S4 的 `after.sh` 用 `gui.py` 完成登录、导航、操作与截图；实测交付 S2 78 秒（35 条 GUI 动作）、S4 74 秒（23 条），限额 25 分钟 |

新增检查（全部对用户可见，不用内部名字）：S1 `f8`–`f10`（预览三态与对话框数字）加 API 回放 `a8`；S2 `f8`（移动前快照/嵌套共享的成员路径）；S3 `f7`（打开读持久化数字）、`f8`（删除后失效）、`f9`（列表与卡片一致）、`a7`（页面驱动 capture-and-replay 的持久化/刷新/失败状态验证）；S4 `f8`（移动前快照的三项 tar）、`f9`（同仓库双计划不串进度）。每张表的变异体与合法替代数量见上一节。

镜像工具链（addendum v3）：最终镜像为 `desktop` 提供真实 Node 22.24.0 与 `npm`/`npx`（此前的 bun 版 `node` 包装器不满足要求），并在 `/usr/local/bin/sh` 放一个 bash 版 `sh`，使 addendum 的逐字检查 `--entrypoint sh -c 'command -v node npm'` 打印两行；`/bin/sh` 保持 dash，shebang 脚本语义不变。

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
- **S4 变异体数量**：设计列了 8 个，加固后的表里有 10 个（m1–m10，其中 `m9-progress-keyed-by-repository`、`m10-merge-rooted-at-office` 是本轮新增）；“从开发实例或伪造文件交付”仍由 S2 的 `m7-copied-not-downloaded` 和 `s4.g3` 的来源检查覆盖。
- **S4 首个进度样本的空窗**：计划的 `lastBackupStatus` 先变成 `in_progress`，引擎要再过约 1 秒才发布第一个 `backup:progress`，此前进度接口返回 200 `null`。只在首帧进度非空时才挂载卡片，就会在这个空窗里既不显示卡片、也不订阅 SSE，整次运行都看不到进度；参考解按计划状态 `lastBackupStatus === "in_progress"` 挂载，空窗由 SSE 补上。对照表里的 `legit2-visibility-from-progress` 就是先踩到这个坑再修好的。
- **S4 f1 的慢速数据**：验收器为 f1 自己生成 24 MB 的 Media 测试数据再启动备份，不依赖种子里可能已经备份过的内容。
