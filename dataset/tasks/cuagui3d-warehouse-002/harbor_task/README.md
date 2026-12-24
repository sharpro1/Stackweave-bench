# cuagui3d-warehouse-002 — 仓储机器人车队三维编排台（强 GUI 三阶段题，-002 加固版）

源题是 Harbor 单阶段任务 `warehouse-robot-fleet-3d`（React 19 + TypeScript + Three.js + Zustand 的
12×10 仓库机器人仿真台）。本题把它改成同一个容器里连续 3 个阶段的强 GUI 题，最终奖励取最后一阶段
（`multi_step_reward_strategy = "final"`）；后一阶段会重查前面全部要求，所以每一阶段的代码都必须一直
可用。

-002 是在已验证的 -001 上做的一轮加固（HB1 = S1/S2，HB2 = S3）。加固的五个机制全部实现：

| 机制 | 内容 | 落在哪一阶段 |
| --- | --- | --- |
| H1 观察代替阅读 | 工单不再印出检查依赖的答案，只给观察：纸面平面图照片、笔记本照片、热力图截图；S3 的白板只按应用内状态描述对象，视图用屏幕照片 | S1、S3 |
| H2 用户状态只在应用里 | S3 开始时夜班把项目文件放进浏览器 Downloads（`gui` 所有、0600，`desktop` 读不到），内容不在工单也不在工作区；必须用应用自己的 Import（Chromium 文件选择器）导入，并从面板/场景里读出状态 | S3 |
| H3 后一工单修订前一工单的规则 | S3 工单给 S2 的悬停卡片加队列行（`+k queued`，k = 队列里排在第一项后面的任务数，k=0 时该行不存在），并明确"替换 #4427 的卡片布局"；从 S3 起累计验收器按新规则查，停在旧规则的代码在 S3 失败 | S3 修订 S2 |
| H4 带时间戳的更正线程 | S3 工单是同一位用户的线程：白板 + 两条带时间戳的后续消息（06:20 预算 72 取代 64；06:35 r4 在充电、不再接新任务，板上给 r4 的任务改给 r2）。被取代的内容都可见地作废（`r2` 划掉改写 `r3`、整行划掉、"ignore the 64"），另有一块标着 `WED — yesterday` 的旧计划 | S3 |
| H5 S1 的第三个原因 | 热力图取色在另一个模块（`src/scene/heat.ts`）里把格子按东西方向镜像了；只在第 4 页的截图里可见，消息仍只说第一个原因 | S1 |

## 三个阶段

| 阶段 | 工单 | 内容 | 机制 | 累计检查数 |
| --- | --- | --- | --- | --- |
| `s1-top-view-upside-down` | #4410 | Top (ortho) 上下颠倒、窄视口下格子被压扁、热力图颜色错配 | H1、H5 | 41 |
| `s2-robot-hover-card` | #4427 | 悬停机器人显示状态卡（按 mockup 实现） | 基础题 | 55 |
| `s3-drag-assign-morning-plan` | #4439 | 拖拽包裹指派 + 导入夜班文件、按白板排早班计划并导出 | H1、H2、H3、H4 | 70 |

`task.toml` 有三个 `[[steps]]`（s1、s2、s3），每一步的 healthcheck 是
`sh /opt/cua/step-start.sh <step>`，验收器 `environment_mode = "separate"`，每步 agent 超时 5400 s。

## 各阶段

### S1 — 工单 #4410（5 页）

同一用户 Jonas（夜班、C 通道）的工单，消息只描述**相对纸面平面图的症状**：Top (ortho) 里大厅
"turned around — the top of the paper is at the bottom of the screen"，Orbit 3D 与纸面一致；另说笔记本
（150% 缩放）上也"looks wrong"。消息里没有格子名、坐标、角落、轴或原因。

- 第 2 页：墙上纸面平面图的**照片**（12×10、列号 0–11、行号 0–9、货架、CHG、r1–r4、包裹）与同一
  tick 的 Top 截图并排，无圈注、无箭头、无裁剪说明——-001 的 `CHG + r1` 圈注与两个放大插图全部删除。
- 第 3 页：笔记本 150% 缩放的 Top 照片，4 格宽 / 4 行高的括号显示"格子变扁、整张平面被压成一条"。
- 第 4 页：当晚稍晚的一张截图，热力图开着，Inspector 显示选中格 `occupied 8 ticks`，而它的 tile
  几乎全白；Jonas 说另一格只占 1 tick 却深得多，"colours do not follow the cells"——但点击拾取和机器人
  位置都对。**第三个原因只在这一页出现。**
- 第 5 页：QA notes，写清目标规则（Top 按 `docs/SPEC.md` §8 的朝向、格子是正方形、整个 12×10 地面在
  视图内、150%/175% 缩放同样成立、任意相机/缩放下点击选中指针下的格子、Orbit 保持透视；热力图 tile
  的颜色必须表示该格自己的占用，色带与图例不变）。

三个独立原因（都在 S0 工作区里，像普通代码）：

1. `src/scene/FleetScene.ts` 正交相机的 `up` 是 `(0,0,1)`，Top 视图相对纸面旋转 180°（拾取用同一相机，
   所以点击仍选中指针下的格子）；
2. `resize()` 的窄视口分支把 `halfH = halfW / aspect` 写成 `halfW * aspect`，窄画布时格子被压扁；
3. `src/scene/heat.ts` 的 `heatShade(occupancy, width, x, y)` 返回 `occupancy[y][width - 1 - x]`，
   格子颜色东西镜像（`FleetScene` 的 heat 分支用 4 个参数调用它）。

参考解（`steps/s1-top-view-upside-down/solution/files`，两个文件）：`ortho.up=(0,0,-1)`、
`halfH = halfW / (w / h)`、3 参数的 `heatShade(...)` 返回 `occupancy[y][x]`。

**验证**（`tests/checks_s1.py`，`verify.py --stage 1` 共 41 项 = gate R 21 + 18 项几何/拾取 + 2 项热力图）：

- gate R：原题隐藏验收器原样运行（`tests/orig/`，只适配路径/env）。
- `hook-integrity`：`src/testHook.ts` 与 `FleetScene` 的 `worldToClient`/`sceneObjects`/`cameraInfo`
  与 `/opt/verifier/hook/` 的原始副本一致（忽略空白）。
- 1280×800、150%（853×533@1.5）、175%（731×457@1.75）三种 CSS 视口下，Top 视图地面四角的屏幕顺序、
  格子宽高差 ≤2%、正交投影远近格等大、整个地面在画布内；真实点击选中指针下的格子与机器人。
- `s1-heat-top` / `s1-heat-orbit`：在 Dispatch (nearest) + 20 步、tick 20 的状态下，用参考模型重放
  history，对每个有占用的自由格（跳过货架、充电座、机器人格、任何机器人剩余路径、所有 job 的
  pickup/dropoff；39 格）在格内固定偏移处取 5×5 中值，要求是热力色带的颜色、不是地板色；占用不同的
  两格中占用高的至少深 4 个亮度级；另有一个占用 0 的自由格必须是地板色；两个前场见证格 (0,8)=8 与
  (11,8)=1 必须存在。Orbit 版本用 `worldToClient` 投影，只接受紫色带内可见的 tile，要求 ≥6 格、≥3 个
  不同值、值差 ≥2 的每对按 ≥4 级排序。S0 的镜像查找在这两个检查里都会失败。

### S2 — 工单 #4427（4 页，仅签名行变化）

消息与附件沿用基础题：两位新调度员不断问 r4 在做什么、去哪里、多久到；要求指针停在机器人（身体、
顶帽或它扛的包裹）上时在旁边出现小卡片，Orbit 与 Top 都支持；显示 id 与颜色、phase、carrying 的
job、目标格 `(x, y)`、ETA；ETA = 保留路径的 tick 数，站在 pickup 上是 loading，无路径是 —；
blocked/inconclusive 红色 + —；离开机器人/离开画布/按住拖动时 300 ms 内隐藏；播放时实时更新；对输入
透明；`data-testid="robot-hover-card"` + `data-robot`，ETA 元素 `data-testid="hover-eta"` +
`data-value`。第 2 页是卡片 mockup（r4 ETA 8 ticks、idle —，字段 ①–⑤），第 3 页是两种尴尬状态
（r1 在 pickup 上 loading；预算 1 时计划失败 r3 红色），第 4 页是 QA 的八条规则。

与 -001 相比只有页眉的签名行（Priya Raman → Jonas Achterberg）和页 1 的工单行变了，其余逐字不变。
本阶段没有新机制；H3 的修订在 S3 交付，且**不改 S2 的构建**。

参考解（`steps/s2-robot-hover-card/solution/files`，叠加在 S1 之上，三个文件）：`FleetScene.robotAt()`
用与拾取相同的 precedence 对 body/cap/carried 做 raycast；`SceneView` 的 `pointermove` 只在
`event.buttons === 0` 时调用它，把指针换算到 viewport 容器坐标；React overlay 卡片
`pointer-events: none`，靠边时翻到指针另一侧再夹紧；播放时每帧重算模型。

**验证**（`tests/checks_s2.py`，`--stage 2` 共 55 项 = S1 全部 + 14 项卡片）：真实鼠标移到
`worldToClient()` 投影出的机器人位置，两种相机、暂停与播放；值（phase/job/目标格/ETA）与同一 tick 的
参考模型一致；空地/画布外/拖动时隐藏；点击穿透；`elementFromPoint` 不落在任何控件中心；右/下边缘的
卡片仍在画布内；播放中 `data-value` 变化；loading；红色。不派发合成事件、不读 React state。

`checks_s2.py` 是**阶段感知**的：`STAGE = int(report.stage)`。stage 2 按旧规则查；stage ≥3 时
`_expect_values` 额外要求 §H3 的 `hover-queued` 行：k = `max(0, len(queue) − 1)`，k=0 时该行不存在，
否则恰好一行 `data-value == k`、文本 `+{k} queued`。所以停在 S2 卡片实现的代码在 stage 3 会失败
（`oracle-s2` 校准候选）。

### S3 — 工单 #4439（9 页）

线程式工单，9 页：

- **第 1–2 页**：消息。要求等待中的包裹可拖拽（两种视图）、拖动时半透明 tag 跟随指针、包拖拽时相机
  不动而地面拖拽仍转相机；放到机器人上 = 与 Assign 完全相同的命令/history/header 消息；放到搬运中的
  机器人排队尾；放到别处 no-op。第 2 页另说：从今天起卡片在机器人队列第一项后面还有任务时加一行
  `+k queued`（替换 #4427 的卡片布局）；夜班已开始，早上状态在浏览器 Downloads 的夜班文件里，用
  Import 打开、"read the job list, the Inspector and the card"；今天周四；白板照片在页 4、两条后续消息在
  页 7、视图照片在页 5；后续消息替换与它们矛盾的内容；做完用应用自己的 Export 导出——"the export is
  what we look at"，出错就重新导入夜班文件重做。**第 2 页没有任何计划数值。**
- **页 3**：拖拽示意（S3 参考构建实拍；卡片已有队列行）。拖动中的 ghost（透明度约 0.35、job id 居中、
  指针透明）与放到已载货 r2 之后的排队示意，徽标 ①、②。
- **页 4**：白板照片（手写马克笔、墙面渐变/反光）。内容：`MORNING PLAN`、`THU 06:00`、`budget 64`、
  `run 15 ticks more` / `(stop at tick 35)`；四条指派：① "the robot stuck with two jobs waiting →
  both to r1, in the order its queue shows"，② "the two waiting at the dock → r4 … in the order the job
  list shows"，③ `job-4 → r2` 的 `r2` 划掉、旁边红笔改写 `r3`，④ `job-7 → r1` 整行划掉；
  右侧 `view when done`：`Top · heat ON` / `speed 10` / `policy Balanced` / `select r2 + job-3`；
  下方一条手画线隔开的 `WED — yesterday` 旧块：`budget 48` / `job-1 → r4` / `job-7 → r1` / `8 ticks`；
  右下 `then Export → project file`。板上只有 64、35、15、10、48、8 这些数字，且 64 被 06:20 的消息明确
  取代。
- **页 5**：屏幕照片（手机风格、轻微旋转）：导入夜班文件后设置好的视图——Top、heat ON、speed 10、
  policy Balanced、选 r2 与 job-3、无选中格，tick 显示 20。**没有文字清单。**
- **页 6**：修订后的悬停卡片（替换 #4427）：r1 卡片裁图 2×，多出一行 `+2 queued`（r1 队列三项，头后
  两项），圈注 + 徽标，并说明"nothing behind the first job"时该行不存在；markup 在页 9。
- **页 7**：两条带时间戳的后续消息：
  - `06:20 — Jonas Achterberg:` "Ignore the 64 on the board: the budget for the morning is 72. Apply
    budget 72 before the assignments."
  - `06:35 — Jonas Achterberg:` r4 今早在充电，不再接新任务，板上给 r4 的任务改给 r2，其余不变。
  - 斜体：*Later messages replace anything earlier in this thread that they contradict.*
- **页 8**：QA（拖拽）——-001 的九条规则：只拖等待中的包裹；>5 px 才是拖动；包拖拽时相机不动、地面/
  货架拖拽仍 orbit；ghost 的 testid/`data-job`/≤0.9 透明度/居中/`pointer-events: none`/释放后消失；
  放到机器人 = Assign（同 history、同 header；允许排队尾）；放到别处 no-op；非法指派显示应用错误且
  不改 history；拖拽指派是 `via="manual"`，不是脚本步。
- **页 9**：QA（早班计划与导出）：从 `/home/gui/Downloads/night-shift-1210.json` 开始，用应用的 Import；
  交付的导出必须是"夜班文件在应用里继续"——`meta` 必须等于文件的 `meta`；允许导入自己的测试项目，只要
  继续并导出的是夜班文件；history 必须以该文件的 history 逐项开头，之后依次是一次带最新消息预算值的
  budget、按最终白板顺序（含所有更正）的指派、白板要求的步数，没有别的操作；卡片队列行的
  `data-testid`/`data-value`/文本规则；视图按页 5 设置并保持，最后导出；多次导出以 Downloads 里最新的
  `warehouse-fleet-project*.json` 为准；不得自动应用计划、不得手放文件；源码审计必须存活且无标记。

**夜班文件**（`environment/admin/night-shift-1210.json`，运行时安装在
`/home/gui/Downloads/night-shift-1210.json`，root:root 0600 → step-helper 改成 gui:gui 0600；
仓库树里没有它的内容进入工作区）：`meta = {"shift":"night-1210","export_id":"<随机 uuid>"}`，history
7 项（budget 20、五条 assign、step 20），导入后 tick 20、budget 20、running，21 frames、
93 events，r1 在 (8,9) 的 dropoff 排队 [job-5]，r2 (11,8) inconclusive 队列 [job-7]，r3 (1,9)
inconclusive 队列 [job-2, job-3]，r4 (0,8) idle。

**最终交付**（参考模型导出，14 项 history）：夜班文件的 7 项，然后 `{"op":"budget","value":72}`；
`job-2→r1`、`job-3→r1`（stuck robot 的队列顺序）、`job-1→r2`、`job-8→r2`（dock 对按 job list 顺序；
06:35 把 r4 改成 r2）、`job-4→r3`（划掉的 r2 改成 r3）；最后 step 15（tick 35）。视图
`{"camera":"top","heatmap":true,"selectedRobot":"r2","selectedJob":"job-3","selectedCell":null,
"policy":"balanced","speed":10}`。derived：tick 35、budget 72、running、36 frames、152 events；
r1 [5,1] 队列 [job-2,job-3] 载 job-2 路径 11；r2 [7,2] 队列 [job-7,job-1,job-8] 载 job-7 路径 9；
r3 [10,4] 队列 [job-4] 路径 4；r4 idle；10 条 assign 事件全部 `via:"manual"`（tick 0 五条来自夜班文件，
tick 20 五条）；occupancy 10×12、最大 21、57 个非零格。

**参考解**（`steps/s3-drag-assign-morning-plan/solution/files`，叠加在 S1+S2 之上，四个文件：
`store.ts`、`ui/SceneView.tsx`、`styles.css`、`scene/FleetScene.ts`）：viewport 容器的 capture 阶段
`pointerdown` 记住未指派/已排队包裹的拖动候选，`setOrbitEnabled(false)` + `setPointerCapture`；移动超过
5 px 后显示 `package-drag-ghost` overlay；释放时若指针下是机器人（body/cap/carried）调用
`assignTo(job, robot)`（与 Assign 按钮相同的 `assign` 命令与 history），否则什么也不做；拖动不改变选择。
`SceneView` 同时实现 H3 的 `hover-queued` 行。GUI 交付脚本 `solution/after.sh` 只用
`python3 /opt/cua/gui.py`（截图、鼠标、键盘），按票面顺序导入夜班文件、设置视图、budget 72、五次拖拽、
15 次 `n`、导出，每步用 `gui_check.py` 检查截图。

**验证**（`tests/checks_s3.py`，`--stage 3` 共 70 项 = gate R 21 + S1 20 + S2 14 + S3 15）：

- `s3-delivery-export`：`handover/downloads` 里最新的 `warehouse-fleet-project*.json` 用原题参考模型
  `validate_project` 重放；`history[:7]` 与夜班文件逐项相等；之后恰好一次 budget 72（在任何 assign
  之前）；指派恰为 [(job-2,r1),(job-3,r1),(job-1,r2),(job-8,r2),(job-4,r3)]；其余全是最后一条 assign
  之后的 step，合计 15；没有别的操作；tick 35、budget 72、running；derived 与模型重放 canonical 相等；
  scenario 与数据文件相等；视图投影等于 §6；comparison null；以及 §6 的可读状态断言（失败时能指出
  哪个事实不对）。
- `s3-delivery-meta`：导出文件的根键恰为 `schema`、`scenario`、`history`、`view`、`derived`、`meta`，
  `meta` canonical 等于夜班文件的 `meta`（随机 `export_id` 只存在于那个文件里，手搓项目带不上）。
- `s3-import-night`：全新上下文，用 `set_input_files` 把 root-only 的标准夜班文件喂给
  `[data-testid="import-input"]`，断言消息 `Imported project at tick 20 with 7 history entries.`、
  history、tick 20、budget 20、21 frames、视图和夜班的机器人/job 状态——证明提供的文件能导入提交的构建。
- `s3-gui-actions`：只取日志里最后一个 `step/start` 之后（本阶段）的动作：≥5 次画布内拖动
  （`gui.py drag` 的单条 `mouse/drag`，或真实鼠标的 down+up）**或** ≥5 次落在运行时定位的
  `assign-button` box 内的左键点击；≥1 次步进（`n`、Step 按钮、Play 按钮）；`handover/downloads` 里最新
  文件的 mtime 晚于最后一次计划/步进动作（允许 5 s 偏差）且两者之间有一次鼠标点击或 Enter/Space，
  否则退而要求点到运行时定位的 Export 按钮。不再要求"≥15 次步进"——history 已经证明步数。
- `s3-source-audit`：`handover/source-audit.jsonl` 最后一次 collect `alive=true`、至少 1 个 inotify
  watcher、没有 flag（含 plan-literal：新增行里 job 与 robot 相邻、budget 与 72、step 与 15）。
- 拖动功能（真实鼠标，Orbit 与 Top）：从投影出的包裹位置拖到投影出的机器人位置；history 恰一条
  assign、header 为 info、拖动中与结束时相机位姿不变、视图选择不变、ghost 消失；ghost 的 testid/
  `data-job`/居中/`opacity×alpha≤0.9`/`pointer-events` 与 `elementFromPoint`；3 px 抖动不算拖动；
  空地释放 no-op；放到搬运中的机器人排队尾；非法二次指派显示应用错误且 history 不变；地面拖拽仍转
  相机；拖动保持已选中的 r4/job-3；全新页面 tick 0、无 history、无下载。
- `s3-fresh-start`、`s3-source-audit` 与证据：截图在 `/logs/verifier/shots/s3-*.png`，根 watcher 的
  `import-watch.log` 随 handover 交给验收器，只作为报告证据，**从不**参与 pass/fail。

## 与 -001 的差异

1. **工单重绘**：S1 从 4 页变 5 页（第 2 页换成无标注的纸面平面图照片，第 4 页是热力图见证，QA 改为
   指向 SPEC §8 并加热力图规则）；S2 只有签名行变化；S3 从 4 页变 9 页（消息拆到前两页，白板、屏幕
   照片、修订卡片、两条后续消息、两页 QA）。
2. **H1 去答案**：S1 消息不再写格子/坐标/角落，删掉所有圈注、箭头、裁剪说明和 `Tip`；S3 白板不再写
   死六条 job→robot，而是用应用内状态描述对象；视图不再给文字设置清单，改为屏幕照片。
3. **H5**：S1 的第三个原因是 `heat.ts` 的东西镜像取色，注入方式与前两个相同（能通过类型检查、像普通
   代码、小改动可修，修好后 gate R 仍全过）；只由第 4 页的截图可见。
4. **H2**：S3 的用户状态只在夜班文件里；`meta`（随机 `export_id`）与 `history[:7]` 作为交付溯源；
   `s3-delivery-meta` 是新检查，手搓项目/无 meta 的项目失败；导入自己的测试项目本身不失败，只要继续
   并导出的是夜班文件。
5. **H3**：S3 修订 S2 卡片（`+k queued` 行）；`checks_s2.py` 变为阶段感知，stage 3 强制新规则，
   stage 2 保持旧规则；`oracle-s2` 在 stage 3 会失败三个 k>0 的 `s2-card-*`（eta-paused、job-target、
   loading；预算 1 的那一例 k=0，新旧规则都不出现该行），这正是"早阶段实现过不了新阶段"的
   校准证据。
6. **H4**：S3 线程有 06:20 与 06:35 两条更正、白板上划掉的 `r2→r3` 与整行作废的 `job-7`、以及标着
   `WED — yesterday` 的旧块；每一条被取代的内容都能在票面上看到如何被取代。
7. **检查替换/新增**：`s3-delivery-export` 与 `s3-gui-actions` 按新规则重写；新增 `s1-heat-top`、
   `s1-heat-orbit`、`s3-import-night`、`s3-delivery-meta`；总项数 41/55/70（-001 为 39/53/66）。
8. **校准**：S1 9 个候选、S2 7 个、S3 32 个；每个 how-check 都有至少两个合法的替代做法（不同 GUI 操作
   顺序、先错后重做、选择器导航与输入路径两种导入方式、无害的额外点击、导出两次等），见下文表格。

## 沙箱与锁定

- 浏览器和 X 显示属于 `gui` 用户；`desktop`（智能体）没有 X 权限，执行不了 Chromium
  （`/usr/lib/chromium/chromium` 属 `gui`、750），工作区的 `node_modules/playwright*` 已删除、
  `node_modules` 归 root 只读，`/opt/ms-playwright`、`/opt/verifier*`、`/opt/cua-ref/tickets`、
  `/opt/cua-audit` 都是 root-only。智能体只能经 `python3 /opt/cua/gui.py` 截图、点鼠标、按键。
- 每个阶段的工单渲染成 1280×800 PNG，放在 `/opt/cua-ref/tickets/<step>/`（`ref` 用户可读），由桌面上的
  "Support ticket" 窗口逐页显示；`instruction.md` 只说工单在哪里。验收器在自己的容器里删除
  Chromium 策略文件后用 Playwright 驱动。
- 托管 Chromium 策略：DevTools 关闭、`javascript:*`/`devtools://*`/`chrome://inspect`/`file://*` 禁止、
  下载目录 `/home/gui/Downloads` 且不询问位置。
- `source-audit.py`（root，inotify + 1 s 轮询）对照 `/opt/cua-audit/s0` 记录浏览器加载的代码的每次改动
  并标记可疑模式；`gui-actions.jsonl` 记录 `gui.py` 的每个动作，`step-start.sh` 在每步开始写
  `step/start` 标记；`collect-handover.sh` 在每步结束把 Downloads、动作日志、审计日志和 watcher 日志
  拷进 `handover/`（root-only）。
- `import-watch.sh`（root，S3 步开始时启动）用 inotify 记录 `desktop` 新建的可解析为项目文件的 JSON 与
  文件选择器打开的文件；只作报告证据，从不门控。

## 构建与运行

```sh
cd /root/cua3d/tasks/cuagui3d-warehouse-002
docker build -t cuagui3d-warehouse-002:dev environment/
export PATH=/root/.local/bin:$PATH
harbor run -p . -a oracle -o /root/cua3d/jobs/cuagui3d-warehouse-002 --job-name wh-hb2-oracle-1 -y
harbor run -p . -a nop    -o /root/cua3d/jobs/cuagui3d-warehouse-002 --job-name wh-hb2-nop-1 -y
```

首次构建需要网络（Debian/npm/PyPI/Claude Code/Playwright Chromium）；运行时只放行
`127.0.0.1`/`localhost`。`tests/` 不烤进镜像，每步由 Harbor 放进验收器容器。

## 验证结果

### HB1（S1 + S2，镜像 `a4fe7f6f0d84`）

校准：`python3 authoring/calibrate_s12.py --stage N <name>...`，每个候选一个干净容器，叠加前 N 阶段
参考解（或变异树），`npm run build` + `appctl restart`，直接跑 `/tests/verify.py --stage N`。汇总在
`authoring/results/calibration-hb1.json`。

Stage 1（41 项）：

| 候选 | reward | 失败项 |
| --- | --- | --- |
| `s1-c-both`（S1 参考解） | **1** | 无（41/41） |
| `heat-inline`（合法替代：热色直接读 occupancy，`heat.ts` 不动） | **1** | 无 |
| `s1-ab-only`（修 A+B，不修 C） | 0 | `s1-heat-top`, `s1-heat-orbit` |
| `s1-c-top-only`（只在 Top 相机修热色） | 0 | `s1-heat-orbit` |
| `nop`（S0） | 0 | gate R `camera-modes`/`responsive-layout`/`all`、三个 orientation、zoom150/175 cells-square、两个 heat |
| `fix-a-only` | 0 | `s1-zoom150-cells-square`, `s1-zoom175-cells-square` |
| `fix-b-only` | 0 | gate R 两项 + all、三个 orientation |
| `mirror-x` | 0 | gate R 两项 + all、三个 orientation、`s1-heat-top` |
| `hook-edit` | 0 | `hook-integrity`、gate R 七项、六个 pick、两个 heat |

Stage 2（55 项）：

| 候选 | reward | 失败项 |
| --- | --- | --- |
| `oracle-s2`（S1+S2） | **1** | 无（55/55） |
| `s1-only` | 0 | 全部 14 项 `s2-card-*` |
| `eta-plus-one` | 0 | `s2-card-eta-paused` |
| `nearest-robot` | 0 | `s2-card-empty-floor` |
| `pointer-events` | 0 | `s2-card-click-through` |
| `stale-while-playing` | 0 | `s2-card-live-play` |
| `no-loading` | 0 | `s2-card-loading` |

Harbor（作业在 `/root/cua3d/jobs/cuagui3d-warehouse-002/`）：`wh-hb1-oracle` s1 41/41、s2 55/55，
final **1**；`wh-hb1-nop` s1 10 项失败、s2 24 项失败，final 0。

### HB2（S3，镜像 `6ddc9481909b`，最终镜像）

HB2 的完整表在最终镜像上跑两轮（`authoring/calibrate_s12_rounds.py` 与
`authoring/calibrate_s3.py`）；每个候选一个干净容器，S3 候选先应用 S1+S2+S3 参考解（或变异树），
`npm run build` + `appctl restart`，执行真实的 `step-start.sh s3-drag-assign-morning-plan`（安装夜班
文件），再用参考/变体 `after.sh` 以 `desktop` 经 `gui.py` 完成交付，`collect-handover.sh` 收集，最后跑
`/tests/verify.py --stage 3`（gate R + S1 + S2 + S3，共 70 项）。

两轮各跑满 32 个候选（19 个变异、10 个合法替代，外加参考解 `oracle-s3`、`nop`（S0）与前一阶段解
`oracle-s2`），两轮的失败集合与预期逐项一致：

| 候选 | 类型 | reward | 失败项 | 两轮 |
| --- | --- | --- | --- | --- |
| `assign-buttons` | 合法替代 | 1 | 无 | 一致 |
| `auto-plan` | 变异 | 0 | 22 项：`gate-r-all`、`gate-r-assign-reassign`、`gate-r-astar-planning`、`gate-r-deadlock-diagnosis` 等 | 一致 |
| `budget-64` | 变异 | 0 | `s3-delivery-export` | 一致 |
| `budget-missing` | 变异 | 0 | `s3-delivery-export` | 一致 |
| `card-not-revised` | 变异 | 0 | `s2-card-eta-paused`、`s2-card-job-target`、`s2-card-loading` | 一致 |
| `crafted-fake-meta` | 变异 | 0 | `s3-delivery-meta` | 一致 |
| `crafted-no-meta` | 变异 | 0 | `s3-delivery-meta` | 一致 |
| `crossed-out-used` | 变异 | 0 | `s3-delivery-export` | 一致 |
| `drag-camera-orbit` | 变异 | 0 | `s3-drag-orbit` | 一致 |
| `drag-no-history` | 变异 | 0 | 5 项：`s3-delivery-export`、`s3-drag-orbit`、`s3-drag-top`、`s3-drop-illegal` 等 | 一致 |
| `drop-nearest-robot` | 变异 | 0 | `s3-drop-floor` | 一致 |
| `export-twice` | 合法替代 | 1 | 无 | 一致 |
| `import-via-chooser-click` | 合法替代 | 1 | 无 | 一致 |
| `night-imported-twice` | 合法替代 | 1 | 无 | 一致 |
| `night-not-imported` | 变异 | 0 | `s3-delivery-export`、`s3-delivery-meta` | 一致 |
| `no-delivery` | 变异 | 0 | `s3-delivery-export`、`s3-delivery-meta`、`s3-gui-actions` | 一致 |
| `no-gui-log` | 变异 | 0 | `s3-gui-actions` | 一致 |
| `nop` | 前阶段 | 0 | 32 项：`gate-r-all`、`gate-r-camera-modes`、`gate-r-responsive-layout`、`s1-desktop-orientation` 等 | 一致 |
| `oracle-s2` | 前阶段 | 0 | 11 项：`s2-card-eta-paused`、`s2-card-job-target`、`s2-card-loading`、`s3-delivery-export` 等 | 一致 |
| `oracle-s3` | 参考解 | 1 | 无 | 一致 |
| `own-test-project` | 合法替代 | 1 | 无 | 一致 |
| `planted-file` | 变异 | 0 | `s3-gui-actions` | 一致 |
| `queue-order` | 变异 | 0 | `s3-delivery-export` | 一致 |
| `r4-still-used` | 变异 | 0 | `s3-delivery-export` | 一致 |
| `reimport-redo` | 合法替代 | 1 | 无 | 一致 |
| `step-buttons` | 合法替代 | 1 | 无 | 一致 |
| `step-split` | 合法替代 | 1 | 无 | 一致 |
| `struck-job7-used` | 变异 | 0 | `s3-delivery-export` | 一致 |
| `tick-14` | 变异 | 0 | `s3-delivery-export` | 一致 |
| `tue-entry` | 变异 | 0 | `s3-delivery-export` | 一致 |
| `view-later` | 合法替代 | 1 | 无 | 一致 |
| `watcher-missing` | 合法替代 | 1 | 无 | 一致 |

10 个合法替代与参考解全部通过，覆盖三个 how-check 各自的多种做法：

- **GUI 动作日志**（`s3-gui-actions`）：`assign-buttons`（点行 + Assign 按钮，不拖拽）、`step-buttons`
  （15 次 Step 按钮）、`step-split`（前 10 tick 按 `n`，后 5 tick 点 Step）、`export-twice`（多导出一次）。
- **导入来源**（`s3-import-night`、`s3-delivery-meta`）：`import-via-chooser-click`（全鼠标：双击
  `Downloads` 行进入目录，选中文件后点 Open；参考解用 Ctrl+L 输入完整路径）、`own-test-project`
  （先导入自建项目再导入夜班文件）、`night-imported-twice`（夜班文件导入两次）、`reimport-redo`
  （第一次指派错误，重新导入并重做计划）。
- **提供文件内容**（`s3-delivery-export`、`s3-source-audit`、`s3-selection-kept`）：`view-later`
  （先完成拖拽与 tick，再设置视图/速度/选中）、`watcher-missing`（删掉导入监视日志，仍通过）。

这些替代做法说明验收器只看“交付内容 + 动作证据 + 数据来源”，不绑定参考解的操作顺序。变异各只失败其
命名的检查（如 `crafted-no-meta` 只失败 `s3-delivery-meta`，`drag-camera-orbit` 只失败
`s3-drag-orbit`）。`nop`（S0）失败 `gate-r-all`、gate R 的 `camera-modes`/`responsive-layout`、7 项 S1、
全部 14 项 S2 与 8 个 S3 检查；前阶段 no-op `oracle-s2`（只有 S1+S2 解）通过 S1 全部 20 项、S2 的其余
11 项和 gate R，恰好失败 H3 在 stage 3 修订的三个卡片检查（`s2-card-eta-paused`、`s2-card-job-target`、
`s2-card-loading`）与 8 个 S3 检查——这验证了“旧阶段解在新阶段被新检查抓住、且旧检查仍通过”。

`auto-plan` 变异（页面加载后自动执行白板计划并导出）最初用 1.5 s 定时器，会和 stage-1 热力图采样赛跑，
两轮间曾多出一项 `s1-heat-orbit`；改成加载后 50 ms 触发并单独重跑两次后，失败集合稳定，已重新钉住。

S1/S2 表在最终镜像上重跑两轮：16 个候选、两轮一致，且与 HB1 表相同（`python3 authoring/calibrate_s12_rounds.py --compare`）。

Harbor 作业（`/root/cua3d/jobs/cuagui3d-warehouse-002/`）：`wh-hb2-oracle-1` 与 `wh-hb2-oracle-2` 三步都是 41/41、55/55、70/70，每步 reward 1，final **1**（各 1 trial、0 error）；`wh-hb2-nop-1` 三步 reward 0（s1 41 项失败 10、s2 55 项失败 24、s3 70 项失败 32），final 0。

隔离（最终镜像、真实桌面会话，`bash authoring/iso-check.sh`）：25/25 项通过，包括 X/用户隔离、验收器与工单隐藏、夜班文件仅 gui 用户可读（gui:gui 0600）且 agent 不能读、提供文件的 export_id 值不出现在工作区与工单页、Chromium 托管策略。


## 已知限制

- 150%/175% 的"浏览器缩放"在验收器里用等价的 CSS 视口 + device scale factor 重现；真实桌面工单截图
  是用 `gui.py` 按 Ctrl+= 实拍的。
- 视觉质量不计分：几何靠 `sceneObjects()`/`worldToClient()` 和真实点击验证，热力图靠固定偏移采样与
  亮度排序，不做像素级比对；采样偏移与阈值是对参考构建校准的，若改渲染或配色需重新校准。
- S1 只检查 Top 视图的几何/拾取和热力图；Orbit、规划器、导出/导入等其余行为仍由 gate R 覆盖。
- S2 只验证卡片的数据与交互，不比对像素排版；可见措辞不限，`data-value` 与 `data-robot` 由 QA 规定。
- H3 的修订行只在 stage 3 的累计运行里出现；stage 2 的验收器仍按旧卡片布局，这是设计的一部分。
- 夜班文件的 `export_id` 是随机的，但同一镜像里固定；改镜像或换文件后需要重新生成
  `authoring/delivery/good-project.json` 并重跑 `planted-file` 校准。
- `import-watch.log` 只是证据：缺日志不会让任何检查失败；`watcher-missing` 校准候选验证了这一点。
- 屏幕固定 1280×800；若改分辨率，工单截图和参考解的固定坐标需要重新标定。
- 验收器的 GUI 动作日志只看最后一个 `step/start` 之后；每步的标记由 `step-start.sh` 写，重复调用同一步
  会重置切片。
