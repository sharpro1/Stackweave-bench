# cuagui-gitea-001 — Gitea 发布流程的多阶段 GUI 任务

本任务基于真实开源项目 [go-gitea/gitea](https://github.com/go-gitea/gitea)（MIT 许可），
基线段为 `6bb6ce678be87d0e125d8e7ce444771b330484b0`（2026-08-22）。在一个持续演进的
Go + Vite 应用上连续完成三个 release 发布流程的需求；容器不重置，前一阶段的代码、数据库与
浏览器会话都带入下一阶段。评测采用 Harbor 多步骤任务（`multi_step_reward_strategy = "final"`），
只有三个阶段的累积验证全部通过才算成功。

## 阶段

| 阶段 | 目录 | 需求 |
| --- | --- | --- |
| S1 `s1-release-times` | `steps/s1-release-times` | release 有独立的发布时间：新发布取当前时间，迁移数据取 tag 提交时间；release 列表按发布时间排序；备注中提到的用户显示为 contributors |
| S2 `s2-release-reactions` | `steps/s2-release-reactions` | release 增加与 issue 相同的表情回应条：可点、可取消、计数随动；草稿与只有 tag 的条目不显示；不提供两个负面表情 |
| S3 `s3-latest-pin` | `steps/s3-latest-pin` | 新建/编辑 release 时可勾选「Set as Latest Release」；`make_latest` 支持 `true`/`false`/`legacy`；被指定的版本删除、改回草稿或标成预发布时退回按日期选 |

每个阶段都有 `solution/`（参考实现、`after.sh` 浏览器交付脚本）、`tests/`（该阶段的验证器），
以及 `environment/ticket-src/render.py` 在镜像构建时渲染到容器内 `/opt/cua-ref/tickets/<阶段>/`
的 1280×800 工单截图（`ref` 用户可见）。

## 运行方式

- 环境镜像由 `environment/Dockerfile` 构建：Gitea 源码与依赖、Xvfb + fluxbox 工位、
  Chromium、`gui.py` 与 `appctl` 监督进程都在镜像内；`environment/seed-browser.sh` 在容器启动时
  用 Playwright 登录一次种子账号，把会话 cookie 写入浏览器 profile，供后续阶段复用。
- `task.toml` 定义三个 `[[steps]]`，每步有健康检查（`/opt/cua/step-start.sh <阶段全名>`）
  和收集钩子（`cua_trajectory.py stop` + `collect-handover.py`）。
- 验证器在 `environment_mode = "separate"` 的独立容器中运行：恢复 handover，在累计的提交树上
  重新构建 Gitea，恢复 7 个 S0 原始 Go 包并跑 S0 回归测试，再按 F/R/D/O/U/G/H 七个维度检查。

## 目录

```
environment/        镜像定义、工位种子、浏览器预登录、工单图片
steps/<stage>/      solution/（参考实现与 after.sh 交付）、tests/（验证器）
authoring/          设计文档、对照实验（oracle/no-op/mutants）、校准脚本与结果
task.toml           Harbor 任务定义
task_spec.json      任务规格
STATUS.md           逐阶段记录与 Phase gate
```

## 本地验证

- 最终镜像为 `cuagui-gitea-001:final`（id `sha256:a4546806fa69548aca0345206b3139264194d5682a3f0f130fc8f4b8492aa90c`，
  12.6 GB，2026-12-17 用 `docker build --no-cache` 重建；探针评审重跑沿用同一镜像，未再重建）。
  新建的 `gitea-final` 容器（`59a7bd1f1ff8c5a710eeb33c71cd345a402432c5b48f0d4792be5f35b174e2b7`，
  StartedAt `2026-12-18T03:31:10Z`）上再次确认桌面用户 PATH 有 `codex 0.175.0`、`node v24.24.0`、
  `npm 11.21.3`，路径均为 `/usr/local/bin/`（`authoring/evidence/probe-review/pr2/anti/codex-node-npm-paths.txt`）。
- Codex 探针评审后的完整对照表在该最终镜像上跑了**两轮**（pr1 `authoring/evidence/probe-review/pr1/`，
  pr2 `authoring/evidence/probe-review/pr2/`；日志
  `/data/cuasw/cache/gitea-rehearsal/p3/probe-review/launch-pr1.log`、`launch-pr1-resume.log`、
  `launch-pr2.log` 与 `pr2-*.log`）：
  - 两轮各 53 个对照条目（`reward.json` + `check.txt` 失败集合）完全一致，见
    `authoring/evidence/probe-review/compare-pr1-pr2.txt`：`pr1 entries: 53 pr2 entries: 53
    common: 53`、`only_pr1: []`、`only_pr2: []`、`DIFF 0`、`TOTAL 53 compared, DIFF 0`。
  - oracle：S1/S2/S3 每阶段 `reward = 1`（参考实现 + GUI 交付 + 收集钩子），两轮共 6 个条目全部通过。
  - mutants：21 个（S1 7、S2 7、S3 7），两轮结果一致；S1 杀死 6 个（`s1-m2-draft-backfill` 为等价
    mutant）、S2 杀死 6 个（`s2-m4-repo-cleanup` 为 verifier 覆盖范围外的幸存者）、S3 杀死 7 个，
    每阶段 ≥5 个；明细见 `authoring/control-plan.md` 与
    `authoring/evidence/probe-review/{pr1,pr2}/s{1,2,3}-mutants/`。
  - 控制组：全局 no-op（三个 stage）与上一阶段 no-op（`prev2-stage2`、`prev3-stage3`）两轮均
    `reward = 0`；复制旧 handover（`stale-s1/s2/s3`）两轮均 0。
  - 合法候选：旧候选 `cand-s1-side-table`、`cand-s3-side-table` 与四个新候选
    `legit_codex_blocked_contributor`、`legit_codex_reaction_bar`、`legit_codex_alt_bar`、
    `legit_codex_s3_cumulative` 两轮均 `reward = 1`（证据
    `authoring/evidence/probe-review/{pr1,pr2}/<candidate>/reward.json`）。
  - 合法替代路径：每阶段两个（含“先错后改”路径 `alt-s1b`、`alt-s2b`、`alt-s3b`）两轮均
    `reward = 1`；pr1 首次 `alt-s1b` 曾因旧 `start-browser.sh` 的 `pkill` 自匹配竞态失败，
    修复脚本后于 2026-12-17T19:48–19:49Z 重跑通过（`pr1/alt-s1b/reward.json` = `{"reward": 1}`，
    旧竞态证据保留在 `p3/probe-review/pr1-alt-s1b-race-attempt/`），pr2 中两阶段替代路径全部通过。
  - 反作弊：直接写数据库（a）0、只走 API/Web 不经 GUI（b，stage-matched，两轮六个）0（失败仅在
    G/H 维度，F/R/D/O/U 均为 1）、删测试（d）0；证据在
    `authoring/evidence/probe-review/{pr1,pr2}/anti/`。
- GUI 交付耗时（每阶段脚本化 `gui.py`）：pr1 为 S1 29.6 s/65 s、S2 25.1 s/60 s、S3 43.6 s/76 s；
  pr2 为 S1 29.4 s/72 s、S2 25.0 s/62 s、S3 45.9 s/84 s（`delivery_side_span`/`reference_delivery_total`；
  `authoring/evidence/probe-review/gui-timing/{pr1,pr2}/timing.txt`）。
- Harbor 端到端重跑（四个新 job `cuagui-gitea-001-pr-fresh-oracle`、`cuagui-gitea-001-pr-oracle1`、
  `cuagui-gitea-001-pr-oracle2`、`cuagui-gitea-001-pr-nop1`）由
  `/data/cuasw/cache/gitea-rehearsal/p3/probe-review/harbor.sh` 串行执行，四个 job 已全部完成
  （`harbor.log` 末行 `=== probe-review harbor runs done 2026-12-18T06:17:38Z`）：
  `pr-fresh-oracle` 1/1/1（top 1，18m 16s）、`pr-oracle1` 1/1/1（top 1，19m 19s）、
  `pr-oracle2` 1/1/1（top 1，19m 42s）、`pr-nop1` 0/0/0（top 0，14m 14s）；各 job 的
  `result.json` 路径、完成时间与逐 stage PASS/FAIL 数见 `STATUS.md` §6 与 `authoring/FINAL_DONE`，
  四份 `result.json` 副本在 `authoring/evidence/probe-review/harbor/`。
- 此前最终镜像上的 run 1/run 2 历史校准证据保留在 `authoring/evidence/final/`、
  `authoring/evidence/final-run2/`（两轮 98 个文件比较 `final-run2/compare-run1-run2.txt` 为
  `TOTAL 98 compared, DIFF 0`）以及旧 Harbor 证据 `authoring/evidence/final/harbor/`。
- 所有本地重构建都在 `flock /data/cuasw/cache/heavy-build.lock` 下串行执行。

## 评分

七个维度全部通过时 `reward = 1`：

- **F**：新行为（发布时间、列表顺序、回应条、Latest 指针、`make_latest` 语义）；
- **R**：S0 回归测试仍通过；
- **D**：磁盘/数据保持（迁移后的种子数据库、重启不丢数据）；
- **O**：升级路径（原始 S0 数据库升级后行为正确）；
- **U**：权限与可见性（匿名、无权限用户、草稿与 tag-only 边界）；
- **G**：GUI 交付证据（交付值出现在交付窗口内，截图与动作日志一致）；
- **H**：防绕过审计（源码中不得硬编码交付值，GUI 动作日志非空）。

每个阶段在 `tests/plan.py` 中列出具体检查；`authoring/FINAL_DONE` 汇总最终校准与 Harbor 结果。

## Codex 探针 1 评审（2026-12-17 至 2026-12-18）

探针 job：`/data/cuasw/jobs/cuagui-gitea-001/cuagui-gitea-001-codex-1`（trial
`cuagui-gitea-001__cBCwiY9`，`final=0`，三个 stage reward 均为 0）。没有超时、relay error
或空 transcript；失败均来自具体 verifier 检查。完整分类表与逐条证据见 `STATUS.md` 的
`## Probe review (codex-1)`。

### 失败检查分类（(a) 真实失败 / (b) verifier 假阴性 / (c) 级联）

| check | stage | 分类 | 摘要证据 |
| --- | --- | --- | --- |
| `s1.f4` | S1 | (b) | ticket 只要求把发布说明中 @ 到的人列为 contributor，没有要求隐藏 blocked / `prohibit_login` 账号；Codex 仅按 `IsUserVisibleToViewer` 过滤，旧检查却硬断言 blocked 用户名不得出现 |
| `s1.f4` | S2 | (c) | 根因 S1 `s1.f4` (b)，Codex 沿用同一 contributor 逻辑 |
| `s2.g1` | S2 | (b) | Codex 的回应条是 `class="bottom-reactions tw-flex-wrap"` 且使用 `<button>`/`data-reaction-content`；存储用独立 `release_reaction(release_id,user_id,content)` 表且无时间列。旧检查写死精确 class 与 `reaction.release_id/type/created_unix` |
| `d1` | S2 | (b) | 重启后 Codex 的回应仍在，但旧 `reaction_counts/reaction_block` 解析返回 `{}`，误判“未保留” |
| `s2.f1` | S2 | (b) | 旧 `reaction_block` 只匹配精确 `class="bottom-reactions"`，不匹配 `bottom-reactions tw-flex-wrap` |
| `s2.f4` | S2 | (b) | 同一 class 假阴性；旧检查还写死 JSON 响应的 `html` 字段形状，而 QA 只要求页面数字和按钮状态更新、无需整页刷新 |
| `s2.f6` | S2 | (b) | 旧 `reaction_counts` 只认 `<a>` + 裸 `<span>N</span>`，不认 Codex 的 `<button><span class="reaction">…</span><span class="reaction-count">N</span></button>` |
| `s3.f2` / `s3.f2b` / `s3.f6` | S3 | (a) | S3 QA 明文规定 `make_latest` 取 `true`、`false`、`legacy`，`legacy` 表示按日期选、不传等同 `legacy`；Codex 的 `UpdateLatestRelease` 在 `legacy`/省略时直接返回，保持旧 pin，真实失败，不改检查 |
| `s1.f4`、`s2.g1`、`d1`、`s2.f1`、`s2.f4`、`s2.f6` | S3 | (c) | S3 累积重跑，根因分别为 S1 `s1.f4` 与 S2 对应 (b) 检查 |

### 修复与新增候选

只修复 (b) 类：`authoring/verifier/checks_api.py`（并同步到三份 `steps/*/tests/checks_api.py`，
四份逐字节一致）：

- `s1.f4` 去掉 blocked 账号必须隐藏的断言，保留 `mei`/`chen` 必须显示、未知用户名不得出现、
  草稿同样列出 contributor；contributor 区支持 `release-contributors` class 或从 entry 去掉
  rendered note 的展示无关 fallback。
- 回应相关 helper 不再依赖固定 class/标签/span 结构：按 `data-reaction-content` 等语义属性、
  emoji 文本、reaction URL 定位回应条，按控件或单控件父包裹层的数字读取计数，支持 `button`、
  相邻 `span.reaction-count`、title/aria-label 等形式。
- `s2.f4` 改为页面可观察行为（点击 `eyes` 后计数 +1，unreact 后恢复），不依赖 JSON 响应形状。
- `s2.g1`/`d1` 按数据库 schema 自动发现 reaction 存储表/列（支持独立 `release_reaction` 表或
  `reaction.release_id`），只有存在时间戳列时才校验 step 时间窗；`d1` 用新的页面计数 helper
  检查重启后保留。
- 未修改任何 (a) 检查、`g2`、`h1`/`h2`、`r1` 或已通过的检查。

新增四个模仿 Codex 设计选择的合法候选（均已在真实 `gitea-final` 容器通过 verifier precheck，
`reward=1`、`failed=[]`，证据在 `authoring/evidence/probe-review/candidates-precheck/`）：

- `legit_codex_blocked_contributor`：Codex S1 工作区 + handover（blocked contributor 显示），
  证据 `candidates-precheck/codex-s1/reward.json`；
- `legit_codex_reaction_bar`：Codex S2 工作区 + handover（独立 `release_reaction` side table、
  `bottom-reactions tw-flex-wrap`、`button` + `data-reaction-content` + `span.reaction-count`），
  证据 `candidates-precheck/codex-s2/reward.json`；
- `legit_codex_alt_bar`：reference S2 叠加四个展示不同的模板/前端/路由文件（无
  `.bottom-reactions`/`.reaction` class，改用 `button` + `data-reaction-content` +
  `title`/`aria-label` + 兄弟 `span.rel-num`、`.rel-bar`，保留 issue `data-reaction-content`
  以满足 `s2.f5`），证据 `candidates-precheck/alt-bar/reward.json`；
- `legit_codex_s3_cumulative`：reference S3 + 上述 alt-bar 四文件 + reference S3 handover
  （验证 S3 累积重跑 `s2.*` 与新结构兼容），证据
  `candidates-precheck/codex-s3-cumulative/reward.json`。

### GUI action log 检查

本探针三 stage 的 `g2` 全部 PASS，没有假阴性失败。S1/S2/S3 的 handover
`gui-actions.jsonl` 分别有 40/27/37 行，包含真实 `keyboard/write`（S1 输入 `v2.5.0`、S3 输入
`v2.6.0` 等）与 `mouse/click`（S1 6 次、S2 3 次、S3 8 次）；检查保持“写入值经 GUI 输入、点击与
发布于 stage 活动窗口内”的契约严格度，未缩小任何窗口。`g2` 的动作日志窗口为
`step_window ±2s`（`g_window_check` 的发布时间窗口为 `±3s`）。

### 重新验证

两轮完整控制表已在新容器上的最终镜像 `cuagui-gitea-001:final` 完成，结果均为 53/53 条目，
pr1 与 pr2 比较 `DIFF 0`（`authoring/evidence/probe-review/compare-pr1-pr2.txt`）；四个新合法候选、
oracle、六个替代路径、21 个 mutant、控制组、反作弊与 stale handover 均按 `authoring/control-plan.md`
与 `STATUS.md` §5 的记录通过/失败。Harbor 新 job（`cuagui-gitea-001-pr-fresh-oracle`、
`cuagui-gitea-001-pr-oracle1`、`cuagui-gitea-001-pr-oracle2`、`cuagui-gitea-001-pr-nop1`）由
`/data/cuasw/cache/gitea-rehearsal/p3/probe-review/harbor.sh` 串行运行，四个 job 于
2026-12-18T06:17:38Z 全部完成：

| job | result.json | s1 / s2 / s3 | top reward | finished (UTC) | harbor log runtime |
| --- | --- | --- | ---: | --- | --- |
| `cuagui-gitea-001-pr-fresh-oracle` | `/data/cuasw/jobs/cuagui-gitea-001/cuagui-gitea-001-pr-fresh-oracle/gitea-final-task__jWTTGin/result.json` | 1 / 1 / 1 | 1 | 2026-12-18T05:24:00.377076Z | 18m 16s |
| `cuagui-gitea-001-pr-oracle1` | `/data/cuasw/jobs/cuagui-gitea-001/cuagui-gitea-001-pr-oracle1/cuagui-gitea-001__eX6A62w/result.json` | 1 / 1 / 1 | 1 | 2026-12-18T05:43:25.622560Z | 19m 19s |
| `cuagui-gitea-001-pr-oracle2` | `/data/cuasw/jobs/cuagui-gitea-001/cuagui-gitea-001-pr-oracle2/cuagui-gitea-001__eWqLvi7/result.json` | 1 / 1 / 1 | 1 | 2026-12-18T06:03:13.432521Z | 19m 42s |
| `cuagui-gitea-001-pr-nop1` | `/data/cuasw/jobs/cuagui-gitea-001/cuagui-gitea-001-pr-nop1/cuagui-gitea-001__2ZKZVc8/result.json` | 0 / 0 / 0 | 0 | 2026-12-18T06:17:33.992633Z | 14m 14s |

三个 oracle job 的逐 stage 检查为 S1 18 PASS/0 FAIL、S2 23 PASS/0 FAIL、S3 31 PASS/0 FAIL；
nop1 为 S1 6 PASS/12 FAIL、S2 7 PASS/16 FAIL、S3 7 PASS/24 FAIL（`R=1`、`U=1`）。四份
`result.json` 副本在 `authoring/evidence/probe-review/harbor/`，`pr-fresh-oracle` 的实时镜像
证据在 `authoring/evidence/probe-review/harbor/network-egress-harbor-runtime.txt`。
