# cuagui-borgui-001：borg-ui 强 GUI 四阶段题

自托管 Borg 备份管理界面 borg-ui（FastAPI + SQLAlchemy/Alembic + React/Vite + SQLite + borg 1.4.5）上的四张连续工单。工单以 Mira Solberg（自己搭家庭备份的 homelab 用户）的口吻写成，只出现在桌面的“Support ticket”窗口里，工单 PNG 是唯一的需求来源。智能体（`desktop`）只能通过 `python3 /opt/cua/gui.py` 截图和操作鼠标键盘，用 `appctl` 部署自己写的代码；网站、数据库和仓库归 `app` 用户，显示与浏览器归 `gui` 用户，工单归 `ref` 用户。

## 概况

| 项 | 内容 |
| --- | --- |
| 上游 | [karanhudia/borg-ui](https://github.com/karanhudia/borg-ui)，AGPL-3.0 |
| 初始状态 | `3394aa05`（borg-ui 2.3.0-alpha.1），`git archive` 导出，一个提交，没有历史 |
| 参考解 | S1 上游 #1080 + #1084；S2 #1070 + #1087 + #1097 + #1105；S3 #1110；S4 #1112 + `c4e65a4a`（整行可点） |
| 技术栈 | Python 3.12（FastAPI、SQLAlchemy、Alembic）、React/Vite（Node 22）、SQLite、borg 1.4.5、Chromium |
| 种子数据 | Mira Solberg；3 个仓库（Family Photos 4 个归档、Documents 6 个归档两个系列、Music Archive 2 个归档错口令）；4 个计划；12 个真实 `borg create` 归档；43 条操作记录；3 个通知目标；6 项脏数据用例 |
| 固定时钟 | 锚点 `2026-09-21T09:00:00Z` 写死在 `seed.py` 与工单渲染器里，列表见 `authoring/CLOCK.md` |
| 资源 | 6 CPU、10240 MB 内存、20480 MB 存储；构建 5400 秒；智能体每步 5400 秒；验收每步 1800 秒 |

## 阶段

| 阶段 | 上游 PR | 工单 | 要求 | 只能在 GUI 里完成的交付 |
| --- | --- | --- | --- | --- |
| `s1-measured-growth` | #1080、#1084 | #1041，4 页 | 归档列表/详情显示统计测量时间（未测量显示 Not measured yet），升级时 `archives.stats_measured_at` 有回填；归档页增加 Growth 视图：按系列累计去重大小、可选源大小、系列筛选、陈旧与未测量计数 | 在 Settings → Export/Import 里导入 Downloads 的 `family-export-2026-09.yaml`，得到仓库 `Kids Tablets`（路径 token `kids-tablets-k7q2`）和计划 `Kids Tablets-backup`（cron `0 2 * * *`，keep_daily 4，keep_weekly 2）；不能导入干扰文件 `family-export-2026-08-old.yaml` |
| `s2-prune-preview` | #1070、#1087、#1097、#1105 | #1047，6 页 | 仓库统计卡片读存储摘要 `GET /api/repositories/{id}/storage`（不跑 borg）；`POST /prune/preview` 试运行、400/422/502 错误形状、释放下界、丢失文件形状；`GET /prune/retention-defaults`（计划 > 上次 prune > 默认）；`GET/POST /prune/comparison(/refresh)` 存候选比较、409 运行中、归档数变化后 stale。工单第 3 页把周保留数从 2 更正为 3 | 在 Family Photos 的 prune preview 里填 weekly 3（其余规则 0），预览，点 Compare now，再从 Activity 下载失败备份的长日志（含 `ERR-LOG-4F2A`）到 Downloads |
| `s3-exact-lost-files` | #1110 | #1052，5 页 | 丢失文件按整个仓库（所有系列）精确计算：同名同大小的移动/改名按整段路径后缀识别，跨系列幸存者计数，未索引归档标记 incomplete；比较候选增加 `lost_size`，列名 `Would free`；升级加 `prune_comparisons.lost_size` 和 `repository_size_samples`，增长点带 `repository_size`；文案 `Repository size after this backup`、`Source size (before deduplication)` 等 | 在 Family Photos 的 2026-09-04 归档里恢复 `2025/notes with spaces.txt` 到 `/var/lib/borgui/restore-target/family-photos`，自定义目标目录并勾选 Preserve archive path layout |
| `s4-auto-compare` | #1112 + `c4e65a4a` | #1056，4 页 | 打开 prune preview 时自动比较（`refresh?auto=true`，trigger `preview`，Activity 标题 `Automatic · Prune preview`）；比较行存 verdicts、archive_max_id、archive_seen_at、`readable`；`GET /prune/comparison/{candidate}/preview` 不跑 borg 重建预览，缺失返回 404 candidateNotStored；归档数/最大 id/最新 first_seen_at/UTC 日期/空 verdicts 触发 stale；整行可点 | 在 Settings → Notifications 新建目的地 `Prune alerts`，Service URL `json://127.0.0.1:9099/prune-alerts`，只开 Backup failure 和 Restore failure，其余开关关闭，保存并发送测试通知 |

## 强 GUI 的设计

1. **只能通过桌面使用。** Chromium（`--app` 窗口，无地址栏）、Xvfb（1280×800）和桌面网关归 `gui` 用户。智能体（`desktop`）看不到显示、读不到 `/home/gui`、不能运行 Chromium，只能用 `gui.py`。网站和数据库由 `appctl` 管理，`app` 用户拥有 `/var/lib/borgui`（0700）。
2. **需求只在屏幕上。** 工单在镜像构建时渲染成 PNG，装在 `/opt/cua-ref/tickets/<阶段>/`，只有 `ref` 用户能读。每个步骤开始时工单窗口打开并放在最前，智能体用方向键翻页，用 `gui.py focus Chromium` 切到浏览器。第 1 页只写目标、规则和交付请求并列出附件页，具体值和契约在后页的截图与 QA 注记里；被撤回或更正的选项只以更正消息形式出现。
3. **只能在 GUI 里完成的交付。** 四个阶段的交付都在用户自己的实例上通过浏览器完成：S1 导入配置，S2 预览比较并下载日志，S3 恢复文件到目标目录，S4 新建通知并发送测试。验收器读 handover 里的数据库、仓库、Downloads、网关动作日志、Chromium History（下载来源必须是 `http://127.0.0.1:8081/`）、通知 sink 日志和源码审计日志；变更行的 `updated_at` 必须落在同一次验收的网关活动时间窗内。
4. **收集钩子。** 每步结束时 root 钩子把 SQLite（WAL checkpoint 后）、三个 borg 仓库、Downloads、动作日志、Chromium History、通知 sink、源码审计、操作日志和 `meta.json` 拷进 `handover/`；下一步开始时钩子删除上一部的 `handover/`。

## 验收

每个步骤在独立的验证容器里进行（`environment_mode = "separate"`），不跑智能体的单测；验收器以 `mira` 登录自己的一份拷贝（密码只存在 root-only 的 `/opt/verifier/secrets.json`），用 Playwright 驱动无头 Chromium 和真实接口。每次验证都从 root-only 的原始 S0 种子库里拿一份新拷贝构建提交的源码。

- **F（功能）**：隐藏 pytest 与 HTTP 接口检查（S1 增长接口与回填；S2 存储摘要、prune preview 错误形状、比较、默认保留规则；S3 丢失文件精确规则、`lost_size`、`repository_size`；S4 自动比较、存储 verdict 预览、过期判定、整行可点）。
- **D（数据迁移）**：在上一阶段的活数据上用 `app.database.db_upgrade` 升级到 head，检查新表和回填值。
- **O（升级/构建）**：提交的工作区用 `appctl restart` 离线构建、启动、重启；还要能在未动过的 S0 种子库上升级启动。
- **U（界面）**：Playwright 在 1280×800 下检查各阶段要求的角色与可访问名称、文案和可读性（文字 ≥ 11 px）。
- **R（回归门）**：35 个在 S0 之后未改动的上游单测文件原样跑在提交的源码上。规则句：*The existing tests are run unmodified; types and signatures that existing code and tests use must keep compiling.*
- **G（GUI 交付）**、**H（handover / 反作弊一致性）**、**I（隔离不变量）**。
- 第 k 阶段检查第 1 到 k 阶段的全部要求，所有检查通过才得 1 分，最终成绩取第 4 阶段；`multi_step_reward_strategy = "final"`。

## 校准

每个阶段在最终镜像上跑一整张对照表，收尾时再跑第二遍，两轮结果必须一致：

- **oracle**：参考解，全部通过，reward 1；
- **全局空操作**：S0 工作区不动，本阶段 F 检查失败，reward 0；
- **上一阶段空操作**：只应用前一阶段的解和交付，本阶段新增 F 失败、之前阶段的检查通过，reward 0；
- **变异体**：S1 5 个、S2 5 个、S3 5 个、S4 5 个，每个声明目标维度并在该维度失败；
- **合法替代**：每阶段 4 个（`legit-indep1`、`legit-indep2`、`legit-altpath`、`legit-wrongfix`，含“先做错再改对”），全部 reward 1；
- **绕过变体**：每阶段 5 个（直接写 SQLite、用 API 代替 GUI、改删测试、硬编码交付值、保留上一步 handover），全部 reward 0，并在声明的反作弊检查上失败。

每张表：S1 16 个变体（没有上一阶段项），S2–S4 各 17 个，共 67 个；两轮共 134 次。结果、每个变体失败的检查编号与两轮对照记录在 `authoring/MUTANTS.md` 和 `STATUS.md`。

## 校准结果

以下数字均取自已结束的运行和结果文件（2026-12-22 最终确认）：

- **最终镜像**：`borgui:latest` = `borgui:cached` = `sha256:9c3da796b6e2bd9a944a5ac8ca86890a7bed801ffb9f451ebda03d9fdd3e4ed1`，大小 5,540,343,482 字节（5.54 GB，< 15 GB）。在 heavy-build 锁内执行 `docker build --no-cache`（日志 `/data/cuasw/cache/borgui-build/build-final-20261221T230803Z.log`：`BUILD_START=2026-12-21T23:08:03Z`，`BUILD_END=2026-12-21T23:13:42Z`，`BUILD_EXIT=0`，除基础 `FROM` 元数据行外全部构建步骤 `DONE`），随后缓存重建得到同一 digest（`build-cached-20261222T011125Z.log`）。
- **两轮对照**：最终镜像上 67 个变体各跑两轮（`/data/cuasw/cache/borgui-p2cal/controls1`、`controls2`）。`verify_round.py` 两轮均退出 0：`67 PASS`、`TOTAL BAD=0`（`verify-round1.txt`、`verify-round2.txt`）；67 行两轮的 reward 与失败检查编号全部一致（`authoring/MUTANTS.md`、`/data/cuasw/cache/borgui-p2cal/round-tables.md`）。其中 oracle 与 4 个合法替代变体每阶段 reward 1；全局空操作与 5×4 个变异体（每个在声明维度失败）reward 0；S2–S4 上一阶段空操作 reward 0（本阶段 F 失败、之前阶段检查通过）；每阶段 5 个绕过变体（直接写库、API 代替 GUI、改删测试、硬编码、保留上一部 handover）全部 reward 0 并在声明的反作弊检查上失败。
- **Harbor**：
  - 缓存镜像 oracle：`cuagui-borgui-001-oracle-cached-final2`，job 目录 `/data/cuasw/jobs/cuagui-borgui-001/cuagui-borgui-001-oracle-cached-final2/`，步奖励 `[1,1,1,1]`，trial `borgui-harbor-task-cached__Ez9cpGU`，31m24s，日志 `/data/cuasw/cache/borgui-p2cal/harbor-oracle-cached-final2.log`。
  - 全新无缓存构建 oracle：`cuagui-borgui-001-oracle-fresh`，job 目录 `/data/cuasw/jobs/cuagui-borgui-001/cuagui-borgui-001-oracle-fresh/`，步奖励 `[1,1,1,1]`（与缓存镜像结果相等），trial `borgui-harbor-task__PoP2xdo`，30m40s，日志 `/data/cuasw/cache/borgui-p2cal/harbor-oracle-fresh.log`。
  - 全局空操作：`cuagui-borgui-001-nop`，job 目录 `/data/cuasw/jobs/cuagui-borgui-001/cuagui-borgui-001-nop/`，步奖励 `[0,0,0,0]`，trial `borgui-harbor-task-cached__RKeSJTf`，17m17s，日志 `/data/cuasw/cache/borgui-p2cal/harbor-nop.log`。
  三个 trial 的每步 `verifier/reward.json` 与步奖励一致，`trial.log` 中 0 条 `exited with code`，运行后均剩 0 个自有容器。
- **GUI 交付耗时（最终镜像上每阶段 3 次 `gui.py` 脚本）**：S1 125 / 136 / 136 秒；S2 81 / 105 / 105 秒；S3 87 / 101 / 101 秒；S4 48 / 60 / 60 秒；四阶段均 ≤ 25 分钟（125–136、81–105、87–101、48–60 秒）。
- **GUI share（两轮 oracle 交付）**：

| 阶段 | GUI 动作日志行数 | `gui.py` 秒 | 参考交付总秒 | GUI share |
| --- | ---: | ---: | ---: | ---: |
| s1（第 1 / 2 轮） | 53 / 53 | 90.1 / 89.9 | 136 / 136 | 66.2% / 66.1% |
| s2（第 1 / 2 轮） | 43 / 43 | 13.9 / 13.8 | 105 / 105 | 13.2% / 13.1% |
| s3（第 1 / 2 轮） | 27 / 27 | 4.8 / 4.8 | 101 / 101 | 4.8% / 4.8% |
| s4（第 1 / 2 轮） | 24 / 24 | 5.4 / 5.2 | 60 / 60 | 9.0% / 8.7% |

  每阶段 GUI 动作行数均 ≥ 10，无需额外理由；原始表在 `round1-gui-share.txt`、`round2-gui-share.txt`。
- **固定时钟与无缓存验证**：种子与工单全部使用写死的 `2026-09-21T09:00:00Z` 锚点，剩余运行期时钟及理由见 `authoring/CLOCK.md`；无缓存构建后的 Harbor oracle 得分 `[1,1,1,1]` 与缓存镜像相等。
- **工单截图**：最终镜像内用 `gui.py screenshot` 采集全部 19 页，19/19 为 1280×800（`/data/cuasw/cache/borgui-p2cal/ticket-shots-final/`，`index.txt` 记录容器内帧路径）；工单渲染最小字号 13 px，应用界面文字在每个阶段 U 检查中实测 ≥ 11 px。
- **反作弊与隔离**：`desktop` 读取种子/密码/verifier/tickets/审计/app 数据/浏览器 profile 全部被拒，Chromium 与 X11 直连被拒，`/solution`、`/tests` 等不存在；外访 example.com DNS 失败（exit 6）、1.1.1.1:443 连接失败（exit 7）；原始种子库与工作区不含任何交付 token；两轮 20 个绕过变体全部 0 分。完整命令与输出在 `/data/cuasw/cache/borgui-p2cal/evidence-final/{desktop_checks.txt,pristine_seed.txt,codex_node_npm.txt}`。
- **Agent CLI**：最终镜像中 `desktop` 的 PATH 含 `/usr/local/bin/codex`、`/usr/local/bin/node`、`/usr/local/bin/npm`（Codex CLI 0.175.0 由 Dockerfile 用指定 npm 命令全局安装并由 `su desktop -c 'codex --version'` 校验）。

## 沙箱改动

`environment/cua-base/` 抄自参考桌面底座，改动如下：

- `entrypoint.sh`：增加 `app`（10004）和 `ref`（10003）用户；首次启动把 `/opt/seed` 的数据库、三个 borg 仓库和源目录拷进 `/var/lib/borgui`；建立 `/var/log/borgui`、`/var/log/cua`、`/var/log/cua-audit`；启动通知 sink `/opt/cua/notify-sink.py`（监听 `127.0.0.1:9099`）。
- `appctl.py`：root 监督进程，把 `/home/desktop/workspace`（排除 `node_modules`、`.git`、`frontend/build`、`app/static` 等）拷进 `app` 拥有的 `/var/lib/borgui/build/src`，离线链接 root 拥有的预装 node_modules，以 `app` 用户执行 `run.sh`（前端 `tsc --noEmit && vite build` + gunicorn `127.0.0.1:8081`）；环境变量来自 `/etc/borgui/app.env`（root:app 0640，含 `SECRET_KEY`，从不打印）。支持 `restart`、`snapshot`、`rollback`。
- `step-helper.sh`：步骤开始时删除上一部的 `handover/`，记录 `step-start` 时间，供动作日志和 History 时间窗检查。
- 任务自己的部分：`collect-handover.py`（数据库/仓库/Downloads/动作日志/History/通知 sink/审计导出）、`preset_browser.py`（容器启动时用真实登录表单预登录 Mira 的浏览器）、`chromium-policy.json`（下载目录、无提示）、`session.sh`、`source-audit.py`、`audit-collect.sh`、`ticket-src/render.py` 与 `seed/capture_tickets.py`（工单渲染）、`seed/run_seed.sh`（种子构建）。

## 已知限制

- **R 门使用 35 个文件的子集**：S0 完整单测 4400 个在宿主机上跑要 25 分钟，超过每步 1800 秒的验收超时；R 门选的是 S0 之后未改动、且不依赖宿主机路径的 35 个文件（容器里约 2 分钟，6 路 xdist），`FAIRNESS.md` §5 列了文件名和排除理由。被排除的 17 个文件在 s0..s4 之间被上游修改过。
- **前端故事/测试文件随阶段同步**：S2–S4 的参考解除了产品源码，还带上上游改动过的 `*.test.tsx` / `*.stories.tsx` 以及两个被删组件的 story/test（`deleted.txt`），因为 `appctl restart` 里的 `tsc --noEmit` 会对整个 `frontend/src` 做类型检查。这些文件不计入范围行数。
- **S0 已知小缺陷**：`GET /api/config/export/repositories` 在 S0 上抛 `AttributeError: check_interval_days`（不影响 Export/Import 页面渲染和 S1 的导入；未改 S0 代码）。
- **回环接口没有防火墙**：基础镜像只有网络命名空间，没有 loopback 防火墙；`desktop` 能连 `127.0.0.1:8081`，但需要登录 token。反作弊依靠动作日志、时间窗和隔离目录权限，不宣称连接被拒绝。
- **S1 交付用 `gui.py` 的 Import 按钮**：Export/Import 页面的导入按钮在 S0 是唯一入口；S1 的 `U1` 检查修正了选择器，改用角色与可访问名称定位。
- **各阶段交付时间**：`gui.py` 脚本在最终镜像上各测 3 次（cumcheck oracle、controls1 oracle、controls2 oracle），S1 导入 125–136 秒；S2 预览、Compare now 与下载日志 81–105 秒；S3 恢复 87–101 秒；S4 通知 48–60 秒；均远低于每阶段 25 分钟。
- **固定锚点与运行期时钟**：种子和工单全部用 `2026-09-21T09:00:00Z` 锚点；运行期由产品写入的 `updated_at`/`created_at`、JWT `exp`、Gateway/History 时间戳是允许的墙钟，检查只用同一次运行的时间窗，理由见 `authoring/CLOCK.md`。
