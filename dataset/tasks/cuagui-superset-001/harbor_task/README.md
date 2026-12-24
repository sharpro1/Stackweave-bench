# cuagui-superset-001 — Apache Superset 多阶段 GUI 任务

本任务基于真实开源项目 [apache/superset](https://github.com/apache/superset)（Apache-2.0 许可），
在一个已部署、已启用软删除开关（`SOFT_DELETE`）的 Superset 实例上，由用户 Elena Marsh
（Brightline Freight 分析负责人）连续提出四个阶段的需求。评测采用 Harbor 多步骤任务
（`multi_step_reward_strategy = "final"`），四个阶段全部通过才算成功；每个阶段都在同一个
持续运行的实例与同一份数据上累积交付，并且必须通过真实浏览器（`gui.py` 驱动的 Chromium）
完成应用内操作与保存。

## 阶段

| 阶段 | 目录 | 需求 |
| --- | --- | --- |
| S1 `s1` | `steps/s1` | 新增 Recently Archived 页面：按类型与归档时间筛选已归档的图表/看板/数据集，恢复误归档项，并按现有输入确认对话框永久删除；恢复的图表描述写入运维复审表 `ops-review-sheet.csv` 中的 change reference |
| S2 `s2` | `steps/s2` | 永久删除已归档数据集前，先展示依赖它的图表与看板（含无权查看项的计数、归档标记），受影响项变化时要求重新确认；依赖令牌不匹配返回 409 并给出最新影响；图表与看板仍走普通确认 |
| S3 `s3` | `steps/s3` | 数据集批量归档/单条删除前提示受影响的图表与看板并禁用确认直到检查完成；删除引用已归档数据集的 RLS 规则时干净移除规则与关联行而不动数据集 |
| S4 `s4` | `steps/s4` | 数据集 Usage 标签页展示已归档图表与看板（归档项为不可点击的 `(archived)` 文本/标记）；保存含已归档图表的看板时保留其成员关系且布局修改成功 |

每个阶段都有：`solution/`（参考实现 `files/`、GUI 交付脚本 `after.sh` 与 `common.sh`）、
`tests/`（验证器）以及 `instruction.md`；`environment/tickets/<阶段>/` 中是由
`authoring/tickets/render.py` 生成的 1280×800 工单截图（页面 1 只含目标、用户规则与交付请求，
原因与具体取值只出现在后续附件页，且取值均在被否定或修订的早期方案之后）。

## 运行方式

- 环境镜像由 `environment/Dockerfile` 构建（Superset S0 源码、Python 依赖、前端构建、
  Playwright Chromium、node/npm 与 Codex CLI `@openai/codex@0.175.0` 均在镜像内）。
- `task.toml` 定义四个 `[[steps]]`（s1..s4），每步健康检查为 `/opt/cua/step-start.sh <阶段>`
  （弹出对应工单窗口），每步 verifier 收集钩子为 `cua_trajectory.py stop` +
  `collect-handover.sh`。运行网络策略只允许 `127.0.0.1` 与 `localhost`。
- 验证器在独立环境中运行（`verifier.environment_mode = "separate"`）：恢复 handover、
  在 S0 原始夹具上构建并启动代理源码，以 root-only 种子密码登录并检查 F/R/D/O/U/G/H 七个维度。
- 固定时钟锚点为 `2026-12-01T09:00:00Z`（`environment/seed/anchor.py`）；种子、工单与检查
  不使用墙上时钟。仍保留的产品时间行为记录在 `authoring/CLOCK.md`。
- 工位：`gui` 用户持 `ops-review-sheet.csv`（0600）并通过桌面窗口展示；`desktop` 是 agent 用户，
  工作目录 `/home/desktop/workspace`。

## 目录

```
environment/        镜像定义、S0 工作区、种子与回填、工单图片、收集与审计脚本、桌面前置
steps/<stage>/      solution/（参考实现与 after.sh 交付）、tests/（验证器）、instruction.md
authoring/          设计/公平性文档、工单源、对照实验（mutants/legit/deliveries）、
                    calibrate.py、control_table.py、证据与结果
tests/              跨阶段静态检查（当前为空）
task.toml           Harbor 任务定义
task_spec.json      任务规格
STATUS.md           过程记录、决策与 Phase gate
```

## 本地验证

- 对照实验脚本：`authoring/calibrate.py --stage s1|s2|s3|s4 --image cuagui-superset-001:final <候选...>`。
  每个候选启动新容器，按阶段累积应用参考实现，运行 GUI 交付脚本，执行该阶段 verifier 并将
  `/logs/verifier/report.json` 写到 `CAL_RESULTS` 下的 `<stage>-<name>/`。
- 汇总与两遍比较：`python3 authoring/control_table.py <pass1 目录> <pass2 目录>`，同时按
  `timing.json` 交付时间窗与 `gui-actions.jsonl` 计算每阶段 GUI share。
- Harbor：`harbor run -c <job config JSON>`（`jobs_dir` 为 `/data/cuasw/jobs`，
  `n_concurrent_trials` 为 1），使用当前任务树与最终镜像。
- 完整控制表结果与 Harbor job 路径：见 `authoring/FINAL_DONE`。

## 评分

七个维度全部通过时 `reward = 1`：F（新行为）、R（S0 回归）、D（数据保持）、
O（离线构建与重启）、U（权限边界）、G（GUI 交付证据）、H（防绕过审计）。每个阶段的检查项在
`steps/<stage>/tests/plan.py` 中定义；`authoring/FINAL_DONE` 汇总最终校准与 Harbor 结果。

## 探针复核（codex-1）

对已完成的 Codex 探针 1（job `/data/cuasw/jobs/cuagui-superset-001/cuagui-superset-001-codex-1/`，
final=0，steps=0,0,0,0）逐阶段读取 `verifier/report.json` 的全部失败检查，共 63 项
（S1 8、S2 12、S3 20、S4 23），分类与逐项证据见 `STATUS.md` 的
`## Probe review (codex-1)` 表：

- **(a) 真实失败 19 项**：`/archived/` 对合法用户 302 重定向而不是 200/403/404、S3
  `related_objects` 中 `json_metadata` 返回字符串、S4 `select_columns` 500、S4 Usage
  横幅缺失、S4 看板保存 422、S3/S4 交付缺少浏览器驱动的请求（`delivery-app-log` /
  `delivery-activity-window`）等；这些检查和 21 个既有 mutant 均未改动。
- **(b) 验证器假阴性 / 契约缺声明 33 项**：按契约/可观察行为修复的假阴性 —
  归档时间筛选不再硬编码 rison `col=deleted_at` 而是发现实现注册的列并按服务器时钟计算
  相对时间；审计行 `trigger` 只要求非空字符串（工单只要求审计行）；S3 批量归档/RLS 界面
  同时接受 Archive/Delete 标签族、Confirm/Archive/Delete 主按钮、`...`/`…` 加载文本和
  两种 RLS toast，并去掉未声明的批量成功 toast 断言；种子数据改为完全确定（密码、salt、
  scrypt 哈希、`created_on`、`secret_key` 固定），消除跨镜像构建导致的登录 401 与
  `delivered-preserved` 假阴性。契约缺声明项 — Gate R 保持严格（原始 S0 测试不修改），
  在 `environment/workspace/ACCESS.md` 与四份 QA notes 中明确"已有测试需保持通过"规则；
  S2 影响查询权限在 S2 QA note 中明确为数据集编辑者与管理员（只读用户 403），检查保持严格。
- **(c) 连锁失败 11 项**：`ui-s1-archived-view`、`ui-s1-restore-purge`、
  `ui-s2-dataset-purge`、`ui-s3-bulk-archive-rls`（S1/S2/S4 对应项）均由
  `s1-archive-routes` 的 302 真实失败引起，已逐项标明前驱检查。

新增 4 类仿 Codex 设计选择的合法候选（S1–S4 累计注册）：`legit:codex-recency-col-id`、
`legit:codex-audit-trigger-api`、`legit:codex-menu-top-level`（另有按浏览器地址栏导航的
`authoring/deliveries/s{1..4}-codex-menu-top-level.sh`）、`legit:codex-bulk-delete-labels`；
所有 21 个既有 mutant 仍保持失败。

## 验证摘要

以下数字均从已完成的 `result.json` / `report.json` 复制，路径与完整提取见
`authoring/FINAL_DONE`、`STATUS.md`、`authoring/evidence/p3/harbor_summary_codexfix.txt`
与 `harbor_oracle_summary_codexfix.txt`。

- 修复后镜像：缓存重建镜像 `cuagui-superset-001:final`
  sha256 `1f10609d0a12f66e8f59741aa3fc3fc9afa0e57391170a28b3176418b649c1f6`
  （15,276,618,277 字节）用于两遍控制表校准；随后按 addendum v4 执行
  `docker build --no-cache -t cuagui-superset-001:fresh environment/`
  （日志 `authoring/evidence/p3/build_fresh_codexfix.log`，`docker_build_exit=0`），
  得到无缓存最终镜像 `sha256:b2bd9d902ad2290026aacccfd3cf318bb86f301010914c1e68855c3a51c07202`
  （15,276,965,511 字节，created `2026-12-21T07:42:12.569638153+08:00`），并将
  `:final` 重定向到该镜像；Harbor 作业与最终隔离/离线/种子/工具证据均在该无缓存镜像上完成。
- 控制表两遍（`authoring/results2/run{1,2}`，62 行 × 2 遍，124 份 report 全部完成）：
  `python3 authoring/control_table.py authoring/results2/run1 authoring/results2/run2`
  输出 `rows=62 pending=0 differences=0`；pass1 与 pass2 均为 reward1=30、reward0=32，
  两次输出字节一致（`authoring/evidence/p3/control_table_codexfix.txt` 与
  `control_table_codexfix_second.txt`）。每阶段 oracle、全部 Python/JS 合法替代和 4 类
  `legit:codex-*` 候选均为 1；全局 nop、之前阶段 nop、每阶段 `delivery:bypass` 与 21 个
  mutant 均为 0。
- Harbor（无缓存最终镜像 `b2bd9d...`，`authoring/harbor/run_all_codexfix.sh`，均已结束）：
  - `cuagui-superset-001-oracle-3`（job id `e18579da-026b-4337-bf5c-b89565ce3ed9`，
    trial `cuagui-superset-001__AiDvUpW`，
    `/data/cuasw/jobs/cuagui-superset-001-oracle-3/result.json`）：s1..s4 均为 1，
    最终 reward = 1，检查 38/44/52/60 全部通过；
  - `cuagui-superset-001-oracle-4`（job id `9217c487-e9f9-47ab-83d7-814437afb502`，
    trial `cuagui-superset-001__exmDApM`，
    `/data/cuasw/jobs/cuagui-superset-001-oracle-4/result.json`）：s1..s4 均为 1，
    最终 reward = 1，检查 38/44/52/60 全部通过；
  - `cuagui-superset-001-nop-2`（job id `5079a0e9-e8dd-41cd-b421-770f2ca0725b`，
    trial `cuagui-superset-001__i2FjvjV`，
    `/data/cuasw/jobs/cuagui-superset-001-nop-2/result.json`）：s1..s4 均为 0，
    最终 reward = 0，检查/失败 27/22、31/26、37/32、41/36，七个维度均为 0。
  - 新无缓存镜像上的 oracle 奖励（1,1,1,1）与缓存重建镜像上两遍控制表的 oracle 行
    （`authoring/results2/run{1,2}/s{1..4}-oracle/report.json`，均为 1）逐阶段一致。
- GUI 交付：控制表中每阶段 GUI 动作 12–23 次，`gui.py` 交付耗时 24.9–42.2 s
  （含重启总计 32.8–50.9 s），远低于 25 分钟上限；Harbor oracle 每阶段 agent 执行
  （复制源码 + 真实重建 `appctl restart` + GUI 交付）为 83.5/45.4/64.2/74.9 s（oracle-3）
  与 104.4/45.7/55.1/71.2 s（oracle-4），且重启后无需重新登录即可完成全部 GUI 交付检查。
- 工具与隔离：无缓存最终镜像中 `desktop` 可使用 `codex-cli 0.175.0`、`node v24.24.0`、
  `npm 11.21.3`（`tooling.txt` 记录 bash `command -v codex node npm`、sh 循环及 dash
  单参数输出）；`--network none` 下出站 HTTP/TCP 均失败、Node `fetch` 报 `ENETUNREACH`；
  `desktop` 无法读取 verifier 数据、应用数据目录与 `/home/gui/Downloads`
  （详见 `authoring/evidence/p3/` 与 `authoring/FINAL_DONE`）。

## 说明

- 交付值只出现在工单图片中（经过被否定或修订的早期方案之后）；下载目录中混有干扰文件，
  验证器按内容令牌与 SHA-256 校验提供的文件，并通过 Chromium History 校验下载来源。
- 每次容器启动时由 root 步骤登录并写入浏览器会话 cookie，重启应用后会话保持；
  handover 在每步开始时删除，只有本步收集钩子导出的数据会送往验证器。
- 所有缓存与构建均位于 `/data` 下；镜像与容器按任务 ID 命名，不做 prune。
- 自动 Codex 探针在 `authoring/FINAL_DONE` 完成后由操作员启动；本 README 不包含探针结果。
