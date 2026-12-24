# cuagui-mealie-001 — Mealie 多阶段全栈 GUI 任务

本任务基于真实开源项目 [mealie-recipes/mealie](https://github.com/mealie-recipes/mealie)
（AGPL-3.0-only 许可），在一个持续演进的 FastAPI + SQLAlchemy + Vue 3 / Nuxt 家庭食谱与
膳食计划应用上连续完成三个阶段的需求。评测采用 Harbor 多步骤任务
（`multi_step_reward_strategy = "final"`），只有三个阶段全部通过才算成功。

## 阶段

| 阶段 | 目录 | 上游 PR | 需求 |
| --- | --- | --- | --- |
| S1 `s1-calendar-feed` | `steps/s1-calendar-feed` | #8461 | 家庭膳食计划私有 iCal 日历订阅：管理者开启/关闭/重置 token，公开 feed 支持餐类型、备注、每类开始时间与 IANA 时区查询参数，RFC 5545 输出；Planner 页面提供日历订阅对话框并显示编码所选选项的 feed URL |
| S2 `s2-week-entries` | `steps/s2-week-entries` | #8836 | 整周膳食条目（`endDate` 为起始日 +6 天、校验与过滤、`include_week_entries`、any-day 规则、iCal 整周全天花块并修订 S1 定时事件规则）；创建卡片食谱、通过导入页导入 Downloads 中的导出包、录入两条整周条目 |
| S3 `s3-order-persisted` | `steps/s3-order-persisted` | #8749 | 持久化的餐次顺序 `position`：创建/移动/改期时维护顺序，`PUT /api/households/mealplans/reorder`（204/422/409），Planner 编辑视图拖拽卡片保存顺序并跨日移动，按最终图片顺序排好周一餐次 |

每个阶段都包含：`solution/`（参考实现与 `after.sh` GUI 交付脚本）、`tests/`（验证器）以及
`environment/tickets/<阶段>/` 中 1280×800 的工单截图。工单第一页只写目标、用户规则与交付请求，
所有交付值只出现在后续图片中（先在聊天附件中被拒绝或更正，再给出最终 mock-up 或卡片照片）。

## 运行方式

- 环境镜像由 `environment/Dockerfile` 构建：包含 Python 3.14 + uv 虚拟环境、Node 24 + pnpm、
  预安装的 `frontend/node_modules`、Chromium、桌面栈（Xvfb + fluxbox + `gui.py`）、
  静态 vendored 的 `seed-data.tar` 与 `priya.password` 种子（`environment/seed/seed.py` 与
  `backdate.py` 保留为一次性生成 provenance）、工单与 root-only 验证资产。镜像构建后无需外网。
- `task.toml` 定义三个阶段 `[[steps]]`，每步有健康检查（`sh /opt/cua/step-start.sh <阶段>`）
  和收集钩子（`cua_trajectory.py stop` + `collect-handover.sh`）。应用是单进程
  `python -m mealie`，在 `127.0.0.1:7745` 同时提供 API 与已构建的 SPA，数据与 JWT 密钥持久化在
  `/app/data`（`mealie.db`、`.secret`、`.session_secret`）。
- 代理以 `desktop` 用户工作，只能通过桌面（`gui.py` / 截图 / 浏览器窗口）与工单交互；应用与
  数据目录归 `app` 用户（0600/0700），浏览器 profile 归 `gui` 用户通过 `session.sh` 持久运行。
- 验证器在独立环境中运行：恢复 `handover/`（每步开始时清空），在提交源码的副本与交付数据或
  原始 S0 夹具上离线构建 SPA、启动私有实例，用 root-only 的种子密码登录并检查
  F/R/D/O/U/G/H 七个维度。

## 目录

```
environment/        镜像定义、工位种子（seed.py）、浏览器会话、工单图片、验证资产
steps/<stage>/      solution/（参考实现与 after.sh 交付）、tests/（验证器：plan/checks/verify/test.sh）
authoring/          设计文档（DESIGN.md、FAIRNESS.md、CLOCK.md、chain.json、P0_GATE.md）、
                    工单渲染源（tickets/render.py）、测量脚本与结果、对照运行记录、FINAL_DONE
task.toml           Harbor 任务定义
task_spec.json      任务规格（阶段、契约、反绕过、回归门禁与实测）
STATUS.md           逐阶段决策记录与各 Phase gate
```

## 本地验证

- 上游构建/测试/迁移的 P0 实测命令与输出见 `authoring/DESIGN.md` §1.5、`authoring/measurements.txt`
  与 `/data/cuasw/cache/logs/mealie-*`。P3 静态种子重建镜像（`sha256:93a08f01...`）在
  `--network none` 下验证：pytest rc=0（179 s，`[100%]`，16 个 LDAP skip）、vitest rc=0（9 s，
  55 文件 / 602 测试）、pristine 服务启动与登录成功、Playwright smoke rc=0，见
  `mealie-p3-newimage-proof.log`。**Probe review（codex-1）后的当前最终镜像**
  `cuagui-mealie-001:final`（`sha256:2dc64ab2f5b1355f35be5f819caf1244f1b11056d7b0f97eabbedebed113132e`，
  10,160,812,258 bytes，created 2026-12-20T13:50:00.955395764+08:00）由
  `docker build --no-cache` 在 heavy-build 锁下重建（`mealie-final-build-nocache.log`，
  2026-12-20T05:37:53Z–05:51:54Z，exit=0，412 s；`environment/` 与静态种子未变，仅 verifier
  检查与对照候选在镜像外更新）；新镜像 inspect 见 `mealie-pr1-newimage-inspect.log`，桌面用户
  `docker run --rm --user desktop --entrypoint sh cuagui-mealie-001:final -c 'command -v codex node npm'`
  输出 `/usr/local/bin/codex`、`/usr/local/bin/node`、`/usr/local/bin/npm`（`probe_rc=0`；
  `codex-cli 0.175.0`、`v24.24.0`、`11.21.3`；stderr 有 `WARNING: failed to clean up stale arg0
  temp dirs: Cross-device link (os error 18)` 但 rc=0），记录于
  `mealie-pr1-newimage-codex-check.log`。新镜像隔离/网络/nltk 探针（`--network none`，
  2026-12-20T22:19:17–22:19:20Z）见 `mealie-pr1-newimage-isolation.log`：desktop 读取
  `/app/data`、`/opt/verifier`、`/home/gui`、`/opt/cua-ref`、`/tests` 等全部被拒（rc=1），
  越网 curl rc=6/7、TCP/DNS blocked，nltk rc=0，`isolation_rc=0`；此前旧镜像的隔离/nltk
  证据见 `mealie-isolation-probe-p3.log`。
- **Probe review（codex-1）**：Codex probe 1 job 为
  `/data/cuasw/jobs/cuagui-mealie-001/cuagui-mealie-001-codex-1`（trial
  `cuagui-mealie-001__BxhCDQA`，final=0，steps 0/0/0，正常完成，无超时/relay/空转录）。逐项
  分类 23 个失败检查：**17 个 (a) 真实失败**（其中 16 个来自 SUMMARY 分隔符 `·`（U+00B7）
  而非工单 QA 契约 `:`；1 个 S3 `reorder-contract` 返回 204 而非契约要求的 409）、**2 个 (c)
  级联**（S2/S3 `tables-preserved`，均由 `delivered-feed-live` 断言抛错后未清理
  "Live edit check" 行引起）、**4 个 (b) 验证器假阴性**（S2/S3 `ui-week-planner` 假定参考布局
  的周块 New 按钮且新建对话框默认开启；S3 `delivery-gui-actions` 要求 S2 中键盘输入 zip 文件名
  与两个搜索词，但 QA 只要求经导入页文件选择器导入）。完整分类表、证据与已知假阴性模式排查
  在 `STATUS.md` `## Probe review (codex-1)`。
- **probe 修复与新增合法候选**（仅修 (b) 与级联卫生；未放宽任何 (a) 检查或 R 门；所有 mutant
  仍为 0）：三段 `delivered_feed_live` 的 POST 后断言包在 `try/finally` 中确保清理；S3
  `gui_trace_s2` 去掉 3 个过特定输入字符串，改为保留 8 个 S2 输入值与 `clicked >= 15`，并以
  Chromium History 中存在 `127.0.0.1:7745` `/create/zip` 导入页访问作为输入形式无关的导入证据；
  S2/S3 `ui_week_planner_and_recipes` 改为先点已交付周条目 `Nani's Lemon Dal` 断言更新对话框
  whole-week 开关开启，再通过可见 `New` 打开新建对话框检查开关存在、两次切换复位且在保存前确保
  开启（不假定周块自带 New 按钮或默认 ON）。新增合法候选（均 mimic Codex 设计且期望 1.0）：
  S2 `legit_codex_click_import`（文件选择器指针点击导入）、S2/S3 `legit_codex_planner_ui`（顶部
  周条目卡片 + 日列 New 默认关闭的前端布局）、S3 `legit_codex_no_recipe_search`（S3 只做 planner
  拖拽、不做全局搜索输入）。`authoring/FAIRNESS.md` §9 与 `STATUS.md` D4 记录声明澄清；未新增
  用户需求。
- **对照实验全量重跑两遍**（当前最终镜像 `sha256:2dc64ab2...`，heavy-build 锁下经
  `run-controls-locked.sh`；runner 日志 `mealie-controls-all.log`，两遍表
  `authoring/CONTROLS.md`，原始目录 `/data/cuasw/cache/mealie-controls/<pass>/<stage>/<variant>/`）：
  每遍 58 个候选，16 个 1.0（oracle + 每阶段 3/5/5 个 legit）、42 个 0.0，0 个不符；pass1
  开始 2026-12-20T07:57:41Z、最后候选结束 11:59:40Z，pass2 开始 11:56:02Z、最后候选结束
  15:58:44Z；合并 `summary.tsv` 共 116 行（32 × 1.0，84 × 0.0，0 bad），`DONE` =
  2026-12-20T15:58:44Z，finish marker `/data/cuasw/cache/mealie-controls-full.finish`。旧
  `93a08f01` 对照证据归档于 `/data/cuasw/cache/mealie-controls/archive/pre-probe1-93a08f01/`。
- GUI 交付时间（`authoring/DELIVERY_TIMES.md`，s3-oracle 参考链，当前最终镜像）：pass1 s1
  19 actions / 2.3 s / 52 s（4.5 %），s2 136 / 18.2 / 218（8.3 %），s3 38 / 7.5 / 80（9.3 %），
  合计 193 / 28.0 s / 350 s / 8.0 %；pass2 s1 19 / 2.3 / 51（4.6 %），s2 136 / 17.9 / 219
  （8.2 %），s3 38 / 7.5 / 80（9.3 %），合计 193 / 27.7 s / 350 s / 7.9 %。每阶段 ≥10 GUI
  actions，远低于 25 min。
- 范围（`mealie-scope-recheck.log`）：S0 98,778 行 / 932 文件；S1 540 行 / 11 文件 / 3 层；
  S2 676 / 24 / 3；S3 377 / 13 / 3。
- Harbor：`/root/.local/bin/harbor run -p . -a oracle|nop --job-name <名字> -n 1`，通过
  `authoring/controls/run-harbor-locked.sh`（host gate + heavy-build 锁）串行执行四个 job
  （两次 oracle、一次 nop、一次新镜像 fresh-build oracle；后者任务副本在
  `/data/cuasw/cache/mealie-final-task` 并 pin 镜像）。链日志
  `/data/cuasw/cache/logs/mealie-harbor-pr1-chain.log`，finish 文件
  `/data/cuasw/cache/mealie-harbor-pr1.finish`。已完成并核对：
  - `/data/cuasw/jobs/cuagui-mealie-001-pr1-oracle-1`（trial
    `cuagui-mealie-001__VHzae4H`）：root `result.json` `n_completed_trials=1`、
    `n_errored_trials=0`，`oracle__adhoc` mean 1.0，三阶段 reward `[1, 1, 1]`，checks
    25/25、35/35、42/42，`trial.log` 35 行无 `exited with code`；
  - `/data/cuasw/jobs/cuagui-mealie-001-pr1-oracle-2`（trial
    `cuagui-mealie-001__hLwSTai`）：root `result.json` `n_completed_trials=1`、
    `n_errored_trials=0`，`oracle__adhoc` mean 1.0，三阶段 reward `[1, 1, 1]`，checks
    25/25、35/35、42/42，`trial.log` 34 行无 `exited with code`；
  - `/data/cuasw/jobs/cuagui-mealie-001-pr1-nop-1`（trial
    `cuagui-mealie-001__KvygGtG`）：root `result.json` `n_completed_trials=1`、
    `n_errored_trials=0`，`nop__adhoc` mean 0.0，三阶段 reward `[0, 0, 0]`，checks
    8/25、9/35、10/42，`trial.log` 34 行无 `exited with code`；
  - `/data/cuasw/jobs/cuagui-mealie-001-pr1-freshbuild-oracle`（trial
    `mealie-final-task__j94Tct8`，任务副本 `/data/cuasw/cache/mealie-final-task` pin
    `[environment] docker_image = "cuagui-mealie-001:final"`，即当前 no-cache 重建镜像
    `sha256:2dc64ab2...`）：root `result.json` stats `n_completed_trials=1`、
    `n_errored_trials=0`，`oracle__adhoc` mean 1.0，三阶段 reward `[1, 1, 1]`，checks
    25/25, 35/35, 42/42 pass，与 cached oracle 相同；launcher log start `2026-12-20T20:45:25Z`，heavy lock
    acquired `2026-12-20T23:10:52Z`，job exit 0 `2026-12-20T23:33:00Z`，`trial.log` 31 lines, 0 hits for `exited with code`。
  四个 job 的 `trial.log` 均无 `exited with code`，三阶段 `verifier/report.json` 的
  `isolation-offline` 均通过。完整 job path、`result.json`、reward 与 `trial.log` 汇总在
  `authoring/FINAL_DONE` 与 `task_spec.json` 的 `harbor_runs`。
## 评分与反绕过

七个维度全部通过时 `reward = 1`：F（新行为）、R（S0 既有测试未修改且通过）、D（磁盘/数据保持）、
O（升级、离线构建与重启）、U（权限与可见性隔离）、G（GUI 交付证据）、H（防绕过审计）。
每个阶段在 `tests/plan.py` 中列出具体检查。反绕过要点：最终构建从 pristine S0 夹具起、不携带
交付值；提供的文件带内容 token，必须经应用往返；Chromium History 数据库必须存在且下载目标仅在
`/home/gui/Downloads/`；改动行的 `updated_at` 必须落在该步 gateway activity window 内；直接写
store、直接 API、CLI、复制 handover、修改测试或硬编码交付值的候选均得 0。详见
`authoring/FAIRNESS.md`、`authoring/DESIGN.md` 与 `authoring/FINAL_DONE` 的 Anti-cheat evidence。

## 许可

上游 Mealie 采用 AGPL-3.0-only；任务镜像与源码分发遵守 AGPL-3.0（保留上游 `LICENSE` 与源码获取
说明）。许可证与来源链记录在 `authoring/chain.json`、`authoring/DESIGN.md` §0 与本文件。
