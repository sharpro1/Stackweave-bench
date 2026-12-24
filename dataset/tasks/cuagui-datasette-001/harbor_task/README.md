# cuagui-datasette-001：Datasette 强 GUI 三阶段题

《The Estuary Ledger》的数据记者 Nadia Rahman 维护报社的 “City Trees” Datasette 实例：一个 SQLite 库
`trees.db`（街道树调查、物种表、种植点、巡查记录）加 `/home/desktop/workspace` 里的 Datasette 源码。
三张连续工单要求她把调查组的季节文件导入成表、把树列表里的数字 id 换成可读的名字、再把巡查表里
重复的巡查人姓名/单位折叠进现有的 `inspectors` 列表并加上外键。工单只出现在桌面的 “Support ticket”
窗口里（PNG，只有 `ref` 用户能读），工单图片是需求的唯一来源。智能体（`desktop`）只能通过
`python3 /opt/cua/gui.py` 看屏幕、点鼠标、敲键盘，用 `appctl` 让 root 监督进程以 `app` 用户重建并启动
实例；`gui` 用户拥有显示、窗口管理器和浏览器。

本文件按 `/data/cuasw/ref/stackweave/README.md` §5.1 的布局写成中文。构建状态：完成（P0–P3 全部
通过各自的门，P4 为 agent 工具补丁后复跑）。最终镜像 `cuagui-datasette-001:p4`
（`sha256:1c087ebcd7db051eaa1c574f225974d3c50f65a9395e93b7ee6acfcfdd112486`，4,538,753,956 字节）：
Harbor oracle 为 1.0（三步全 1），nop 为 0.0；34 行对照表在两轮里逐行一致。数字与证据路径
见 `STATUS.md` 的 Phase gate 和 `authoring/FINAL_DONE`。`:p4` 与 `:p3` 的差别只有 `node`/`npm`
和 `@openai/codex@0.175.0`（探针的 Codex 安装需要它们，见“沙箱改动”）。

## 概况

| 项 | 内容 |
| --- | --- |
| 上游 | [simonw/datasette](https://github.com/simonw/datasette)，Apache-2.0 |
| 初始状态 | `302f60aa7d7493cc32a9a1c3d7850ed785864480`（上游 #3152 之后），`git archive` 导出，一个提交，没有历史 |
| 参考解 | 上游 #3160（S1，`67830a56`）、#3165 + #3163（S2，`079bfb5b`）、#3225 的 extract 部分（S3，重建为 `1c5a82cd`） |
| 技术栈 | Python 3.11、Datasette 源码树、SQLite、Chromium、Xvfb 1280×800、fluxbox、Pillow 网关 |
| 种子数据 | 12 个物种、6 个种植点、240 棵树、320 条巡查、6 名巡查人；`survey_2024.csv` 1,480 行 8 列（301,607 字节） |
| 资源 | 6 CPU、10240 MB 内存、20480 MB 存储；镜像构建 7200 秒，智能体每步 5400 秒，验收 S1/S2 2400 秒、S3 3000 秒 |
| 阶段 | `s1-season-file`、`s2-readable-trees`、`s3-inspector-list`，`multi_step_reward_strategy = "final"` |

上游测试基线（P0 在 `/data/cuasw/upstream/wt-test` 用 `/data/cuasw/cache/ds-venv/bin/python -m pytest
-q -n 8 -p no:cacheprovider --timeout=300` 实测，日志 `/data/cuasw/cache/ds-test-s0.txt` … `ds-test-s3.txt`，
2026-12-16 用同一命令复跑，计数一致）：

| 标签 | 结果 | 时间 |
| --- | --- | --- |
| s0 | 4493 passed，342 skipped，5 xfailed，13 xpassed，156 subtests | 30.13 s |
| s1 | 4511 passed，353 skipped，5 xfailed，13 xpassed，156 subtests | 29.79 s |
| s2 | 4569 passed，354 skipped，5 xfailed，13 xpassed，157 subtests | 38.85 s |
| s3 | 4680 passed，354 skipped，5 xfailed，13 xpassed，158 subtests | 38.22 s |

S3 的 extract 测试单独跑：111 passed，6.09 s（`/data/cuasw/cache/ds-test-extract-s3.txt`）。

## 阶段

| 阶段 | 上游 | 工单 | 要求 | 只能在 GUI 里完成的交付 |
| --- | --- | --- | --- | --- |
| `s1-season-file` | #3160 | Season file，3 页 | 建表对话框能从 Downloads 选 CSV/TSV（文件选择器、拖入或粘贴框），首行给列名；任意大小的文件按批次 POST 到 `/<db>/<table>/-/insert`（`{"columns": [...], "rows": [[...]]}`），整批 201、超过 `max_post_body_bytes` 413 且该批不落库；引号字段保留逗号、`""` 与换行；错误宽度的行 400 带行号 | 用建表对话框导入 `/home/gui/Downloads/survey_2024.csv`，表名 `survey_2024`；交付证据是应用日志里有序的 2xx POST（`/trees/-/create` 后 `/trees/survey_2024/-/insert`）、Chromium History 访问过 `/trees` 与 `/trees/survey_2024`、以及本步的动作日志有输入事件 |
| `s2-readable-trees` | #3165（含 #3163） | Readable trees，4 页 | 表页有 “Set label column” 动作；对话框给 Default / 某列 / 模板三选，模板替换 `{column}` 并保留 `{{` `}}`，保存后表格使用该标签；保存的标签对该表自己的行链接和所有指向它的外键单元生效；重启、重建后仍在；保存的标签压过 `datasette.yaml` 的 `label_column`；该动作受 `set-label-column` 权限控制 | 在物种表保存 `{common_name}`，在种植点表保存 `{site_name} ({code})`；两个表页各有一条 2xx POST 到 `/-/set-label-column`，History 访问过两页 |
| `s3-inspector-list` | #3225（extract 切片） | Inspector list，6 页 | 巡查表的列菜单和表动作都能 “Extract columns”；预览先给出不同值、目标表、新行/空值数和问题；确认后把选中的列移入现有表、旧值匹配现有行（id 和 email 不变）、新值插入、源列换成指向目标表 `id` 的 INTEGER 外键；目标不是普通表、没有单一 INTEGER 主键、列类型不匹配或没有“恰好这些列”的唯一索引时 400 且不改动；一次事务；对话框里顺手设置目标表标签 | 把 `name`、`agency` 折叠进现有 `inspectors`（先按工单照片把单位写成 Parks / Water / Transport / Environment，空姓名的巡查归给 J. Whitfield，只新增 Rosa Klein 与 Daniel Okoro）；`inspections` 出现指向 `inspectors.id` 的外键；`inspectors` 标签 `{name} ({agency})`；物种标签按第 5 页改回 `{scientific_name}`；一条 2xx POST 到 `/trees/inspections/-/extract-columns`，History 访问过 `/trees/inspections` |

S3 的症状有两个原因，且只出现在附件图片里：单位有六种写法（`Parks`、`Parks Dept`、`Water Authority`、
`Transport`、`Transport Dept`、`Environment`），直接抽取会产生近似重复的巡查人；另有两条巡查的 `name`
为空，直接抽取会多出一个空姓名。两处都只在附件截图中可见，工单第 1 页不写值。

## 强 GUI 的设计

1. **只能通过桌面使用。** `gui`（10002）拥有 Xvfb（`:101`，1280×800）、fluxbox、Chromium（`--app` 窗口，
   没有地址栏）和 `gui_server`（127.0.0.1:8010，带日志）。智能体 `desktop`（10001）连不上显示、读不到
   `/home/gui`、不能运行 Chromium，只能用 `gui.py` 截图和操作鼠标键盘。`app`（10004）拥有 `/app/data`
   和构建目录，`appctl`（root 监督进程的客户端）是 `desktop` 触达实例的唯一方式。`ref`（10003）拥有
   `/opt/cua-ref` 下的工单。四个用户互相读不到对方的主目录。
2. **需求只在屏幕上。** 工单在构建时渲染成 1280×800 PNG，装在 `/opt/cua-ref/tickets/<阶段>/`，只有
   `ref` 能读；每次步骤开始时 `step-start.sh` 让工单窗口（feh）打开并放在最前，智能体用方向键翻页，
   用 `gui.py focus Chromium` 或 Alt+Tab 切回浏览器。第 1 页只写目标、规则和交付请求，并列出后面每一页
   的名字；所有交付值（新表名与形状、标签值、巡查人修正）只出现在附件截图里，QA 注记只写契约事实
   （路由、编码、字段、限额、事务），不写值。
3. **只能在 GUI 里完成的交付。** 实例是私有的：浏览器预登录为唯一操作员（`root`），会话 cookie 用镜像
   构建时生成、只存在 root-only 文件里的密钥签名；没有该 cookie 的请求 403，`app` 用户读不到数据文件，
   `desktop` 也读不到。每步结束时 root 钩子 `collect-handover.py` 把数据库（WAL checkpoint 后）、
   `app.log`/构建日志、本步的 `gui-actions.jsonl` 切片、Chromium History 访问记录、Downloads 清单、
   源审计日志和 `meta.json` 拷进 `/home/desktop/workspace/handover/`。验收器同时读应用日志的 2xx POST
   （路径与顺序）、History 里对相应页面的访问（时间窗与步骤对齐）和动作日志里的输入事件；三者缺一不算
   交付。开发实例、`file:`、`data:`、直接写库的文件都不算。
4. **会话与重启。** Chromium 的用户资料在 `/home/gui/.config/datasette-browser`，浏览器在容器启动时由
   `session.sh` 以 `gui` 打开；`appctl restart` 重建并以 `app` 启动实例，不碰浏览器资料和 cookie。
   15 分钟空闲、重启和重建后的会话仍有效（P1 在镜像上实测，结果记在 `STATUS.md`）。

## 验收

每个步骤在独立的验证容器里进行（`environment_mode = "separate"`），不跑智能体的单测。验收器：

- 读 `handover/` 的导出：库备份、日志、动作切片、History、`meta.json`；先检查交付证据，再检查数据。
- 把提交的工作区在预装依赖旁离线构建、以 `app` 启动（实例状态用 handover 里的库拷贝），跑本步的接口
  和界面检查，再重启读回；另在未动过的 S0 库上启动一次（升级检查）。
- 用 Playwright 驱动自己的无头 Chromium（`/usr/lib/chromium/chromium`，root-only 的
  `/opt/verifier/venv`）走每个对话框；S2 的标签对话框检查用验收器自己建的探针表，避免把参考交付的
  标签当成自己的保存结果。
- 最后把未改动的 S0 测试套件（`/opt/verifier/s0-tests`，减去 18 个上游阶段提交自己会改的断言）跑在
  提交的源码上。

检查分 F（本阶段功能）、R（初始状态与前阶段的回归）、D（数据）、O（构建/启动/重启）、U（隔离）、
H（handover 一致性）、G（GUI 交付）七类。第 k 阶段检查第 1 到 k 阶段的全部要求，每步检查数固定为
S1 19、S2 24、S3 31，所有检查通过才得 1 分，最终成绩取第 3 阶段。

## 校准

每个阶段在最终镜像上跑一张对照表（`steps/<阶段>/controls/run-controls.sh`，每个变体一个干净容器）：

- **oracle**：参考解，全过；
- **全局空操作（nop）**：S0 工作区不动，本阶段与交付相关的检查全失败；
- **上一阶段空操作（prevstage）**：只应用前面阶段的解和交付，本阶段新检查失败、之前阶段的检查通过；
- **变异体**：每阶段 5 个源码变异体，各自声明目标维度（F/D/G/H/O）并在该维度失败；另有
  `stale-handover`（见下）；
- **合法替代**：每阶段 2 个“另一个工程师”的写法（更换编码方式、交付路径或对话框字段），全部通过。

矩阵、每个变体声明的维度和预期失败的检查在 `authoring/controls.md`：34 行（S1 12、S2 11、S3 11），
在 `:p3` 镜像（任务逻辑与最终镜像 `:p4` 相同，差异只有 node/npm/Codex 层）上完整跑了两轮，68 份
`report.json` 全部 `execution_status: ok`，每行的 reward 与失败检查集合两轮完全相同（报告在
`/data/cuasw/cache/ds-jobs/p3/controls*/`）。参考解的 GUI 交付耗时
（两轮）：S1 31/32 秒、S2 60/60 秒、S3 68/68 秒，远低于 25 分钟的限额。

**“上一阶段的 handover 留在原地”** 这个变异体在本任务里只能做成驱动层变异体：收集钩子在每步
结束时从运行中的实例重建导出，智能体在浏览器里做不出“保留上一部导出”的状态。`run-one.sh` 因此支持
`prepare.sh`（收集钩子前运行）和 `no-collect`（跳过收集）；`stale-handover` 先收集一份完整导出，再把
检查读的四个 mtime 调早一小时并跳过真正的收集钩子，`previous-handover-cleared` 必须失败而内容检查
仍然通过。

## 沙箱改动

`environment/cua-base/` 抄自参考桌面底座，任务自己的改动如下（全部在镜像构建时）：

- `entrypoint.sh`：新增 `app`（10004，无登录）；把 `/opt/seed` 的 `trees.db`、`internal.db`、
  `datasette.yaml` 首次启动时拷进 `/app/data`（0700/0600，app 所有）；建 `/var/log/datasette`
  （root:app 0750）；以 `gui` 起 Xvfb、fluxbox、`gui_server` 和浏览器会话，以 root 起 `appctl`。
- `appctl.py`：root 监督进程。把工作区（排除 `.git`、`handover` 等）拷进 `app` 的构建目录，离线用
  `/opt/ds-venv` 的依赖以 `app` 启动实例；每次都从工作区重建，从不打印密钥。
- `step-helper.sh`：步骤开始时删除上一部的 `handover/`，写 `/var/lib/cua/step-start`（epoch 与 ISO），
  供动作日志和 History 的时间窗检查。
- 任务自己的部分：`collect-handover.py`（handover 导出）、`session.sh`（预登录浏览器）、
  `source-audit.py`/`audit-collect.sh`（源审计）、`ticket.sh`（工单窗口）、`healthcheck.py`；
  `environment/seed/` 的 `make_seed_data.py`、`make_survey_csv.py`、`seed_http.py`、`run_seed.sh`、
  `preset_browser.py`（种子全部通过应用自己的接口写入）；`authoring/tickets/render.py` 与
  `environment/ticket-src/`（工单渲染与截图）。
- P4 的 agent 工具：`environment/Dockerfile` 增加 `node:22-bookworm-slim` 阶段，复制 `node` 与 npm
  （`/usr/local/bin/npm`、`npx` 为 npm-cli.js 的符号链接），以 `desktop` 校验后全局安装
  `@openai/codex@0.175.0`。原因是探针的 Codex 安装步骤要求镜像里已有 `node`/`npm`，否则会尝试
  `apt-get install nodejs npm`，而 agent 容器没有外网；探针 1 因此在 agent setup 阶段退出
  （`STATUS.md` 决策 61/62）。该层不影响任务逻辑，p4 上重跑了 oracle 与 nop。

## 已知限制

- **文件大小与批次。** `survey_2024.csv` 固定为 1,480 行、301,607 字节，实例的
  `max_post_body_bytes = 262144`，所以导入必须至少分两批。客户端在 400/413 时会递归对半拆批，因此
  “一次性发整文件”本身不是缺陷（它仍会拆开并成功），对照表里没有这个变异体。
- **粘贴框交付不可达。** `gui.py write` → `gui_server` 每次最多接受 2000 个可打印 ASCII 字符加换行，
  300 KB 的 CSV 无法从智能体的键盘工具填进粘贴框；S1 的交付实际走文件选择器。工单允许“能做出同一张表
  的任何门”，检查只看 `/trees/-/create` 与 `/trees/<table>/-/insert` 的 POST、History 和动作日志。
- **S3 是 extract 的切片。** 取自 #3225 合并提交，只保留 extract 功能，不含 #3164/#3174 的混合
  FK/m2m 抽取和过滤建议；`authoring/chain.json` 记录了重组方式。
- **R 门禁的 18 个断言。** S0 测试套件在 s1/s2/s3 树上各有 2/18/18 个断言被上游阶段提交自己改掉；
  18 个 id 全部在 `environment/rgate_deselect.txt` 里声明，工作区与工单的 R 门禁句子给出同一列表。
- **`previous-handover-cleared` 是完整性检查。** 收集钩子每步重写导出，所以智能体无法让上一部的导出
  留在原地；该检查能发现收集失败或篡改，`stale-handover` 是驱动层变异体（见“校准”）。
- **种子值的可见性。** 巡查人的姓名、单位拼写和空姓名只出现在 S3 的附件截图里；种子库和工单都不可从
  `desktop` 读。截图在 P3 用参考构建生成，生成脚本记录在 `authoring/tickets/`。
