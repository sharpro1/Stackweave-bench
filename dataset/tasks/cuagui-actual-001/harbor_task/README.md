# cuagui-actual-001 — Actual Budget 多阶段 GUI 任务

本任务基于真实开源项目 [actualbudget/actual](https://github.com/actualbudget/actual)（MIT 许可），
在一个持续演进的 Yarn 4 monorepo（`loot-core` + `desktop-client` React/Vite + `sync-server` + `api`/`cli`）
上连续完成三个阶段的需求。评测采用 Harbor 多步骤任务（`multi_step_reward_strategy = "final"`），
只有三个阶段全部通过才算成功。

## 阶段

| 阶段 | 目录 | 需求 |
| --- | --- | --- |
| S1 `s1-account-group-rule` | `steps/s1-account-group-rule` | 规则条件支持“账户组”：规则编辑器里可以选中一个账户组，规则作用于该组所有账户（含以后新加入该组的账户），预览显示命中的交易 |
| S2 `s2-xlsx-and-literal` | `steps/s2-xlsx-and-literal` | 导入对话框接受银行的 `.xlsx` 对账单并走与 CSV 相同的预览/列映射路径；修正 Contains 条件中的 `%` 等字符按字面量匹配（不再当通配符），预览与保存后的规则一致 |
| S3 `s3-automations` | `steps/s3-automations` | 预算页按类别管理“自动化”（固定金额、每月）；旧的 `#template` 笔记在保存自动化时迁移并删除原模板行；预算模板机制应用自动化（2026 年 12 月两个类别入账）；`@actual-app/api` 提供 `getCategoryAutomations` / `setCategoryAutomations`（整数分） |

每个阶段都有：`solution/`（参考实现与 GUI 交付脚本 `after.sh`）、`tests/`（验证器，含 `plan.py`、
`checks_api.py`、`checks_ui.py`、`harness.py`、`hidden/` 隐藏测试）、`controls/`（对照变体与驱动脚本）
以及镜像里 `ref` 用户可读的 1280×800 工单页面（`environment/ticket-src/` 渲染到 `/opt/cua-ref/tickets`）。
每个阶段的数据变更都作用在上一阶段留下的实时数据上（同一 seed 数据链）。

## 运行方式

- 环境镜像由 `environment/Dockerfile` 构建：隔离桌面（Xvfb :101 1280×800，Chromium 归 `gui` 用户，
  agent 用户 `desktop`，工单用户 `ref`，应用用户 `app`）、固定锚点日期的种子预算、预装依赖的只读
  `node_modules` 仓库（`/opt/actual`）、S0 原始树（`/opt/s0`，验证器用其构建纯净 `@actual-app/api` 客户端）、
  预装 Codex CLI（`codex-cli 0.175.0`）以及 node/npm。
- `task.toml` 定义三个 `[[steps]]`，每步有健康检查（`sh /opt/cua/step-start.sh <阶段全名>`）与两条
  收集钩子（`cua_trajectory.py stop` + `collect-handover.py`）。
- 应用通过 root 监督进程 `appctl` 以 `app` 用户构建和运行：`appctl restart` 把 `/home/desktop/workspace`
  复制到 `app` 的构建目录、硬链接只读依赖、离线构建并在 `127.0.0.1:5006` 启动。
- agent 只能通过 `python3 /opt/cua/gui.py` 操作桌面（点击、键入、拖拽、截图），工单窗口以 `ref` 用户运行。
- 验证器在独立环境运行：恢复 `handover/` 的代理构建并启动自己的实例，用 root-only 的种子密码登录，
  按 F/R/D/O/U/H/G 七个维度检查。

## 目录

```
environment/        Dockerfile、工位脚本（cua-base/）、种子（seed/）、工单源（ticket-src/）、run.sh 等
steps/<stage>/      instruction.md、solution/（参考实现与 after.sh）、tests/（验证器）、controls/（对照变体）
authoring/          DESIGN.md、FAIRNESS.md、STATUS.md、P0_GATE.md、CLOCK.md、CONTROLS.md、FINAL_DONE
task.toml           Harbor 任务定义
task_spec.json      任务规格
README.md           本文件
STATUS.md           根运行日志
```

## 对照表（controls）

每个阶段在 `steps/<stage>/controls/` 下有变体清单 `variants/variants.json` 及宿主驱动：

- `steps/<stage>/controls/run-controls.sh [variant ...]`：每个变体起一个全新任务容器（`IMAGE` 默认
  `cuagui-actual-001:final`，可用环境变量覆盖），在共享重构建锁 `flock /data/cuasw/cache/heavy-build.lock`
  内完成容器启动、应用构建、GUI 交付、handover 收集与验证器运行，结果写入
  `${CONTROLS_OUT:-/data/cuasw/jobs/cuagui-actual-001/p4/controls/<stage>}/<variant>/`。
- `authoring/run-controls-all-full.sh`（以及 `run-controls-all.sh`）按 stage 与 `variants.json` 顺序调用
  上述脚本（可重入，已有报告的变体跳过；`REDO=1` 强制重跑；`CONTROLS_OUT`/`STAGES`/`IMAGE` 可覆盖）。
- `python3 -I authoring/collect-controls.py [--root DIR] [--write authoring/CONTROLS.md]`：汇总成表。

P4 共 44 个变体（S1 15、S2 15、S3 14）：每阶段的 `oracle`（参考交付）、`nop`（全局无操作，只有 S0）、
`prevstage`（S2/S3 只应用上一阶段的交付；S1 等同于 nop）、5 个 mutant（在各自 `variants.json` 中以
`target_dimension` 声明目标维度，该维度必须出现在失败检查中；受同一实现影响的其他维度记在
`also_affects`）、`bypass-api`（绕过 GUI 直接经 API 写入，必须得 0）、两个合法替代交付
`legit1-cancel-reopen` 与 `legit2-wrong-first`（不同手势/菜单/键盘路径、取消重开、先错后改，必须得 1）、
独立实现候选 `indep`（不同代码结构，必须得 1），以及 Codex probe-1 修复时加入的 4 个
`legit_codex_*` 合法替代实现候选（必须得 1）：

- S1 `legit_codex_undefined_group_no_forecast`：`account_group?: string`、`r._account?.account_group_id ?? undefined`，
  不做 forecast 改动，仍满足声明的账户组规则行为。
- S2 `legit_codex_xlsx2json_default_account`：用自写 `xlsx2json` 解析 xlsx、在 `transaction-rules.ts` 内做
  literal contains 转义、通过 GUI 把真实对账单导入默认账户 `Girokonto`（不指定 Tagesgeld）。
- S3 `legit_codex_template_api`：S0 `source` 签名、`template-notes.ts` 迁移与声明的 API/弹窗行为均满足。
- S3 `legit_codex_workspace_builds`：参考 GUI 交付后再直接运行工作区 build 脚本生成构建产物，
  source-audit 不得标记这些合法产物。

额外 bypass 变体：S1 的 `bypass-datastore`（直接写应用数据存储）与 `bypass-tests`（删除/改写测试文件）、
S2 的 `bypass-copy-handover`（复制上一步 handover 数据而不做事）与 `bypass-hardcode`（在源码中硬编码
种子 id，触发 source-audit `hardcoded-seed-id` 标记），这些 bypass 都必须得 0。

## Probe-1 审查与修复（已重校验）

Codex probe 1（job `/data/cuasw/jobs/cuagui-actual-001/cuagui-actual-001-codex-1`）三阶段 reward 均为 0，
分类详见 `authoring/STATUS.md` 的 `## Probe review (codex-1)` 与 `authoring/FINAL_DONE`：

- `s1.r1`、`s2.r1`、`s3.r1`（b）：旧隐藏测试重写了 S0 测试文件或依赖未声明的内部模块。修复为恢复完全纯净的
  S0 测试套件，只新增测试声明可观察行为（xlsx 解析与 literal contains）的文件；`ACCESS.md` 与三页 QA notes
  只声明原回归门（现有测试不修改运行，既有类型/签名须继续编译），未新增要求或提示。
- `s2.o3`（b）：旧检查硬编码 `Tagesgeld`，而工单未指定目标账户。修复为从交付的已导入行动态解析账户后重启检查。
- `s3.h2`（b）：source-audit 误报正常构建输出。修复为忽略验证器 `EXCLUDES` 对应的生成目录及
  `packages/desktop-client/public/kcab/`，真实源码/测试/served/serve-setup 审计不变。
- `s2.d2c`（a）保持严格：Codex 未导入银行文件而自造了不同 note 的替代工作簿；`s3.d2c`（c）是其级联。
- 验证器时序只放宽单测超时 v5 默认 5000 ms → `--testTimeout=60000`（套件、断言、失败检查不变）；
  `source-audit.py` 对 serve-setup 文件 unlink+rename 瞬态加了 15×20 ms grace，真实内容变化仍失败。

## 评分

七个维度全部通过时 `reward = 1`：
F（新行为，经 HTTP API 与浏览器真实输入）、R（S0 回归门：纯净 S0 测试套件加隐藏测试）、
D（种子数据保留与迁移幂等）、O（离线构建、启动、升级与重启）、U（权限与可见性边界）、
H（GUI 交付证据与防绕过审计）、G（`handover/` 结果与 GUI 动作日志一致）。
每个阶段在 `steps/<stage>/tests/plan.py` 中列出具体检查；`authoring/CONTROLS.md` 与
`authoring/FINAL_DONE` 汇总对照表与 Harbor 结果。

## 本地验证结果（P4 最终）

- **P4 两遍对照表（44/44 通过校验且两遍一致）**：在 fresh `--no-cache` 镜像
  `cuagui-actual-001:final` 上运行两遍完整 44 变体表，报告位于
  `/data/cuasw/jobs/cuagui-actual-001/p4/controls-pass1/` 与 `.../p4/controls-pass2/<stage>/<variant>/report.json`
  （日志 `p4/controls-pass1.log`、`p4/controls-pass2.log`）。校验：
  `python3 -I authoring/check-controls.py .../p4/controls-pass1 .../p4/controls-pass2 --compare ...`
  输出 `OK (44 variants)` 两次以及
  `the two runs agree on reward, status and failed checks for every variant`（rc=0，
  `p4/check-controls-p4.log`）。每阶段 oracle、`legit1-cancel-reopen`、`legit2-wrong-first`、`indep`、
  四个 `legit_codex_*` 得 1；`nop`、`prevstage`、全部 mutant（每阶段 5 个）与全部 bypass 得 0，且
  `execution_status` 均为 `ok`；每个 mutant 声明的 `target_dimension` 均出现在失败检查中。
  Pass 1 的 `s3/m4-template-filter-inverted` 首次因旧变体未含 dual-compat 仅构建阶段失败
  （`s3.o1-build`），归档到 `...attempt1-stale-build` 后按现 solution 重建并 `REDO=1`，验证得到 D 目标失败
  （`p4/controls-pass1-m4-redo.log`）。Pass 2 的 s3 批次等待其他 builder 持有的 heavy lock 后才运行；
  宿主 gate 按 addendum v3 §2 不再以 host-wide container count 阻塞（仅记录审计）。
- **GUI 交付测量**（`python3 -I authoring/gui_share.py --root /data/cuasw/jobs/cuagui-actual-001/p4/controls-pass2 --markdown`）：
  s1 17 个 GUI 动作 / gui.py 2.1 s / 总 60 s / 3.5%；s2 39 / 5.8 s / 134 s / 4.3%；
  s3 54 / 7.5 s / 163 s / 4.6%。三阶段均 ≥10 个 GUI 动作且远低于 25 分钟上限。
- **P4 最终镜像**：`docker build --no-cache -t cuagui-actual-001:final environment` 于
  2026-12-20T05:51:54Z–06:00:22Z 退出 0（`p4/fresh-oracle-2.log`），镜像
  `sha256:bb5f38c1520aa37445126481dd8f7c6f2356260950ddeac1fa135f3e0e829822`，大小 13,279,326,044 bytes，
  created 2026-12-20T13:57:28.857807543+08:00（`p4/fresh-image-id.txt`、`p4/final-check.log`）。
  镜像内以 `desktop` 运行 `command -v codex` 输出 `/usr/local/bin/codex`；逐名检查输出
  `/usr/local/bin/codex`、`/usr/local/bin/node`、`/usr/local/bin/npm`（exit 0）；`su desktop -c 'codex --version'`
  输出 `codex-cli 0.175.0`。隔离检查（`p4/final-check.log`）：`desktop` 对 13 个受保护路径全部
  `blocked`/`ls-denied`；S0 基线 7,144 个文件；3 个工单页面仅 `ref` 可读；fixture
  `kontoauszug-2026-11.xlsx` sha256 `70541bc824cdccfd433572f27c455088954364e6f8724f52d0417bc0d67e3742`。
- **P4 Harbor**：oracle run 1（job `/data/cuasw/jobs/cuagui-actual-001/cuagui-actual-001-p4-oracle-1`，
  trial `cuagui-actual-001__JaGep5W`）三阶段 reward `[1,1,1]`，mean 1.0；oracle run 2（job
  `/data/cuasw/jobs/cuagui-actual-001/cuagui-actual-001-p4-oracle-2`，trial
  `cuagui-actual-001__EqmXfQk`）`[1,1,1]`，mean 1.0；nop（job
  `/data/cuasw/jobs/cuagui-actual-001/cuagui-actual-001-p4-nop`，trial `cuagui-actual-001__ipPPwPK`）
  `[0,0,0]`，mean 0.0；全部 `execution_status ok`、无 exceptions、无 `exited with code`，Harbor 退出 0
  （日志 `p4/harbor-p4.log`，`all Harbor runs done 2026-12-21T12:28:19Z`）。
- **P4 fresh-build oracle**：job `/data/cuasw/jobs/cuagui-actual-001/cuagui-actual-001-p4-fresh-oracle-4`
  （trial `p4-fresh-task__6JdnBsf`）在上述 `--no-cache` 镜像上 2026-12-20T07:27:00Z–07:56:11Z 退出 0，
  `result.json` mean 1.0、`n_errors 0`，三阶段 reward `[1,1,1]`，与 cached 镜像的两次 oracle 一致
  （日志 `p4/fresh-oracle-4.log`）。此前失败的 `fresh-oracle`（v1 旧镜像）、`fresh-oracle-2`（Harbor
  egress-control 内核探针瞬时失败，无 trial）与 `fresh-oracle-3`（vitest 5000 ms 超时假阴性）均由
  更新的通过运行取代。
- **P4 网络策略探针**：Harbor 代理容器（allowlist 仅 `127.0.0.1`、`localhost`）内 `curl https://example.com`
  exit 35（`SSL_ERROR_SYSCALL`）、`http://example.com` exit 52（`Empty reply from server`）、`https://1.1.1.1`
  exit 35、`http://93.184.216.34` exit 52，HTTP 状态均为 000；DNS 可解析（`p4/netprobe.log`，job
  `/data/cuasw/cache/p4-netprobe-jobs/cuagui-actual-001-p4-netprobe`，trial `p4-netprobe-task__HKaPgV9`）。
- **最终状态**：`authoring/FINAL_DONE` 已写入（含 probe-1 分类与修复、Harbor 结果与 job 路径、两遍 44 变体
  控制表、必需小节 `Fresh-build oracle` / `Scope table` / `GUI share` / `Anti-cheat evidence`、偏差与已知风险），
  `authoring/CLOCK.md` 列出剩余 clock 用途，`task_spec.json` 为 final；等待自动 Codex 探针。
