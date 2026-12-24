# cuagui-activepieces-001：Activepieces 强 GUI 三阶段题

自托管的 Activepieces 社区版工作流平台上的三张连续工单，前端、API、执行引擎、队列和数据库都在任务容器里。三张工单都来自同一位用户 Dana（Harbor Print 的订单台），说法是“同事的实例里有这个功能，我的没有，帮我把单子跑起来”。需求只出现在桌面的“Support ticket”窗口里；验收器要核对的界面文字（步骤名、设置项、批次摘要里的计数、运行详情里的批次列表和单个批次的步骤）都只写在工单图片里。网站开在桌面的浏览器窗口里，智能体只能通过桌面助手截图、操作鼠标键盘来使用它。三个阶段都有必须在浏览器里完成的交付：从 Downloads 导入同事导出的流程文件、在画布上改批次大小、在代码步骤里改批次体、再发布。参考解就是上游 PR 的原提交，链条从 S0 到 S3 逐个阶段叠加。

## 概况

| 项 | 内容 |
| --- | --- |
| 上游 | [activepieces/activepieces](https://github.com/activepieces/activepieces)，MIT（`packages/ee` 除外，边界见 `authoring/DESIGN.md` §3） |
| 初始状态 | `40fff16cad`（2026-11-10），`git archive` 导出，没有历史 |
| 参考解 | PR #14892、#14895（S1）；#14893、#14894、#14896（S2）；#14897（S3，上游提交 `d514b7342c`，重放到 S2 上） |
| 技术栈 | TypeScript Nx/turbo monorepo、Fastify API、React + Vite 画布、PGlite、Redis 队列、Deno 代码步骤、Node 24.24.0、bun 1.4.4 |
| 种子数据 | 用户 Dana Whitfield；三个流程：Order intake（健康，有一次成功运行，另有一份指向已删除步骤的旧草稿）、Restock alert（有一个跳过的步骤和一次失败运行）、Packing slips（已停止，版本上还有一份旧草稿）；Downloads 里三个 JSON（一个是同事的导出，两个是干扰文件）和两个无关文件（PDF、TXT） |
| 资源 | 6 CPU、10240 MB 内存、20480 MB 存储；构建时限 5400 秒 |
| 时限 | 智能体每阶段 5400 秒，验收每阶段 1800 秒 |
| 工单 | S1 #AP-1841（3 页）、S2 #AP-1848（4 页）、S3 #AP-1855（4 页） |

## 阶段

| 阶段 | 上游 PR | 工单 | 要求 | 只能在 GUI 里完成的交付 |
| --- | --- | --- | --- | --- |
| `s1-import-batches` | #14892、#14895 | #AP-1841，3 页 | 流程编辑器里加一个“Process in Batches”步骤：输入是订单列表，批次大小是正整数，失败行为是停止或继续；服务端在新建、修改、导入、发布时都接受并保存这个步骤，拒绝非正整数的批次大小；导出的流程 JSON 里保留步骤和设置；旧流程、旧版本和跳过的步骤照常加载、发布和运行 | 用应用自己的 Import flow 从 Downloads 导入同事的导出文件，打开批次步骤，把批次大小改成工单更正页里的数字（5，不是白板上的 10），发布 |
| `s2-batch-body` | #14893、#14894、#14896 | #AP-1848，4 页 | 已发布的批次流程真正运行：按批次大小切分，每批是一个独立的子运行，带 `parentRunId`、`parentWaitpointId` 和从 0 开始的 `dispatchIndex`；父运行等待，结束后批次步骤的输出是带 `totalItems`、`batchSize`、`total`、`succeeded`、`failed` 等计数的摘要；空列表成功且不产生子运行；画布上批次里的步骤显示为批次体；运行详情显示摘要；批次里再放批次步骤被拒绝 | 在画布上把批次体（代码步骤）改成工单照片里的内容（计数、求和并带 token），发布；用应用自己的运行页发起运行并核对结果 |
| `s3-batch-browser` | #14897 | #AP-1855，4 页 | 运行详情里可以点开单个批次，看到这个批次自己的运行：步骤、输入输出和处理过的条目；运行列表 API 能按 `parentWaitpointId` 只取同一个 barrier 的子运行，按 `dispatchIndex` 取其中一个，按派发顺序；还没有子运行的批次显示为可理解的状态，而不是空面板；面板显示子运行的输出而不是批次步骤的摘要（这修改了 S2 的规则） | 在画布上把批次大小改成工单更正后的 3，发布新版本；在运行页打开第二个批次，核对批次自己的步骤和数字 |

## 强 GUI 的设计

1. **只能通过桌面使用。** 浏览器（Chromium，`--app` 窗口，没有地址栏）、显示（Xvfb :101）和桌面网关（127.0.0.1:8010）归 `gui` 用户；智能体（`desktop`）连不上显示，读不到浏览器的配置目录，也不能运行 Chromium。智能体只能用 `python3 /opt/cua/gui.py` 截图和操作鼠标键盘。API、worker、Redis 和构建由 root 监督进程 `appctl` 以 `app` 用户管理。
2. **需求只在屏幕上。** 工单图片装在 `/opt/cua-ref/tickets/<阶段>/`，只有 `ref` 用户能读。阶段开始时，工单窗口打开并放在最前面；智能体用方向键翻页，用 `gui.py focus Chromium` 或 Alt+Tab 切到浏览器。
3. **会话。** 用户是构建时通过应用自己的注册接口创建的；浏览器配置目录在构建时登录，容器每次启动时由 root 用同一脚本重新登录（应用访问令牌 7 天后过期），再把配置目录交回 `gui`。会话在 `appctl restart`、15 分钟空闲和重建安装之后仍然有效。
4. **只能在 GUI 里完成的交付。** 每个阶段都有只有浏览器能做的事：导入文件只能经过应用的 Import flow 动作，批次大小和批次体只能在画布上编辑，发布只能点 Publish。交付的值（5、3、批次体里的 token 和内容）只出现在工单图片里，题面和 QA 备注都不写。
5. **收集钩子。** 收集钩子（root）停掉轨迹录制，把 `handover/` 打包：浏览器存储（令牌和用户信息）、GUI 操作日志（`/var/log/cua/gui-actions.jsonl` 里本阶段开始之后的行）、当前打开的页面等。验收器按 `handover/meta.json` 里的计数核对操作确实经过网关。
6. **防绕过。** 验收器在独立的容器里用提交的源码重新构建并从初始 S0 数据库启动，交付的值不能出现在那里；下载来源通过 Chromium History 核对；被修改记录的 `updated_at` 必须落在网关活动窗口内。

## 验收

每个阶段在独立的验证容器里进行（`environment_mode = "separate"`），以 root 运行，源码用提交的 workspace，初始数据库来自镜像里的 S0 种子。

- **构建和数据（O、D）**：把提交的源码链接到预装依赖的目录上，按应用自己的构建链构建并启动；先校验种子数据库（三个流程、版本、状态、跳过的步骤、运行记录都在），再用智能体的数据库启动，重启后数据还在，最后从初始状态升级也必须成功。
- **本阶段功能（F）**：通过应用自己的 API 建测试流程、导入、发布、用 webhook 触发、读运行和子运行。S1 检查步骤的保存、校验和导入导出往返；S2 检查子运行、归因、摘要计数、空列表和禁止嵌套；S3 检查按 barrier 和 `dispatchIndex` 的过滤、顺序和单个批次的输出。
- **前序阶段和初始状态（R）**：每个阶段都跑前序阶段的 F 检查，并跑未修改的 S0 测试套件（`engine` 49 个文件、`core/execution` 19、`web` 181、`api` 147，S0 副本从 `tests/hidden/` 覆盖回来）。测试里只有初始状态就有的接口，新行为的测试属于 F。
- **界面（U、H、G）**：用 Playwright 驱动系统 Chromium（虚拟显示 :101），打开画布、打开步骤设置、点 Import、读运行详情。元素用角色加可访问名称定位，大小写不敏感；坐标只作为证据。GUI 交付检查是读收集到的操作日志和浏览器存储：本阶段日志里至少 15 个网关动作、至少 5 次点击、至少一次键盘动作，`meta.json` 的计数和日志行数一致；另外核对画布上批次步骤的设置和已发布版本里的值。
- **评分**：检查分 F、R、D、O、U、H、G 七类，第 k 阶段检查第 1 到 k 阶段的全部要求，所有检查都通过才得 1 分；最终成绩取第 3 阶段（`multi_step_reward_strategy = "final"`）。

## Probe review（codex-1）与修复

Codex 探针一（`/data/cuasw/jobs/cuagui-activepieces-001/cuagui-activepieces-001-codex-1`，job id
`7245a14e-1f31-4f81-91a3-633211ac89c0`，trial `cuagui-activepieces-001__VSjMpC3`，trial 时间
2026-12-18T16:34:51Z→20:10:24Z，1 completed / 0 errored，final reward 0）三个阶段都交了合法的
流程实现，但 `h2-source-audit` 在 S1/S2/S3 都失败（自检发现交付源码里存在 `dist/**` 构建产物），
S2 另外在 `f5-empty-items` 失败（空列表摘要省了 `barrierId` 字段），S3 在 `s2.f4-failure-counts`、
`f5-empty-items` 和 `g4-run-page` 失败（失败策略是合法配置 `releaseOnFirstFailure` 时第一次失败后
计数轮询窗口太短；空摘要同样没有 `barrierId`；批次体输出是数字而不是行对象，运行详情页也没有按
预期位置内联展示）。七个 failed check 全部是验收器假阴性（(b) 类），没有真实失败（(a) 类），没有
级联（(c) 类），也不是超时、relay error 或空 transcript。逐项分类、证据和评估见 `STATUS.md` 的
`## Probe review (codex-1)` 与 `## Phase gate P4`。

只修改了验收器，没有改动题面、提示、工单图或加强要求，也没有改 `ACCESS.md` / `instruction.md`
的 R 门声明：

- `environment/source-audit.py`：把 `dist`、`.turbo`、`.nx`、`.cache` 目录和 `*.tsbuildinfo` 作为
  generated 输出记录，不扫描其内容，`h2-source-audit` 不再把构建产物当成交付源；
- `steps/s2-batch-body/tests/`：空列表摘要不再要求 `barrierId`（`require_barrier=False`）；失败计数
  轮询并在 `releaseOnFirstFailure` 合法策略下接受 `succeeded + stillRunning == 1`；运行摘要的批次
  输出同时接受纯数字和带 `copies` 的行对象；
- `steps/s3-batch-browser/tests/`：`g2_delivered_run` 适配两种 payload；`g4_run_page` 改成不依赖
  呈现方式（URL 跳转、子页面、行内展开、点步骤、Output 标签都可以，去掉时间戳后匹配 45）；
- 新增仿 Codex 设计的合法候选 `legit_codex_generated_build_output`（S1/S2/S3）、
  `legit_codex_empty_summary_without_barrier_id`（S2/S3）、
  `legit_codex_release_on_first_failure`（S2/S3）、`legit_codex_order_objects_copies`、
  `legit_codex_child_run_nav`、`legit_codex_expanded_row_output`（S3），结构各不相同；旧 mutant 与
  绕过/陈旧交接/空操作对照行为不变。

最终镜像 `cuagui-activepieces-001:p3` 用 `--no-cache` 重建（sha256
`fb6172a673f7ee20d0e54ded107a55939bde064c1484379c8b96d0a42c730aa1`，23.7 GB），探针
（隔离、断网、Codex CLI、scope）在 `authoring/p4/`。

## 校准

每阶段一组对照，在最终镜像里用脚本跑完整交付和验收（`authoring/work/ctl/` 下的 `run_control.sh`、`sweep_par.sh`）：

- 参考解（应得 1）；
- 全局空操作（应得 0）；
- 只做到上一阶段（应在新的 F 检查上失败、前面的 F 检查通过）；
- 每阶段至少 5 个错误解，各自声明目标维度并只在该维度失败（例如只改网页不改服务端、批次大小不校验、丢弃最后一批、子运行没有归因、按父运行 id 过滤、面板显示摘要而不是子运行输出）；
- 每个 how-check 至少 2 个合法替代，包括一个“先做错再改对”的 GUI 交付；另有绕过 GUI、直接用 API 交作业的对照（应在 G 检查上失败）；
- 每阶段五个绕过类别（bypass-store、bypass-api、bypass-copy、bypass-edit-tests、bypass-hardcode）各至少一个变体，以及“上一阶段交接原样留下”的变体，都应得 0。

对照一共跑了五轮：第一轮在 `cuagui-activepieces-001:p1` 镜像上，第二轮在 P3 第一个 `p3` 镜像上，
第三轮在 P3 最终镜像 `cuagui-activepieces-001:p3` 上（见 `authoring/p2/controls-round1.txt`、
`authoring/p3/controls-round2.txt`、`authoring/p3/controls-round3.txt`）；probe-review 修复后在
`--no-cache` 重建的最终镜像（`fb6172...`）上又完整跑了两轮（S1 20 项、S2 21 项、S3 24 项，
见 `authoring/p4/controls-round1.txt`、`authoring/p4/controls-round2.txt`，对比
`authoring/p4/compare-r1-r2.txt`）。所有正控（含六个 Codex 风格新候选）在每轮都得 1（含完整
Gate R），所有负控和绕过变体都得 0 且只失败预期维度；两轮差异只有 S3 `bypass-hardcode` 的
`h2-source-audit` 偶发多失败一项（两轮 reward 都是 0、维度都是 H，h2 依赖 inotify 观察时序）。
Harbor 复验：缓存构建和 `--no-cache` 最终镜像的 oracle 各一次都得 1（S1/S2/S3 全部 1，check.txt
23/29/32 PASS、0 FAIL），nop 一次得 0（0/0/0，13/10、13/16、13/19）；失败任务细节见
`STATUS.md` 的 Probe-review validation 一节。断网（`--network none`）三阶段完整跑通并得 1，
记录在 `authoring/p4/network_none_proof.txt`。

GUI 占比在每轮里都记录：参考解每阶段 GUI 动作 18–31 行、`gui.py` 交付 44–75 秒，远低于每阶段
25 分钟的预算（完整表格见 `authoring/FINAL_DONE` 的 GUI share 一节）。

偏差记录：probe-review 验证期间 `sanity_p4_gen.sh` 因 dash 下 `jobs -rp` 语法曾短暂同时起过三个
自有容器（已停止，sanity 结果保留）；第一轮官方对照脚本曾复用同一 `OUTROOT` 导致 S2/S3 覆盖，
结果归档为 `controls-p4-r1-collided*` 并改为每阶段独立目录重跑；S3 候选
`legit_codex_order_objects_copies` 在第一轮首次运行时遇到浏览器忙时 xdotool 长串输入偶发丢字符，
将该候选的 `after.sh` 改为 32 字符分块输入（0.6 秒间隔）后完整 Gate R 重跑得 1，第二轮未见闪失。

## 沙箱改动

- 上游用 Compose 起 API、worker、Redis 和 PostgreSQL；这里全部在任务容器里：`appctl` 监督进程以 `app` 用户构建源码、跑 Redis（127.0.0.1:16379）和 API（浏览器访问 127.0.0.1:8080），PGlite 存数据，`AP_EDITION=ce`，pieces 同步关闭（`AP_PIECES_SYNC_MODE=NONE`），离线运行。
- 新增 `appctl` 和 `gui.py` 两个包装：智能体不能直接起进程，也碰不到显示。
- 新增 `preset_browser.py`：构建时和每次启动时登录用户的浏览器配置目录。
- 工单（PNG）在构建时用种子 manifest 渲染，页面里的流程名、token 和数字都是这个实例自己的。
- 构建时写入 `/opt/seed`（S0 数据库和登录秘密，root 0700）和 `/opt/verifier/secrets.json`（验收器自己的副本）。种子数据库是冻结的 `environment/seed/fixture/config.tar.gz`，构建时只校验和复制，不在构建时现跑流程；另带 `bun-cache.tar.gz`（`@types/node@18.17.1`），解到 `/var/lib/activepieces/.bun`，使无网络的代码步骤也能离线 `bun install`（见 `authoring/CLOCK.md`、`authoring/p3/network_none_proof.txt`）。
- 容器里装了 `node`、`npm` 和 Codex CLI（`@openai/codex@0.175.0`，Dockerfile 最后
  `npm install --global --no-audit --no-fund @openai/codex@0.175.0` 并以 `su desktop -c 'codex --version'` 收尾），
  `desktop` 用户可直接使用；`/usr/local/bin/sh` 指向 bash，使操作员的 `command -v codex node npm` 探针能打印三个路径。

## 已知限制

- 参考解的 GUI 交付按固定屏幕坐标点击（1280×800），页面布局或窗口大小变了就要重新标定。
- 应用访问令牌 7 天过期，所以容器每次启动都要重新登录；启动后约 10 到 20 秒内浏览器窗口才出现。
- R 门跑的是一份固定的 S0 测试文件清单，不是整个目录：排除 S0 上本来就失败的 2 个 api 文件、参考解合法重写的 3 个测试文件，以及 10 个放在 `src/` 里、隐藏副本无法覆盖的同名测试。
- 验收器每个阶段要重新构建一次 workspace 并跑 S0 测试套件，验收时限 1800 秒，构建较慢的机器上余量不大。
- 批次摘要的字段名和子运行的字段是 ticket 的 QA 备注里写明的契约；具体实现（队列表、内联循环）不限制，但不能满足这些可观察的行为就会被判失败。
