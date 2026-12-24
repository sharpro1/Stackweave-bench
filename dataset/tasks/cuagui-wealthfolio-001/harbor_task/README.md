# cuagui-wealthfolio-001 — Wealthfolio 多阶段 GUI 任务

本任务基于真实开源项目 [wealthfolio/wealthfolio](https://github.com/wealthfolio/wealthfolio)
（AGPL-3.0），在一个持续演进的 Rust + React/TypeScript 个人记账应用上连续完成三个阶段的需求。
应用以仓库自带的 Web 模式运行：`wealthfolio-server` 在 localhost 提供 `/api/v1` API 和构建后的
SPA，桌面上的 Chromium 窗口（由 `gui` 用户运行）是用户唯一的操作入口；浏览器以预置登录态访问
本地实例。评测采用 Harbor 多步骤任务（`multi_step_reward_strategy = "final"`），只有三个阶段
全部通过才算成功。

## 阶段

| 阶段 | 目录 | 需求 |
| --- | --- | --- |
| S1 `s1-rule-amount-conditions` | `steps/s1-rule-amount-conditions` | 支出分类规则支持金额条件：`amountOp`（`eq`/`gt`/`gte`/`lt`/`lte`/`between` 或 `null`）、`amountValue`、`amountValue2`；按金额绝对值匹配，缺少金额的活动不匹配带金额条件的规则，`between` 含两端；非法输入返回 4xx 且不落库，清空操作符时清除金额，非 `between` 清除 `amountValue2`；规则编辑器新增 Amount 选择器和金额输入，规则列表显示金额条件。GUI 交付：把 `Corner Market groceries` 改为金额 ≤ 150，新建 `Corner Market large orders`（`Greater than` 150、priority 60、Celebrations），重跑规则。 |
| S2 `s2-compact-spending-activity-list` | `steps/s2-compact-spending-activity-list` | 支出列表改为紧凑的按日分组视图：按应用时区（America/New_York）倒序分组，日标题含星期、日期、行数和日净额（混合币种不显示数字），列表显示有符号金额、`Filtered net` 与 `Selected net` 读数、行复选与批量操作栏、50 行分页无限滚动；搜索 API 返回 `net`（按币种、过滤零净额、多币种且汇率齐全时给出 `converted`）、`baseCurrency` 及每行 `netAmount`/`netAmountBase`；手动保存汇率后刷新转换器；CSV 导入修复细空格与符号解析。GUI 交付：从 Downloads 通过导入向导导入 Q3 信用卡 CSV（选择账号、映射列、复核、确认），在 Spending 页筛选 `Harborview` 并批量设为 `Home Improvement`。 |
| S3 `s3-exclude-spending-categories` | `steps/s3-exclude-spending-categories` | 排除支出类别：`GET/PUT /api/v1/spending/settings` 增加 `excludedCategoryIds`（持久化到 `app_settings` 的 `spending.excluded_category_ids`，存储时排序去重）；排除父类别级联到子孙，未知/过期 id 容忍，未分类永不被排除；拆分行的分配可单独排除；每行返回 `visibleSpendingAmount`，列表仍列出被排除行且列表 `net` 不变；汇总、报表、预算、洞察、热力图使用可见金额（覆盖 S2/S0 的“所有类别全额计入”规则）；类别编辑对话框新增 `Exclude from spending` 开关（父类别被排除时禁用并显示说明）、类别列表显示排除标记与计数。GUI 交付：在 `Client Meals` 自己的类别编辑对话框打开 `Exclude from spending` 并保存。 |

每个阶段都有：`solution/`（参考实现文件、`solve.sh`、`after.sh` GUI 交付脚本）、`tests/`（独立验证器）
以及 `environment/tickets/<阶段>/` 中的 1280×800 工单截图（第 1 页只写目标、用户规则和交付请求，
数值只出现在图片中，附件列表列出后续所有页面）。

## 运行方式

- 镜像由 `environment/Dockerfile` 构建（两阶段：`cua-desktop-base` 隔离桌面 + 任务阶段），
  包含离线 vendored Rust crates、预构建的 pnpm node_modules 与 S0 构建产物、Chromium、
  Playwright 验证器 venv、Codex CLI 和 node/npm（`desktop` 用户 PATH）。
- 种子数据通过应用自己的 API 写入，固定时间锚点 `SEED_ANCHOR_DATE = "2026-09-30"` /
  `SEED_ANCHOR_TS = "2026-09-30T16:00:00Z"`（`environment/seed/seed.py`）：一个人物
  Maya Lindholm，4 个账户、18 个持仓及 14 个月每日行情、285 条活动（含股息、费用、拆股、转账）、
  40 个使用中的支出类别、6 条分类规则、2 个目标。不访问行情提供方或插件网络；行情来自数据库中的
  种子历史。原始 S0 数据快照保存在镜像的 `/opt/wealthfolio/fixtures/pristine-s0.tar`，验证器每次
  从该快照开始。
- `task.toml` 定义三个 `[[steps]]`，每步有健康检查（`/opt/cua/step-start.sh <阶段全名>`）和收集钩子
  （`cua_trajectory.py stop` + `collect-handover.py`）；验证器在独立环境运行（`environment_mode = "separate"`）。
- 应用数据目录 `/app/data` 属于 `app` 用户且 0700；`desktop` 无法读取工单、`/home/gui`、Downloads、
  `/app/data`、`/opt/verifier` 或密钥；Chromium 只允许 `gui` 执行；没有已登录 cookie 的 API 请求返回 401；
  出站网络被禁（仅允许 127.0.0.1/localhost）。
- 代理用户（`desktop`）通过 `python3 /opt/cua/gui.py` 操作桌面，通过 `appctl restart` 部署构建。
  验证器读取 GUI 操作日志、源码审计日志、Chromium History 下载记录、应用请求日志和 handover 数据。

## 目录

```
environment/        镜像定义（Dockerfile）、cua-base（隔离桌面与 gui.py/appctl）、工位种子、工单、素材
steps/<stage>/      solution/（参考实现、after.sh GUI 交付、solve.sh）、tests/（验证器）
authoring/          设计文档、对照实验（mutants/legit/deliveries）、校准脚本、证据与结果
tests/              跨阶段静态检查
task.toml           Harbor 任务定义
task_spec.json      任务规格
STATUS.md           逐阶段记录、决策与 Phase gate
```

## 本地验证

- `authoring/calibrate.py --stage s1|s2|s3 --image <tag> --mode full|skip-build|skip-r <候选...>`：
  每个候选在一个全新容器中执行；对 s1 或纯 nop 候选，按阶段累积应用 solution、执行 `after.sh`、
  运行 collect 钩子和阶段验证器；对 s2/s3 的非 nop 候选（`skip-build`/`skip-r` 模式），先应用
  截至目标阶段的累积 solution 并只构建一次，再 `step_start` 目标阶段，恢复本批 oracle 上一阶段
  的交付数据快照（`appctl snapshot`/`rollback`），仅交付目标阶段的 GUI 步骤，然后 collect 并验证。
  两种路径产生语义相同的 stage handover 与验证结果（前一阶段交付已在快照中，GUI 窗口与
  动作日志只覆盖目标阶段）。候选结果、`report.json` 与交付计时写入 `authoring/results-p2-run<run>/<key>/`，
  验证器报告写入对应 `authoring/calibration-<stage>.json`。
- `authoring/tools/cal_batch.py <run>` 运行整批候选：一次获取宿主机 heavy-build lock 并在批次内保持，
  最多两个候选容器；候选实际构建命令由 `calibrate.py` 在本地串行锁上排队（一次只跑一个重型构建）；
  调度器先跑 oracle 以生成后续阶段依赖的快照（`snapshots/s1-delivered.tar`、`s2-delivered.tar` 与
  `*-handover.tar`），跳过已有 `report.json` 的候选（可断点续跑），并监控宿主机负载/内存/磁盘阈值。
  `authoring/tools/rebuild_summary.py <run>` 从各候选 `report.json`/`meta.json` 重建汇总；
  `authoring/tools/compare_cal.py` 逐行比较两遍结果，`authoring/tools/cal_report.py` 对照期望。
  两遍校准分别保存在 `authoring/results-p2-run1` 与 `authoring/results-p2-run2`，日志在
  `authoring/evidence/calibration/run1` 与 `run2`。
- 对照候选：`oracle`、`nop`（全局 no-op）、`nop:s1`/`nop:s1s2`（前一阶段 no-op）、每阶段 6 个 mutant
  （行为/绕过，声明目标维度）、`legit:*`（独立实现候选）、`delivery:*`（合法 GUI 交付与先错后改交付）、
  `mutant:stale-handover`（保留上一阶段 handover）、以及直接写数据库或调用 API 的绕过候选。
- Harbor：`/root/.local/bin/harbor run -p . -a oracle|nop --job-name <名字> -n 1`；
  `authoring/tools/harbor_job.sh` 在任务副本中注入 `[environment] docker_image`，用预构建镜像运行作业。

## 评分

七个维度全部通过时 `reward = 1`：F（新行为）、R（S0 回归）、D（磁盘/数据保持与迁移）、
O（捕获/重放的 API 契约，S2）、U（权限与可见性/可访问性）、G（GUI 交付证据）、
H（防绕过审计与 token 回传）。每个阶段在 `tests/plan.py` 中列出具体检查；`authoring/FINAL_DONE`
汇总最终校准、Harbor、镜像与防作弊结果。

## Harbor 结果

以下均来自已完成的 Harbor 作业（`result.json`，`completed=1`、`errored=0`；各 `trial.log` 无
`exited with code` 行；详见 `authoring/FINAL_DONE` 与 `authoring/evidence/final/harbor-jobs.txt`）：

| 作业 | 镜像 | trial | 阶段奖励 | 结果文件 |
| --- | --- | --- | --- | --- |
| `cuagui-wealthfolio-001-oracle-1` | `cuagui-wealthfolio-001:p2` | `task-cuagui-wealthfolio-001-orac__6zTzCB4` | `1 / 1 / 1` | `/data/cuasw/jobs/cuagui-wealthfolio-001/cuagui-wealthfolio-001-oracle-1/result.json` |
| `cuagui-wealthfolio-001-oracle-2` | `cuagui-wealthfolio-001:p2` | `task-cuagui-wealthfolio-001-orac__vQbfJ46` | `1 / 1 / 1` | `/data/cuasw/jobs/cuagui-wealthfolio-001/cuagui-wealthfolio-001-oracle-2/result.json` |
| `cuagui-wealthfolio-001-nop-1` | `cuagui-wealthfolio-001:p2` | `task-cuagui-wealthfolio-001-nop__SKyD9Cp` | `0 / 0 / 0` | `/data/cuasw/jobs/cuagui-wealthfolio-001/cuagui-wealthfolio-001-nop-1/result.json` |
| `cuagui-wealthfolio-001-fresh-oracle-1` | `cuagui-wealthfolio-001:final` | `task-cuagui-wealthfolio-001-fres__pJQP3Zt` | `1 / 1 / 1` | `/data/cuasw/jobs/cuagui-wealthfolio-001/cuagui-wealthfolio-001-fresh-oracle-1/result.json` |

最终镜像 `cuagui-wealthfolio-001:final` 以 `docker build --no-cache` 全量重建，
sha256 `07cacb5df90ee38d46882d7ca949fda2dd385f5f3628ff2b4d6fdc809b3cdc8c`，13,210,568,308 字节
（13.2 GB）；`fresh-oracle-1` 在该镜像上运行，奖励与缓存镜像的 `oracle-1`/`oracle-2` 相同。

## 反作弊与隔离要点

- **纯净起点**：验证器只信任镜像中的 pristine S0 快照，交付值（规则名、金额、CSV token、
  类别 id 等）不出现在 S0 数据或源码中。
- **内容 token**：提供的 CSV 携带 `K7Q2`/`P3D9`/`T8W1`/`M4R8`/`V2N7` 等 token，检查要求应用
  通过导入流程回传这些值，手写替代或直接塞数据库会失败。
- **轨迹与会话**：GUI 操作日志（`/var/log/cua/gui-actions.jsonl`）、源码审计日志
  （`/opt/cua-audit`）、Chromium History 下载记录、应用请求日志和 SQLite 行的 `updated_at`
  窗口共同验证交付确由 GUI 完成；修改受保护路径、无 GUI 操作或行变化没有匹配活动都会使阶段失败。
- **固定时钟**：种子使用固定锚点常量，检查不依赖墙钟；剩余运行时时钟用途及原因列在
  `authoring/CLOCK.md`。
- **范围下限**：每个阶段参考实现的改动超过 300 行源码（阶段文件相对上一阶段状态实测：S1 601 行/14 文件（上游 PR 为 594 行，交付的参考表单多 7 行无障碍标签）、S2 4063 行/42 文件、S3 840 行/35 文件），S0 源码树 416,327 行。

## Probe 复查（codex-1）

Codex 探针作业：`/data/cuasw/jobs/cuagui-wealthfolio-001/cuagui-wealthfolio-001-codex-1`
（trial `cuagui-wealthfolio-001__5SPztEz`，`result.json`：completed=1、errored=0、平均奖励 0.0、
无 exception；三个阶段奖励 S1 `1/1/1/0/1/1`（U 失败）、S2 `0/1/0/0/0/1/1`（F/D/O/U 失败）、
S3 `0/1/0/0/0/1`（F/D/U/G/H/R 中 F/D/U/G/H 失败、R 通过），详见 STATUS.md 中逐检查分类表）。

分类结果（16 个失败检查，无 (c) 级联）：

| 检查 | 阶段 | 类别 | 依据摘要 |
| --- | --- | --- | --- |
| s1.u1 | S1 | (a) 真实失败 + (b) 已修复 | Codex 在 `between` 下把第一个输入仍标为 `Amount value`，缺少 QA 注明的 `From` 标签（真实失败）；检查中额外的 `Includes both ends.` 提示文本未出现在任何页面/QA，已删除（假阴性）。 |
| s2.f1 | S2 | (a) 真实失败 | 中性 `TRANSFER_OUT` 的 `netAmount=0.0`，违反 QA “including neutral transfers and income; 0 only when no cash moved”。 |
| s2.f2 | S2 | (b) 已修复；残留 (a) | 计数正则不允许 `/` 两侧空格，而 S0 语言包与工单截图均为 `3 / 181 transactions`，属假阴性，已放宽为 `\s*/\s*`；修复后 Codex 仍因多币种 `Filtered net` 丢失分币种读数而真实失败。 |
| s2.f4 | S2 | (b) 已修复 | 同上计数正则假阴性；修复后通过。 |
| s2.f5 | S2 | (b) 已修复；残留 (a) | 计数正则假阴性已修复；修复后仍因勾选后复选框可访问名未变为 `Deselect transaction`（S0 已有该文案，QA 明确要求）而真实失败。 |
| s2.u1 | S2 | (b) 已修复；残留 (a) | 计数正则与字面 `Net` 标签断言均为假阴性（参考实现只把 `Net` 放进 `sr-only`，QA 只要求显示日净额）；已改为不依赖呈现方式的 `_signed_present`/`_day_header_has_net`。修复后 Codex 混合币种日标题仍显示 `-50.00 USD, -50.00 EUR`，违反“多币种不显示日净额”，真实失败。 |
| s2.u2 | S2 | (b) 已修复；残留 (a) | 计数正则假阴性已修复；仍因 `Deselect transaction` 可访问名回归真实失败。 |
| s2.d1 | S2 | (b) 已修复 | 计数正则假阴性；修复后通过。 |
| s2.o1 | S2 | (b) 已修复；残留 (a) | 计数正则假阴性已修复；仍因复选框标签不切换导致第二次点击取消选中、批量栏不出现而真实失败。 |
| s3.f1 | S3 | (a) 真实失败 | Codex `category-form.tsx` 的 zod schema 遗漏 `excludeFromSpending`，保存时总走删除分支，UI 保存后设置从未持久化。 |
| s3.f2 | S3 | (a) 真实失败 | `analytics/service.rs` 对被完全排除的活动仍无条件增加计数（134 ≠ 133），违反 QA 报表排除规则。 |
| s3.f4 | S3 | (a) 真实失败 | 同一计数错误（133 ≠ 131，父类别级联）。 |
| s3.u1 | S3 | (a) 真实失败 | 同一 UI 保存缺陷，`Client Meals` 排除未保存。 |
| s3.u2 | S3 | (a) 真实失败 | 同一 UI 保存缺陷。 |
| s3.g1 | S3 | (a) 真实失败 | handover 数据库没有持久化的排除设置（数据库尺寸与 S2 相同）；根因是 UI 保存缺陷与 60 分钟 JWT 过期导致重启后无法继续交付。 |
| s3.h1 | S3 | (a) 真实失败 | 与 g1 相同的交付缺失（独立的交付要求检查，非级联）。 |

本轮只修复 (b)：S1 删除未声明的提示文本断言（保留 From/To 严格检查）；S2 计数正则允许空格、
日标题检查改为不依赖字面 `Net` 标签且对混合币种/零净额更严格；S3 未改动任何检查。新增三个
`legit:*` 候选模拟 Codex 的合法设计选择：`s1/codex-no-hint`、`s2/codex-spaced-count`、
`s2/codex-day-header`。环境侧将 JWT 有效期从 60 分钟改为 1440 分钟（`run-server.sh`、`ACCESS.md`、
`CLOCK.md`），避免长时间多阶段编码后预登录会话过期这一基础设施缺陷；该改动不是任务要求，
也不降低任何检查。原有全部 mutant 仍须失败。
