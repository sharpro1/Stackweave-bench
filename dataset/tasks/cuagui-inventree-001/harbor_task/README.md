# cuagui-inventree-001：InvenTree 强 GUI 四阶段题

开源库存与制造管理系统 InvenTree 上的四张连续工单，前端、后端、SQLite 数据库和插件系统都在任务容器里。工单以 Hana Novak（Novak Works 小型电子装配车间经理）的口吻写成，只出现在桌面的“Support ticket”窗口里，工单图片和 `Downloads` 里的 CSV 是唯一的需求来源。智能体（`desktop`）只能通过 `python3 /opt/cua/gui.py` 截图和操作鼠标键盘，用 `appctl restart` 部署自己写的代码；网站、数据库和应用构建目录归 `app` 用户，显示与浏览器归 `gui` 用户，工单归 `ref` 用户。

## 概况

| 项 | 内容 |
| --- | --- |
| 上游 | [inventree/InvenTree](https://github.com/inventree/InvenTree)，MIT |
| 初始状态 | `6c5cb2910a0a2dc9955a45b2e6064e23e3fe408f`（#13333），`git archive` 导出，一个提交，没有历史 |
| 参考解 | 线性重建链：S1 `8f34cba4d`（#13339 + 适配重放 #13401）、S2 `dcca78b1a`（#13456）、S3 `188063e6b`（#13484 + #13535）、S4 `8ba845338`（#13509 + #13538）；全部来自真实合并的上游 PR，源码差异逐行一致 |
| 技术栈 | Python 3.12、Django 5.2.19、DRF、gunicorn、React/Vite 7、Mantine 9、Lingui、SQLite（`USE_TZ` 由 `TESTING` 决定）、Chromium |
| 种子数据 | Hana Novak（超级用户）与 `mira`（只读）、`tomas`（库管）两个辅助账号；140 个零件、10 个分类；11 个库位（Rack/Shelf/Bin/Cabinet 四类库位类型）；7 种 owner（用户与组）；5 个项目代码；PO-0007（两条采购行，一条可追踪）；BO-0001（10 台 Field Kit、5 条 BOM 行、一个 5 台的未完成产出）；4 个参数模板；三个任务 CSV 和三个干扰文件 |
| 资源 | 6 CPU、10240 MB 内存、20480 MB 存储；镜像构建 5400 秒；智能体每步 5400 秒；验收每步 1800 秒 |
| 固定时钟 | 锚点 `2026-11-16T09:00:00Z`，所有种子日期、工单日期、校验断言都使用锚点或相对偏移，不读运行时钟 |

## 阶段

| 阶段 | 上游 PR | 工单 | 要求 | 只能在 GUI 里完成的交付 |
| --- | --- | --- | --- | --- |
| `s1-location-type-params` | #13339 + #13401 | #113，5 页 | 库位类型支持参数：类型详情页有 Details 与 Parameters 面板，参数模板可以指向 `stock.stocklocationtype`，`/api/stock/location-type/` 的列表/详情 GET 默认不返回参数、`?parameters=true` 才返回（写响应两种都接受），删除类型时释放库位并清掉该类型的参数；同时加入上传文件大小校验（#13401，六个迁移） | 按标签照片新建库位类型（图标取自照片），把现有冷柜库位设为该类型，在类型自己的页面按仪表照片记录载重上限，再从 Downloads 导入 `location-updates.csv` 更新五个库位描述；先提交的旧标签名在工单线程里被更正 |
| `s2-owner-inheritance` | #13456 | #114，5 页 | 库存所有者改为信息性、沿库位树继承：库存条目与库位显示有效 owner（继承来的置灰加提示），列表加 Owner / Owned By Me 过滤，详情页显示 owner 与来源；移除 `STOCK_OWNERSHIP_CONTROL` 设置和 `check_ownership`；删除用户/组不崩 | 按便签照片给 Receiving Bay 和 Assembly Bench 设置 owner，Scrap Bin 在工单线程里被撤回为不设 owner；从 Downloads 导入 `stock-owner-updates.csv` 更新三个库存条目（`id,packaging,owner`，owner 为 id） |
| `s3-project-receive` | #13484 + #13535 | #115，6 页 | 库存条目新增项目代码字段、过滤、显示，入库与完工产出继承项目代码；采购入库接口先解析顶层项目代码再到行/订单；插件校验钩子 `validate_purchase_order_receive` 在入库事务中运行，示例插件 `SampleValidator` 在启用并打开 `RECEIVE_REQUIRE_BATCH_CODE` 后拒绝没有批次的可追踪采购行；入库对话框支持行内批次与项目代码选择、行级错误显示 | 在插件设置页启用 `SampleValidator` 并打开批次必填设置（设置页截图）；第一次入库因缺批次被拒，按容器照片批次和工单项目代码重新提交 PO-0007；从 Downloads 导入 `receive-followup.csv` 给两个库存条目补项目代码 |
| `s4-build-allocation` | #13509 + #13538 | #116，4 页 | 自动分配支持按数量（setup 数量不计），完成构建产出的对话框加入 Auto Allocate Stock 开关与嵌套分配选项（库位、排除库位、互换件、替代件、可选件、排序、超量分配），选项默认值由服务端填充，同一事务里完成；构建行与 BOM 列表加入 Substitutes 列和 Has Substitutes 过滤 | 先导入 `build-kit-alloc.csv`；在完成产出对话框按截图设置 Auto Allocate ON、Source Location Workshop、不排除 Scrap Bin、Interchangeable ON、Substitute Stock ON、Optional Items OFF、Allow Over Allocation OFF，完成 BO-0001 剩余 5 台；工单线程先拒绝了超量分配加 Scrap Bin 的第一版方案 |

## 强 GUI 的设计

1. **只能通过桌面使用。** 浏览器（Chromium，`--app` 窗口，无地址栏）、Xvfb（1280×800）和桌面网关归 `gui` 用户，网关把每次 `gui.py` 动作写入 `/var/log/cua/gui-actions.jsonl`（`desktop` 不可写）。智能体（`desktop`）读不到 `/home/gui`、`/var/lib/inventree`、`/opt/verifier`、`/opt/cua-ref/tickets`、`/opt/cua-audit`，不能运行 Chromium，只能用 `gui.py`。
2. **需求只在屏幕上。** 工单在镜像构建时由 `ticket-src/render.py` 渲染成 PNG（`/opt/cua-ref/tickets/<阶段>/`，`ref` 可读），第 1 页只写目标、规则、交付和附件页列表，不写元素名、正确/错误取值或原因；后续页是更正后的照片、便签、截图与 QA 注记。每个步骤开始时 root 钩子删除上一部的 `handover/` 并记录 `step-start` 时间，工单窗口在最前，浏览器会话在容器启动时由 root 用种子密码预先登录（`prelogin.py` 写 cookie 到 `gui` 的浏览器配置），刷新与 `appctl restart` 后仍然有效。
3. **只能在 GUI 里完成的交付与反绕过。** 每阶段至少一项只能通过 GUI 完成的交付（上表最后一列）。验收器同时检查：GUI 动作日志（有鼠标和键盘动作）、源码审计日志（`/var/log/cua-audit/source-audit.jsonl` 记录工作区和构建树相对 S0 的变化）、浏览器 Chromium History 的下载记录（`Location` 下载目录、来源为 `http://127.0.0.1:8000`）、网关活动时间窗（被修改数据库行的 `updated_at` 落在步骤开始后的窗口内）、四个提供 CSV 的原文与内容 token、Downloads 中三个干扰文件。Verifier 只读应用状态与浏览器记录，不认脚本里硬编码的值；预置的绕过变体（直接写库、API-only、复制上一份 handover、改/删测试、硬编码数值）都得分 0。
4. **收集钩子。** 每步结束时 root 钩子（`collect-handover.py`）把 SQLite 数据库（WAL checkpoint 后）、app 媒体/配置、`/home/desktop/workspace/handover/`、Downloads、GUI 动作日志、源码审计日志、Chromium History 导出（sqlite/jsonl）和 `meta.json` 拷进 `handover/`。下一步开始时钩子清除上一部的 `handover/` 并写入 `step-start`。
5. **多步共用一个容器。** 四步在同一容器内不重置：工作区、活数据库 `/var/lib/inventree/data/db.sqlite3`、媒体和 Downloads 跨步保留；`multi_step_reward_strategy = "final"`，最终成绩取第 4 步。

## 验收

每个步骤在独立验证容器里执行（`environment_mode = separate`，`verifier` 超时 1800 秒），验收器以 `hana` 登录自己从 handover 拷出的数据库副本（密码只在 root-only 的 `/opt/verifier/secrets.json`），用 Playwright 驱动无头 Chromium 和真实 HTTP 接口；验证器先删除 Chromium 策略文件以便 Playwright 连接。

- **构建和数据**：把提交的工作区放到预装依赖旁离线构建（`yarn run extract`、`yarn run compile`、`yarn run build`、`collectstatic`、`migrate`），启动、重启；在未动过的 S0 种子库上升级启动；数据库完整性、种子实体保留。
- **检查分类**：F（本阶段功能）、R（初始回归，重跑 S0 相关测试）、D（数据持久化）、O（构建/启动/重启）、U（界面可见性/交互）、G（强 GUI 交付与来源）、H（handover 一致性）。第 k 阶段的验收器累积运行 S1..Sk 的 F/D/O/U 检查与隐藏测试，并运行本阶段的 G/H/R 检查，全部维度为 1 才 reward 1。
- **接口与界面**：每阶段接口用真实 HTTP 请求检查响应字段与服务端规则（包括 S1 的 `?parameters=true`、删除语义，S2 的继承 owner 与过滤、设置移除，S3 的入库项目代码优先级与插件校验、未启用插件不拦截、不可追踪行不要求批次，S4 的按数量分配、setup 排除、多候选必须互换、替代件排序、可选件跳过、超量开关、嵌套默认值、完成产出事务）；界面用 Playwright 在 1280×800 视口按角色和可访问名称定位，接受任意展示形式，不比较输入字符串，不检查自由文本关键字。
- **隐藏测试（R gate 与 F）**：`steps/<stage>/tests/hidden/test_hidden_sN.py` 在构建后的树里运行，只用 S0 已有的符号（模型、序列化器、路由名称、设置键）及工单/QA 注记写明的契约；同时重跑 S0 测试套件并还原被改动的 S0 测试文件。
- **公平性**：`authoring/FAIRNESS.md` 列出每条已声明的契约句子、每个 F/G 检查的独立实现者表（≥3 种具体满足方式与定位器/断言如何全部接受）、≥2 个不同工程风格的合法候选（含先做错再改对）和至少一个不同数据模型选择的候选；ACCESS.md 与每阶段 QA 注记包含回归约定句子：“the existing tests are run unmodified; types and signatures that existing code and tests use must keep compiling”。

## 校准

最终镜像 `cuagui-inventree-001:final`（本轮 probe review 修复后于 2026-12-20T18:06:42Z–18:16:50Z 在重负载锁下重新 `docker build --no-cache`，608 秒，rc 0，日志 `/data/cuasw/cache/it-final-build3.log`，rc 文件 `/data/cuasw/cache/it-final-build3.rc`；id `sha256:241229ee8901b9c43f9d94e03fd2107a4a098a3c7067c23d46086aa523cf489f`，9,641,097,806 字节，created `2026-12-21T02:14:50.618761181+08:00`；含 Codex CLI 0.175.0、node v22.24.0、npm 10.9.9，`desktop` 的 PATH 上有 `/usr/local/bin/codex`、`/usr/local/bin/node`、`/usr/local/bin/npm`，见 `/data/cuasw/cache/it-final3-tool-presence.txt`；`/opt/cua/source-audit.py` 已包含 generated frontend build 输出排除）。上一版最终镜像 `sha256:814a83f2…` 已被替换。完整证据见 `authoring/FINAL_DONE`、`STATUS.md`、`/data/cuasw/jobs/cuagui-inventree-001/final-proofs.log`（build3 刷新于 `2026-12-21T13:35:21Z`）与 `/data/cuasw/jobs/cuagui-inventree-001/`。

- **对照表两轮（每轮 72 个变体，均在最终镜像 build3）**：round 3 `/data/cuasw/jobs/cuagui-inventree-001/round3`（`round.log` `2026-12-20T18:37:47Z`–`2026-12-21T01:22:58Z`，`.DONE` `ra=0 rb=0`）与 round 4 `/data/cuasw/jobs/cuagui-inventree-001/round4`（`2026-12-21T01:23:31Z`–`09:07:23Z`，`.DONE` `ra=0 rb=0`），完整表 `/data/cuasw/cache/round3-table.md`、`round4-table.md`。每阶段变体数为 18/17/18/19，两轮均为 36 个 reward 1 + 36 个 reward 0。每阶段：oracle reward 1（10/16/22/27）、全局 nop 0（仅 H/R 通过）、上一阶段 nop 0、全部绕过变体 0（S1 direct-db、S2 api-only、S3 copied-handover、S4 hardcode-values/test-tamper）、全部变异体 0 且失败在目标维度、12 个新 `legit_codex_*` 候选与既有 alt-gui/cand 候选均 1（含不同数据模型选择 `cand-datamodel`）。旧 p1/round2 表保留在 `authoring/FINAL_DONE.probe1` 历史归档。
- **累积检查数**：build3 两轮对照与两次 Harbor oracle 均逐阶段检查 S1 10/10、S2 16/16、S3 22/22、S4 27/27，全部维度 F/R/D/O/U/G/H 为 1（`report.json`/`reward.json` 在各作业目录）。
- **GUI 交付时间与占比（build3）**：round 3 oracle：S1 182 秒（421 行，54.9 秒，30.2%）、S2 174（415，54.3，31.2%）、S3 204（411，80.6，39.5%）、S4 99（231，26.6，26.8%）；round 4 oracle：S1 187（429，56.5，30.2%）、S2 176（419，54.2，30.8%）、S3 204（411，80.9，39.7%）、S4 102（234，27.7，27.2%）。Harbor oracle-1：S1 181（424，52.4，29.0%）、S2 176（421，52.6，29.9%）、S3 202（412，77.5，38.4%）、S4 101（235，26.1，25.8%）；oracle-2：S1 180（422，51.9，28.9%）、S2 174（418，52.1，30.0%）、S3 200（409，76.9，38.4%）、S4 102（236，26.2，25.7%）。均远低于每阶段 25 分钟上限，且每阶段动作日志 >200 行。
- **会话与离线证明**：容器启动时预登录写入的持久会话在 `appctl restart`（197 秒重建）后仍保持登录，空闲 900 秒后经同一会话完成 S1 GUI 交付并由验收器判 reward 1（10/10，D-180，`/data/cuasw/jobs/cuagui-inventree-001/session-proof.log`）；`--network none` 容器内 S1 oracle 对照验收 reward 1（round 3/round 4 均 10/10；`s1_r1` 运行 1682 个测试、网络相关失败均在允许清单内，D-118）；agent 用户隔离与出站失败输出见 build3 `final-proofs.log` 与 `authoring/FINAL_DONE`。
- **Harbor 运行**：在 build3 镜像上完成 3 个作业，`/data/cuasw/jobs/cuagui-inventree-001/p4/harbor-r3.log` 末尾为 `==== all Harbor runs done 2026-12-21T13:28:33Z`。oracle-1 `/data/cuasw/jobs/cuagui-inventree-001/cuagui-inventree-001-p4f-oracle-1/`（trial `it-final-task__Mp9bAwm`，outer `result.json` finished `2026-12-21T18:47:55.100171`，54m 4s）与 oracle-2 `/data/cuasw/jobs/cuagui-inventree-001/cuagui-inventree-001-p4f-oracle-2/`（`it-final-task__9sZbEVW`，finished `2026-12-21T20:23:08.959455`，54m 58s）outer `result.json` 均为 `mean=1.0`、`n_errors=0`、`reward_stats={"1":[...]}`，inner 四步 `[1,1,1,1]`，报告 10/10、16/16、22/22、27/27（秒数 oracle-1 462.9/497.1/487.5/552.7，oracle-2 467.1/490.3/514.3/564.5）；nop `/data/cuasw/jobs/cuagui-inventree-001/cuagui-inventree-001-p4f-nop/`（`it-final-task__n6zcdrY`，finished `2026-12-21T21:28:30.057361`，36m 37s）outer mean 0.0、reward_stats 0，inner `[0,0,0,0]`，每阶段 2/10、2/16、2/22、2/27 仅 `sN_h1`/`sN_r1` 通过。三个作业均 harbor exit 0、无 `exited with code`；详见 `authoring/FINAL_DONE` 的 `Fresh-build oracle` 与 `STATUS.md`。
- **已知偏差**：四阶段检查器的 Playwright 默认超时提高到 120 秒（D-164，无断言变化）；测试 harness 的 gunicorn 参数为 `--max-requests 0 --max-requests-jitter 0`（仅验证器自起应用，避免测试套件中途 worker 回收，断言不变）。

## Probe review（codex-1）

- **结果**：probe 四个失败阶段共 35 个 failed check 行：9 行纯 (b) verifier 假阴性、4 行纯 (a) 真实失败、19 行 (c) 级联、3 行 mixed（(b) 修复 + (a) 保留）。完整逐行分类、证据与残余风险见 `STATUS.md` 的 `## Probe review (codex-1)`。
- **改动（仅 (b)）**：S1 接受任意合法已列参数模板（值 185）、写响应可含参数、类型页任意合法路由/面板、source-audit 排除 generated frontend build 输出；S3 批次错误只要求 400/不回滚/fail-closed（不查精确错误键），无批次入库改为 API 级测试；S4 `allocation_options` 省略而非显式 null、quantity 错误不查精确文案。保留的 (a)：`s2_f2` owner 过滤 false 分支、`s3_f3` PO-0007 未实收（及 `s3_g1`/`s4_f6` 级联）、`s4_f1` `BuildAutoAllocationSerializer.Meta.fields` 缺失导致 OPTIONS 500、`s4_f4` 过量完成。
- **新变体验证**：12 个 `legit_codex_*` 候选在两轮中全部 reward 1；`mut-write-response-includes-parameters` 因写响应纳入合法选择而替换为 `mut-parameters-always-included`，两轮均 reward 0 且失败 `s1_f1,s1_f2,s1_f3,s1_f4,s1_u1,s1_g1,s1_ht1,s1_r1`。控制脚本重置竞态已修（四个 `steps/*/controls/run-one.sh` clean-check-first；首次失败 attempt 归档在 `/data/cuasw/cache/round3-rejected-reset-race`，不作结果引用）。

## 沙箱改动

`environment/cua-base/` 来自参考桌面底座，任务自己的改动如下：

- `entrypoint.sh`：增加 `app`（10004）与 `ref`（10003）用户；首次启动时把 `/opt/seed` 的数据库、媒体和配置拷进 `/var/lib/inventree`（`app` 所有，0700）；启动 root 的 `appctl` 监督进程、源码审计和 gui 的会话循环。
- `appctl.py`：root 监督进程，把工作区（排除 `node_modules`、`.git`、`handover`、`devdata`、构建产物等）拷进 `app` 拥有的 `/var/lib/inventree/app/src`，硬链接 `/opt/inventree/node_modules`，以 `app` 运行 `yarn run extract` / `yarn run compile` / `yarn run build`、`compilemessages`、`collectstatic`、`migrate`，然后启动 gunicorn（`INVENTREE_DEBUG=True`、`INVENTREE_PLUGINS_ENABLED=True`、SQLite、`INVENTREE_TIMEZONE=UTC`、`INVENTREE_SITE_URL=http://127.0.0.1:8000`）；健康检查 `GET /api/system/health/`；`appctl restart` 重新构建并重启，不自动刷新浏览器。
- `step-helper.sh`：步骤开始时清除上一部 `handover/` 并记录 step-start；`ticket.sh` 以 `ref` 用户显示工单 PNG。
- `collect-handover.py`、`source-audit.py`、`audit-collect.sh`、`prelogin.py`、`session.sh`、`chromium-policy.json`、`task-entrypoint.sh`、`task.env`：handover 收集、S0 源码审计、容器启动时预登录、Chromium 会话与策略。
- 任务部分：`seed/seed.py` 与 `seed/run_seed.sh`（离线种子构建与清单）、`ticket-src/render.py`（工单渲染）、`workspace/`（S0 导出与依赖安装）。

## 已知限制

- **磁盘与锁**：P0 的临时克隆与探针在 P0 结束时删除；构建与测试按宿主机 `heavy-build.lock` 串行执行，排在其后的测量都以实际日志为准。
- **上游适配**：#13401 的迁移与 mixin 位置为适配链做了最小移植；S3 示例插件的 `IPN_CHANGE_STAFF_ONLY` 分支依赖链外的 #13455，种子与验收器都不启用该设置。
- **Lingui 翻译**：前端新增文案在构建时先 `yarn run extract` 再 `yarn run compile`，否则缺翻译的新标签会显示为哈希 id。
- **验收器边界**：验收器累积运行 S1..Sk 的功能检查（API、UI、隐藏测试），确保后一阶段不回退前一阶段行为；G/H/R 与数据变更审计按当前阶段窗口检查（与参考任务 zerobyte 一致）。
- **系统时钟**：活应用默认生成的时间戳（如 `updated_at`）不参与期望值比较，只用于「落在步骤窗口内」的不等式检查；详见 `authoring/CLOCK.md`。
