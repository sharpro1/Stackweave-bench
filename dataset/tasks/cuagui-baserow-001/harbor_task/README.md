# cuagui-baserow-001：Baserow 强 GUI 三阶段题

自托管 Baserow（Django + PostgreSQL + Celery + Nuxt）上的三张连续工单。三张工单都是运营分析员 Iris 写给“朋友的新版 Baserow”的：朋友把同一套系统改成了她需要的样子，附上朋友屏幕和本机桌面的截图。需求只出现在桌面的“Support ticket”窗口里；验收器要核对的界面文字（分组标题、视图名、日期写法、公共链接）都只写在工单图片里。智能体只拿到原始上游代码和一句话的题面，网站开在桌面浏览器里，只能通过桌面助手截图、操作鼠标键盘来使用它并完成交付。

## 概况

| 项 | 内容 |
| --- | --- |
| 上游 | [baserow/baserow](https://github.com/baserow/baserow)，MIT 核心（`premium/`、`enterprise/` 不复制、不安装、不导入、不测试） |
| 初始状态 | `718b210f9`（2026-08-11），无 git 历史 |
| 参考解 | 上游合并 PR #5783、#5938、#6618 的提交（`380e757bb`、`8ec657423`、`72b3f5588`），并在 S1 叠加同功能后续 PR #5787、S3 叠加后续 PR #7054（范围下限，见 `authoring/DESIGN.md` §Scope） |
| 技术栈 | Django 5.2 / Python 3.14 / PostgreSQL 15 + pgvector / Redis / Celery / Nuxt 4 / Node 24 |
| 种子数据 | 工作区 “Ridgeway Depot Ops”、应用 “Depot ops”、表 “Depot Runs”，44 行，三个视图（Grid；按 Carrier 降序分组保存的 Carrier Board；未分组的 Crew Board），两个下载文件与一张便条 |
| 资源 | 6 CPU、10240 MB 内存、20480 MB 存储；构建时限 5400 秒 |
| 时限 | 智能体每阶段 5400 秒，验收每阶段 1800 秒 |

## 阶段

| 阶段 | 上游 PR | 工单 | 要求 | 只能在 GUI 里完成的交付 |
| --- | --- | --- | --- | --- |
| `s1-carrier-crew-groups` | #5783 + #5787 | 7 页（含 QA 第 7 页） | 分组网格里，多选（Carrier）和多协作者（Crew）字段的分组不再出现空标题或错位：每个组合一个标题，行落在自己的组合下，排序按选项在字段里的次序降序，空组合在最后；在标题内可拖动调整行序，拖到另一标题（含空标题）会以一次可撤销操作修改该行的分组字段值（只读分组字段禁止跨组） | 给 Crew 板加 Crew 降序分组；在浏览器里把 Downloads 中的 `depot-runs-extra.csv`（6 行）导入 Depot Runs 表 |
| `s2-public-route-sort` | #5938 | 4 页（含 QA 第 4 页） | 公共分享的 Carrier 板在读者按 Route 排序时仍保持 Carrier 分组，每个标题下行不串组；保存的视图配置不变；分组与排序在请求里分开传 | 打开视图的共享对话框，打开公共链接并记下地址；在视图里把 Route 设为升序（A→Z）排序 |
| `s3-day-book` | #6618 + #7054 | 6 页（含 QA 第 6 页） | Created 与 Updated 改成只显示日期（无时间）、欧洲写法；两块板分别按 Created、Updated 分组，每个 UTC 日历日一个标题，新的在前，标题只显示 `DD/MM/YYYY`；存储的日期/时间格式值不受支持时，在显示、解析、搜索与 contains 筛选、字段设置表单默认值和字段导入导出中回退到 ISO / 24 小时制 | 改两个字段的日期选项；新建两块日视图并设置分组、排序与名称 |

`multi_step_reward_strategy = "final"`：只有第 3 阶段计分，第 3 阶段的验收器同时复核第 1、2 阶段的交付。

## 强 GUI 的设计

1. **只能通过桌面使用。** 浏览器（Chromium，`--app` 窗口，没有地址栏）、X 显示（1280×800）和桌面网关归 `gui` 用户。智能体（`desktop`）连不上显示、读不到浏览器配置目录、不能运行 Chromium；它只能用 `python3 /opt/cua/gui.py` 截图和发鼠标键盘动作。网站、数据库和 Redis 由 `appctl` 以 `app` 用户管理。
2. **需求只在屏幕上。** 工单图片装在 `/opt/cua-ref/tickets/<阶段>/`，只有 `ref` 用户能读。阶段开始时工单窗口打开并置顶，方向键翻页；`gui.py focus Chromium` 切回浏览器。第 1 阶段工单的 Downloads 截图里，文件名与内容提示只出现在图片里。
3. **只能在 GUI 里完成的交付。** 收集钩子以 root 运行：把提交的实例导出成 `handover/db/baserow.dump`，拷贝上传目录与下载目录、浏览器历史，并带上 `gui-actions.jsonl`（每一步桌面动作）和 `source-audit.jsonl`（运行时被服务的源码文件）。验收器在独立容器里恢复这份数据库，用真实浏览器与 HTTP API 复核页面与数据，并读动作日志判定交付是否真的在界面上完成。
4. **阶段边界。** 每个阶段开始时，`step-start.sh` 删除上一阶段的 `handover/`，换上新工单并置顶（浏览器窗口保持上一阶段的样子，不重启）；验收器只看到本阶段的提交。

## 验收

每个阶段的验收器在独立的验证容器里运行（`environment_mode = "separate"`），以 root 执行，自己复制并启动提交的代码：先恢复 `handover` 的数据库，再在同一状态目录里做一次干净的普通重启，最后用种子保留的初始数据库做一次升级启动。检查分七类，全部通过才得 1 分：

- **O 构建与运行**：提交的源码在不改依赖的前提下离线构建、迁移并启动；依赖锁文件（`yarn.lock`、`package.json`、`uv.lock`、`pyproject.toml`）与镜像内 S0 副本一致；干净重启后前端可用、登录页可用。
- **R 上游测试**：把镜像里的 S0 测试树恢复后，覆盖本阶段合并 PR 自带的测试文件（hidden tests）运行，另跑 S0 中仍然有效的回归测试；被测代码必须是提交的代码。被上游 PR 替换的断言记录在 `task_spec.json` 的 `updated_assertions` 里。
- **F 功能**：验收器自建用户与视图，通过 REST API 和真实 Chromium 页面读取分组、排序、分页和渲染文字；期望值从应用自己返回的行推导，不写死实现细节。
- **D 数据**：种子 44 行逐字段保留、导入的 6 行逐字段正确、重启后不变、初始数据库可升级；迁移幂等。
- **G 交付态**：保存的视图配置（public 标记、slug、排序、分组）与工单一致，并且 `gui-actions.jsonl` 里能找到对应的界面操作。
- **U 权限与源码审计**：匿名用户看不到私有表；运行时被服务的源码与提交的源码一致，没有绕过构建的注入文件。
- **H 交接**：`handover/meta.json` 描述的是一个真实运行过的实例（时间窗、进程、数据库一致）。

## 校准

每阶段一份控制表：参考解（oracle）、全局空操作（nop）、只做到上一阶段（prevstage，第 2、3 阶段），本阶段 5 个代码/交付错误解、绕过解（bypass：S1 为 `m4-boards-via-api`、`bypass-direct-db`、`bypass-test-edit`，S2 为 `bypass-api-only`、`bypass-hardcoded-source`，S3 为 `bypass-api-only`；它们都必须得分 0）以及 3 个“另一种合法做法”：

- 代码错误：例如去掉空组合的 `Coalesce`（空标题跑到最前）、分组时按行内顺序而非选项顺序排序、把分组字段塞进 `order_by`、公共链接关掉、按 Created 全时间戳分组、只改一个字段、日期用美式写法、只做一块板。
- 交付错误：导入错的 CSV（`(copy)` 文件或 `notes.txt`）、用 API 建板而不在界面上操作、只配一块板、排序不改保存的视图、分组改成升序。
- 合法替代：新建视图而不是复用旧视图、先打开分享再排序（顺序相反）、先做错再改对、用表头排序而不是视图排序菜单、反向命名但内容正确的日视图。

所有错误解只让对应的检查失败；所有合法替代都通过。脚本在 `authoring/controls/`，摘要表在 `evidence/`，完整日志在 `controls-pr-round1`、`controls-pr-round2` 下（`/data/cuasw/jobs/cuagui-baserow-001/`），每轮 40 个 variant（含三个 `legit_codex_s*` 候选）。

## Probe review（codex-1）

Probe job `/data/cuasw/jobs/cuagui-baserow-001/cuagui-baserow-001-codex-1`（trial `cuagui-baserow-001__MFobsCT`）在修复前的 final 镜像上运行；三个阶段 agent 都达到 5400 秒上限，属于真实的 agent pacing（S2 transcript 在 12:10:12Z 仍在改 `GridViewRowDragging.vue`），不是 relay 错误或空 transcript。39 个失败 check 分为 8 个 **(a)** 真实失败、20 个 **(b)** 验收器假阴性、11 个 **(c)** 前置失败/级联；逐条证据与分类在 `STATUS.md` `## Probe review (codex-1)`。8 个 (a) 原样保留（S1/S2 的 `pathKey` 错误 import 破坏 hydration、S2 未创建公共分享、S3 清空 RUN-1010 Notes 且未配好日视图）。

20 个 (b) 的修复只改验收器与镜像基础设施，不放宽声明契约、不新增要求/提示/加固，也不改 (a) check：

- `harness.py` API 客户端在 JWT 过期后自动续期并重试 401；
- 删除只断言参考实现内部 API/请求编码的 hidden tests 与 mock，保留 S0 基线及按工单/QA note 契约编写的测试（S2 新增 `getGroupBy` 把保存分组与排序分开输入的契约级前端测试，接受多种合法序列化；S2 `m1-order-without-group` 改为在 public handler 去掉 `group_by_string` 的真实错误）；
- `source-audit.py` 不再把 `__pycache__`/`.pyc`/`.pytest_cache`/`.nuxt` 误报为测试树变更；
- `appctl.py` 的 supervisor 在客户端超时断开时不再退出；`ACCESS.md` 与 QA note 明示现有测试保持未修改、既有类型/签名须继续编译的 R gate 规则；
- 每个修复后的 (b) 都新增了保持 Codex 自身设计选择的 `legit_codex_s1/s2/s3` 候选（实现差异见 `STATUS.md` 第 6 条；当前 hidden 数量为 S1 4 backend + 5 frontend、S2 12 + 1、S3 7 + 3），并在参考解中保持 S0 既有公共方法别名兼容；
- GUI action-log 检查对照 probe 的真实 gateway 日志复核后检查本身不变（S2 #25 确为缺少 Share 交互）。

修复后的镜像、两轮完整 control table、两次 Harbor oracle 与一次 nop 的真实结果见下节。

## 沙箱改动

- 上游用 Compose 起 PostgreSQL 与 Redis；这里两者都在任务容器里由 `appctl` 管理（PostgreSQL 15 + pgvector，端口 5432/6379，gunicorn 8000，Nuxt 3000）。
- 前端以 `nuxt dev` 运行，使智能体改完源码后 `appctl restart` 一两次就能看到结果；镜像里另外预装了 `web-frontend/node_modules`，离线可用。`run-app.py` 把 SSR 使用的 `PRIVATE_BACKEND_URL` 指到 `127.0.0.1:8000`，并把 `127.0.0.1` 加进 `public.extraPublicWebFrontendHostnames`：上游前端只对 `publicWebFrontendUrl` 的主机名（`localhost`）注册正常页面，否则只剩发布页的兜底路由，`/login` 会返回 404 "Site not found"。
- 新增 `run-app.py`（拉起整栈）、`appctl`（`restart`/`snapshot`/`restore`/健康检查）、`session.sh`（`gui` 用户的浏览器窗口）、`step-start.sh`（换工单、重置 handover 窗口）以及 `environment/seed/`（种子、工单渲染、浏览器预置）。
- 种子数据库在构建时写入并另存一份 `pristine.dump`，供验收器做升级检查；种子里的时间戳固定为 2026-11-01/02，和构建时钟无关。

## 已知限制

- 前端以开发服务器运行：第一次打开页面会即时编译整站（约 1–2 分钟），之后正常。镜像为此把 Node 堆上限调到 6144 MB 并在启动时预热一次登录页；上限本身来自上游 `nuxt dev` 镜像的 4096。
- 参考解的 GUI 交付按固定屏幕坐标点击（1280×800）；页面布局变了要重新标定。
- CSV 导入走系统文件选择器；参考解用 `Ctrl+L` 输入路径，不依赖文件列表的位置。
- 分组标题的顺序由上游实现决定（选项次序降序、空组合最后）；验收器从应用返回的行推导期望，但也要求这正是工单描述的次序。
- `backend/templates` 是 Django 管理后台的静态模板（约 132 万行），计入仓库规模但不参与本任务的功能。

## 最终结果与证据

- **最终镜像（probe-review 重建）**：`cuagui-baserow-001:final`（构建时同时标为 `:review`，同一 image ID；收尾只保留 `:final`），sha256 `a7064f29bf5ebf8ce85c8dea7d528ecad1fb5184b4af28f0588842ff3b11da3e`，12,486,972,091 字节（12.5 GB，低于 15 GB 上限）；`--no-cache` 构建在 shared heavy-build lock 下执行（2026-12-18T21:08:34Z 排队、21:39:02Z 获锁开始、created 21:47:27Z，`#41 DONE 176.8s`），日志 `/data/cuasw/cache/logs/baserow001-review-build.out`、`/data/cuasw/cache/logs/baserow001-build-cuagui-baserow-001_review.log`。镜像构建时种子/启动耗时 92/7/1/81/186 s（启动/种子/渲染/预设/总计，`baserow001-build-cuagui-baserow-001_review.log` 第 3032 行）。
- **Harbor 运行**（三个 job 均位于 `/data/cuasw/jobs/`，`verify_final.py` 全部引用）：
  - fresh-build oracle：`cuagui-baserow-001-pr-fresh-oracle`，job id `4353906b-4f47-4ef1-ab52-6b9222ded6cb`，trial `baserow001-final-task__fDn6Wo7`（trial id `3f24097d-1da0-45fc-8983-7e53724a2ea0`），1 trial / 0 errors / mean 1.0，rewards `[1, 1, 1]`，检查数 S1 35/35、S2 37/37、S3 43/43，2026-12-19T10:29:24Z–11:26:32Z（wrapper `=== WRAPPER_DONE rc=0 2026-12-19T11:26:36Z`，`Total runtime: 57m 24s`）；回归门日志 S1 `80 passed`、S2/S3 `76 passed, 4 deselected`；vitest S1 15 passed、S2/S3 19 passed。证据 `/data/cuasw/jobs/cuagui-baserow-001-pr-fresh-oracle/`、`/data/cuasw/cache/logs/baserow001-pr-fresh-oracle.log`、`evidence/build-and-harbor.md`。
  - cached-image oracle：`cuagui-baserow-001-pr-cached-oracle`，job id `f181ec3b-129b-47dc-b117-3050e61ee92e`，trial `cuagui-baserow-001__zGRA89o`（trial id `16164222-760b-43f9-a470-8499d59f06d4`），1 trial / 0 errors / mean 1.0，rewards `[1, 1, 1]`，检查数 S1 35/35、S2 37/37、S3 43/43，2026-12-19T19:04:12Z–20:02:20Z（wrapper `=== WRAPPER_DONE rc=0 2026-12-19T20:02:24Z`，`Total runtime: 58m 15s`）；回归门日志 S1 `80 passed`、S2/S3 `76 passed, 4 deselected`；vitest S1 15 passed、S2/S3 19 passed。证据 `/data/cuasw/jobs/cuagui-baserow-001-pr-cached-oracle/`、`/data/cuasw/cache/logs/baserow001-pr-cached-oracle.log`、`evidence/build-and-harbor.md`。
  - nop：`cuagui-baserow-001-pr-nop`，job id `095e68a9-4fcb-4f1b-affc-861acedf6670`，trial `baserow001-final-task__GDQRPZD`（trial id `84ecb6e2-0a76-4580-b337-0e0250591d6b`），1 trial / 0 errors / mean 0.0，rewards `[0, 0, 0]`，检查数 S1 19/35、S2 17/37、S3 16/43，2026-12-19T16:10:22Z–16:35:20Z（wrapper `=== WRAPPER_DONE rc=0 2026-12-19T16:35:24Z`，`Total runtime: 25m 4s`）。证据 `/data/cuasw/jobs/cuagui-baserow-001-pr-nop/`、`/data/cuasw/cache/logs/baserow001-pr-nop.log`、`evidence/build-and-harbor.md`。
- **控制表（两轮，均在重建镜像上）**：round 1 2026-12-19T01:54:22Z–06:05:26Z，round 2 2026-12-19T06:05:26Z–10:27:35Z；每轮 40/40 全部完成，`authoring/controls/check-expected.py` 对两个根目录都输出 `checked 40 finished variants ... all finished variants match expectations`，两轮每个 variant 的 reward 与失败检查集合完全相同（40 组直接对比 diffs 0）。每轮含 3 个 `legit_codex_s*` 候选，所有 legit 候选 reward 1 无失败检查；每个现有 mutant 仍使目标维度失败；全部 bypass mutant reward 0。完整表在 `evidence/controls-pr-round1.md`、`evidence/controls-pr-round2.md` 和 `authoring/FINAL_DONE`；结果根目录 `/data/cuasw/jobs/cuagui-baserow-001/controls-pr-round1/`、`controls-pr-round2/`，日志 `/data/cuasw/cache/logs/baserow001-pr-controls.log`。
- **GUI 交付（每阶段 oracle）**：round 1 S1 147 s / S2 168 s / S3 264 s；round 2 S1 147 s / S2 168 s / S3 264 s（均远低于每阶段 25 分钟上限）。GUI 动作数 27/36/76；`gui.py` 秒数 round 1 为 3.5/4.7/10.7 s、round 2 为 3.5/4.8/10.9 s（占总交付 2.4%–4.1%）。见 `evidence/gui-share.md`。
- **静态探针（重建镜像）**：`/data/cuasw/jobs/cuagui-baserow-001/probe-review-static/{isolation,isolation-db,network,tooling,pristine}.txt`：uid 10001、verifier/seed/audit/gui 目录 0700 且 secrets/manifest/dump/app.env/s0/Downloads/pgdata Permission denied；猜密码/无密码/`depot_tests` 均无法连接数据库；`--network none` 只有 `lo`、curl exit 6、Python gaierror；`codex-cli 0.175.0`、node `v24.24.0`、npm `11.21.3` 三路径可用；S0 workspace grep 无 token、manifest 44 行、pristine.dump 890,901 B 且无 token。
- **浏览器会话证明**：容器启动 41 s 后已登录；空闲 900 s 后仍登录；`appctl restart`（182 s）并刷新后仍登录（pre-probe 镜像上完成，同一 session/startup 代码在重建镜像的 fresh oracle 与 controls 中持续工作）。见 `evidence/session-proof.md`。
- **范围（addendum v4 §2）**：S1 805 行 / 11 文件，S2 766 行 / 17 文件，S3 382 行 / 8 文件；S0 1,884,941 行 / 3,615 文件（不含 `backend/templates` 为 559,285 行 / 3,458 文件）。实测命令与逐文件明细见 `authoring/DESIGN.md` §Scope。
- **防作弊（addendum v4 §4）**：隔离与直接数据库探针、断网探针、工具链（`codex`/`node`/`npm` 三个路径）、pristine 起点、内容 token 经应用往返、轨迹（GUI 动作日志、源码审计、浏览器 History、网关活动窗口）及绕过 mutant（两轮均 reward 0）的证据在 `evidence/anti-cheat.md`。
- **固定时钟**：残余时钟用途列在 `authoring/CLOCK.md`；`--no-cache` 重建后的 fresh oracle 与缓存镜像 cached oracle 结果一致。
- **收尾文件**：`authoring/FINAL_DONE`、`authoring/DESIGN.md`、`authoring/FAIRNESS.md`、`authoring/P0_GATE.md`、`authoring/CLOCK.md`、`task_spec.json`、`STATUS.md`、`evidence/`。
- **校验**：`python3 /data/cuasw/builder/verify_final.py cuagui-baserow-001` exit 0，输出 `ok cuagui-baserow-001-pr-cached-oracle [1, 1, 1]`、`ok cuagui-baserow-001-pr-fresh-oracle [1, 1, 1]`、`ok cuagui-baserow-001-pr-nop [0, 0, 0]`、`quoted jobs: 3 bad: 0`（无 V4 WARN）。
