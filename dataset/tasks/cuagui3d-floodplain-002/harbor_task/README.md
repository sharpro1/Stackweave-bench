# cuagui3d-floodplain-002：洪泛地形强 GUI 三阶段题（HB2）

## 概述

Harbor 0.24 多步任务，基于 `floodplain-terrain-response-3d`（Svelte 5 + TypeScript + Three.js /
WebGL2 的虚构 20×20 洪泛沙盒）。三个连续工单，最终奖励取第三步
（`multi_step_reward_strategy = "final"`）：

| 步骤 | 工单 | 内容 | 检查数 |
|---|---|---|---|
| `s1-click-picks-wrong-cell` | #7301 | 点击选错格（三个原因） | 13 |
| `s2-depth-bands` | #7314 | 按水深刻度给水面分带着色 | 21（累计） |
| `s3-saved-view-levee-plan` | #7322 | 保存视角 + 导入工程 + 四带修订 + 堤坝方案交付 | 34（累计） |

本目录是 `cuagui3d-floodplain-001` 的 `cp -a` 硬化副本，任务 id 已全部改为 `-002`；-001 未改动。
HB1 完成 S1、S2 的硬化；HB2 完成 S3（H1 目标视角、H2 用户工程文件、H3 规则修订、H4 追问与修正）、
`task.toml` 三步、34 项检查与全部验证。逐项设计与公平性论证见 `authoring/HARDENING.md`、
`authoring/FAIRNESS.md`，当前状态见 `STATUS.md`。

## 相对 -001 的变化（brief 要求列出）

**S1（#7301，13 项）**
- 新增第三个缺陷 C（H5）：`ProfileChart.svelte` 的橙色选中轮廓 `rect.sel` 画在转置坐标上
  （row/column 写反），而 `selected`、`data-selected` 与 “Selected cell” 面板都是对的；只有
  `row != column` 时可见。新增 `s1-profile-highlight`：验证器真实点击后读轮廓所在
  `g[data-testid="profile-cell"]` 的 `data-row`/`data-col`，row 与 column 两个轴各测一次。
- 票 #7301 由 4 页变 5 页（新第 4 页为剖面面板，圈出错误轮廓）。第 1 页只描述 A 类症状（点地形
  偏到指针右下），不提水面、不提剖面轮廓；B、C 只在附件页的截图里可见。第 2/3 页图注不再复述
  Row/Column 数值（H1）；QA 页改为中性表述。
- 其余不变：A（NDC 未减画布原点）与 B（水面 `hit.instanceId` 未映射 `waterCells`）与 -001 完全
  相同；4 个顶层 gate 与 8 个 terrain/water 点击检查保留。

**S2（#7314，21 项）**
- 票面删除全部 hex/rgb/颜色名（H1）：第 2 页 mockup 改用 220×120 大色块给出三带，标签与阈值只
  用文字；第 4 页 QA 只写“每通道 ±3 以内可接受”。色块经票窗 → `gui.py screenshot` 路径的实测
  误差为 0/通道。
- `s2-legend-bands` 从 `rgb()` 精确相等改为每通道 ±3，参考值来自 `tests/reference_s2_pixels.json`
  的校准表；`s2-rendered-pixels` 方法不变，参考色重新校准。新增 `set_stage(3)` 分支（S3 的四带
  规则），HB1 中休眠。
- 其余 5 个 instance-colour 检查、`s2-legend-layout` 与 -001 相同。

**S3（#7322，34 项）**
- 票面由 5 页扩为 7 页（H4）：周二留言（两个任务 + Downloads 里的工程）、相机栏 mockup、目标视角、
  白板方案、周三 11:05 的四带修订（H3）、周四 16:40 的两条更正（缺口北移一格、第 11 行第 6 列
  的新格取消）、QA 说明。被取代的内容都有可见标记（`Tue (old)`、划掉的格子、周四的明确措辞）。
- H1：目标视角只以第 3 页的**画布元素截图**给出（相机栏、罗盘、说明文字全部不在图内）。它只能从
  Reset view 用相机栏按钮到达：Orbit right ×4、Tilt down ×1、Zoom in ×2。按钮序列不出现在任何
  地方；对 ≤9 次按压可达的 939 个姿态做过唯一性枚举，最接近的替代姿态平均绝对差 19.322/255。
- H2：`step-start.sh` 在开局把真实工程 `riverbend-plan-w49.json` 放进 `/home/gui/Downloads`
  （gui:gui 0600，24776 B），desktop 不可读、工作区里没有。必须通过应用的 Import 按钮、经
  Chromium 文件选择器（用 `gui.py` 驱动）导入，并从应用里读出 scenario B 已有的堤坝。导入证据的
  唯一失败条件是导出工程的 `history` 不以提供的三条记录开头；watcher（`h2-watch.py`）只写报告
  证据，不再判失败（R2）。
- H3：第 5 页把 S2 的三带规则改为四带：`1 wu` ≤1、`2 wu` 1<d≤2、`3 wu` 2<d≤3、`4+ wu` >3；
  stage 2 仍用三带，stage 3 起同一批检查改用四带。新增 `s2-december-bands`：导入提供工程，从
  保存的 tick 3 走到 tick 6，在 (9,7)=深度 4、`4+ wu`、(14,8)=深度 3 处核对实例色与渲染像素。
- 交付检查 5 项：保存视角（localStorage）、导出工程（结构 + 回放 + history 前缀）、导入证据、
  源码审计、GUI 动作日志。`s3-gui-action-log`（R5）用计数规则替代逐格归因：在 scenario B 被选中
  后，拦住“测量带”内至少 4 次 barrier 切换点击；导出文件的 mtime 不得早于最后一次改变状态的
  GUI 动作（5 s 宽限），且两者之间要有一次左键点击或 Enter/Space。
- `task.toml` 加回第三步（`stages = 3`）。

## 强 GUI 机制

- 智能体是 `desktop`，连不上 X，不能自己启动浏览器；只能用 `python3 /opt/cua/gui.py`
  （screenshot / click / drag / scroll / press / focus / write）看屏幕和操作，应用窗口由 `gui`
  用户在 Xvfb :101 上运行（1280×800）。
- 需求只以图片形式出现在桌面的 “Support ticket” 窗口里（`ref` 用户，`/opt/cua-ref/tickets/<step>/`，
  root:ref，其他用户不可读），左右方向键翻页；应用里、文件里都没有工单正文。每一步的 step
  healthcheck 先关掉上一步的票窗（`pkill -u ref`），再以 `ref` 身份显示本步目录。
- 交付（浏览器 Local Storage、Downloads）在 GUI 里完成，由 `collect-handover.sh` 收集到
  `handover/`；收集前先正常停掉 Chromium，Local Storage 才会落盘。
- 锁定：Chromium 管理策略禁用 DevTools 和 `javascript:` / `devtools://` / `file://`；Chromium 只有
  `gui` 组可执行；工作区 `node_modules` 删除 Playwright 三件套，目录 root 所有只读（Vite 缓存
  除外）；root 的源码审计（inotify + 每秒轮询）记录浏览器加载代码的任何改动，基线
  `/opt/cua-audit/s0`；每步开始时检查“没有预置的本地状态”（fresh start）。

**H1–H5 与三步的对应**

| 机制 | 含义 | 用在哪一步 |
|---|---|---|
| H1 | 需求只给观察（截图、图注、阈值文字），不给可直接抄的数值 | S1、S2、S3 |
| H2 | 用户的真实状态只在应用里（Downloads 工程文件，经应用导入后才能读） | S3 |
| H3 | 后一张工单修订前一张的规则（三带 → 四带） | S3 |
| H4 | 工单是带时间戳的追问串，后页更正前页 | S3 |
| H5 | S1 在原有缺陷之外再加第三个缺陷（剖面轮廓画错柱子） | S1 |

## S1 设计（工单 #7301，13 项）

三个原因，A 写在留言里，B 只在附件 2/3，C 只在附件 4：

- **A（留言）**：`SceneManager.pick()` 把指针换算成 NDC 时没有减去画布原点
  （`clientX / rect.width` 而不是 `(clientX - rect.left) / rect.width`），地形选择整体偏到指针
  右下方。
- **B（附件 2/3）**：命中的是半透明水面网格时，`hit.instanceId` 是水的实例序号，却被直接当地格号
  使用（没有经过 `waterCells` 映射），水面上点击会选到远处一个深度 0 的干格。
- **C（附件 4）**：`ProfileChart.svelte` 把含 `rect.sel` 的选中轮廓画在转置坐标上（row/column 写
  反），而 `selected`、`data-selected` 与 “Selected cell” 面板都是对的。所以点击本身选对了格，
  剖面图的轮廓却落在另一根柱子上；row 轴与 column 轴各测一次，只换一个轴不够。

附件页（5 页）：1 留言（只说 A 类症状，并要求“所有显示选中格的地方都一致”）；2 起始视角，红箭头
是点击处、橙圈是黄色轮廓实际落点，图注不含 Row/Column 数值；3 按 Play 几秒后点河面，选中一个
depth 0 的干格；4 右侧面板（滚动到剖面图），橙圈圈住错误柱子；5 QA 说明（两条：显示与指针一致、
布局不变）。`instruction.md` 只列页序，不写原因与数值。

验收（`tests/verify.py 1`，13 项，全过才 reward 1）：delivered-build、hook-integrity、
gate-r-original-contract（原始隐藏验证器 17 项）、app-loads，4 种相机/窗口状态下各一对
**terrain / water** 点击检查（default-camera、after-buttons、after-drag、scrolled-page，共 8 项），
以及 `s1-profile-highlight`。每个点击点由验证器自己的射线（`tests/geometry.py`，几何移植自原
`geometry.ts`）在指针的 3×3 邻域都稳定命中同一格才采用；点击后比较 `getState().selected` 与
“Selected cell” 面板的 Row / Column / Depth。`s1-profile-highlight` 真实点击后读包含 `rect.sel`
的 `g[data-testid="profile-cell"]` 的 `data-row`/`data-col`，要求与 `getState().selected` 一致，
并分别在 row 轴、column 轴各测一次。

## S2 设计（工单 #7314，21 项）

要求只出现在票图里（第 2 页 mockup；第 3 页是 scenario B、tick 4、选中 row 9 column 3、其
Depth (wu) = 2 的截图）。票面**不含任何 hex/rgb/颜色数值**：

- 水面网格的**每个实例**按当前 tick 该格深度着色：`1 wu`（depth ≤ 1）、`2 wu`（1 < depth ≤ 2）、
  `3+ wu`（depth > 2）；阈值含上界，depth 2 属于 “2 wu”。颜色以 instanceColor 存在原有
  `water` InstancedMesh 上。
- 第 2 页 mockup 用 220×120 的大色块给出三带颜色（60 px 行距），标签与阈值以文字给出；第 4 页
  QA 说明只写“每通道 ±3 以内可接受”，不写颜色值。图例必须显示这三项，顺序、标签与 mockup 一致；
  水的透明度和“每湿格一根水柱”的规则不变。
- 所有改变深度的路径都要重算：Play/Step 到任意 tick、Reset、加/删 barrier、切换 scenario A/B、
  脉冲编辑、horizon、undo、导入 project。
- 校验：`tests/checks_s2.py` 的 8 项：instance colours 在 tick 3/6/12、Reset 后、加 barrier 后、
  scenario B、导入 fixture 后各检查一次（读钩子 `scene` 里的 `water` 网格的实例矩阵和
  instanceColor，按格号深度比对每通道 ±3，并要求恰好一个实例/湿格）；`s2-rendered-pixels` 把
  应用切到已知三带深度的导入 fixture、tick 1、顶视相机，用 `tests/reference_s2_pixels.json` 里
  从 oracle 构建校准的每带参考色分类每格多个像素（离格边 0.13 格、每点 3×3 射线验证归属，抗
  SwiftShader 抖动）；`s2-legend-bands` 对每带每通道 ±3，`s2-legend-layout` 在 1440×900 和
  900×650 检查标签、不透明小色块、顺序、数量与图例位置（画布下方且不压相机按钮）。旧的单色
  `#2b7bd6` 色块出现即失败。

S2 解法（`steps/s2-depth-bands/solution/apply.py`，在 S1 已修好的工作区上打补丁）：把水材质改成
白色、无自发光，给 InstancedMesh 分配 instanceColor，`updateWater()` 内每个实例
`setColorAt(n, waterBandColor(d))` 并置 `needsUpdate`；`Viewport.svelte` 的图例换成三项。
`solve.sh` 依次打补丁、`npm run build`、`appctl restart`。在 stage 3，同一份代码必须再实现四带
（解法 `steps/s3-saved-view-levee-plan/solution/apply.py` 在 S2 基础上改四带表）。

## S3 设计（工单 #7322，34 项）

**票面（7 页，`environment/tickets/s3-saved-view-levee-plan/01..07.png`）**

1. 周二留言：两个任务（相机栏的 Save view / Saved view；按白板做 scenario B 的堤坝方案），并说明
   上周的工程在 Downloads 里；要求用应用自己的 Import 打开它，`history` 条目按原顺序保留在导出里。
2. 相机栏 mockup：Save view / Saved view 的位置、标签、禁用态与行为。
3. 目标视角：只有画布的元素截图，没有相机文字。
4. 白板：在上周方案上标出划掉的两格、箭头后的新增格、`Tue (old)` 标记（明确“不属于本周方案”），
   并要求 scenario A 保持原样。
5. 周三 11:05：把 #7314 的三带规则改为四带（含新图例 mockup），并说“我发你的文件里 12 月的运行
   达到深度 4”。
6. 周四 16:40：两条更正——缺口北移一格（旧缺口保持开放，只有标为 barrier 的格子才是 barrier）；
   第 11 行第 6 列的新格取消。
7. QA：保存视角的存储与行为、目标视角的可达方式、方案规则、导入与 history、最终状态、四带修订、
   不要新增标签/覆盖层。最后一句“页与页冲突时以最新页为准”。

**H1 保存视角。** Save view 把当前 position/target 存进 `localStorage["floodplain.savedView"]`，
Saved view 精确恢复；刷新后仍在。目标姿态只能从 Reset view 用相机栏按钮到达（7 次按压），
截图不含任何相机读数。

**H2 提供工程与导入。** `riverbend-plan-w49.json`：schema/name/width/height/cell_size/elevation/
ticks/pulses/scenarios/active_scenario/view/history/results；name “Riverbend week 49 levee plan”；
scenario A 的 barriers `[[9,9],[9,10],[10,9],[10,10],[14,6]]`；B 的 baseline
`[[3,5],[4,6],[5,6],[6,5],[7,6],[8,6],[9,6]]`；脉冲 p1 tick0 `[[2,2],[17,17]]` d3、p2 tick2
`[[10,2]]` d2、p3 tick4 `[[2,17]]` d1、p4 tick5 `[[9,7]]` d6、p5 tick5 `[[14,8]]` d5；初始视图
`{"tick":3,"selected":[9,2],"profile_axis":"row"}`；active A；history 三条：
`2026-11-26 09:14 … imported from the planning office`、`2026-12-01 16:40 … November survey`、
`2026-12-04 10:05 … saved before the Thursday briefing`。导入后 tick 6 的 A 在 (9,7) 深度 4、
(14,8) 深度 3（B 中为 5 和 3，因为 (9,6) 是 B 的 barrier）。`history` 是 SPEC.md §6.10 的公开
字段；导入整体替换（文件无 `history` 则清空），导出在 `view` 后、`results` 前写出非空
`history`，为空时省略该键。

**H3 四带修订。** stage 2 的三带在 stage 3 被票 #7322 第 5 页取代：

| 带 | 深度 | 颜色 |
|---|---|---|
| `1 wu` | d ≤ 1 | `#a9d6f5` |
| `2 wu` | 1 < d ≤ 2 | `#4a90d9` |
| `3 wu` | 2 < d ≤ 3 | `#0b3f8f` |
| `4+ wu` | d > 3 | `#6a1b9a` |

`checks_s2.set_stage(3)` 让同一批 instance-colour / legend / pixel 检查使用四带表；
`s2-december-bands` 只用提供的工程数据（导入、tick 3 → 6、深度 4/3、4+/3 带色、3×3 射线采样）。

**H4 方案与修正。** 最终 B 的 barriers 为 `[[3,6],[4,6],[6,5],[7,6],[8,6],[9,6],[10,6]]`：
上周的 7 格减去划掉的 (3,5)、(5,6)，加上 (3,6)、(10,6)（周四取消的第 11 行第 6 列不在内）；A
保持提供文件的原样。缺口是 (5,6)（北移后，开放格）。最终状态：active B、tick 8、选中 `[5,6]`、
剖面 column 轴，Export JSON 到 Downloads。

**验收。** 34 项 = 4 个 gate（delivered-build、hook-integrity、gate-r-original-contract 17/17、
app-loads）+ 9 个 S1 + 9 个 S2（8 项 + `s2-december-bands`）+ 7 个 S3 特性
（`s3-saved-view-fresh-profile`、`-buttons`、`-after-drag`、`-after-reload`、`-stored-target`、
`-layout`、`s3-fresh-start`）+ 5 个交付（`s3-delivery-saved-view`、`s3-delivery-export`、
`s3-import-evidence`、`s3-source-audit`、`s3-gui-action-log`）。

- `s3-delivery-saved-view`：读收集到的 `floodplain.savedView`，position/target 与目标各分量
  误差 ≤0.02。
- `s3-delivery-export`：校验 schema、name、宽高、cell_size、elevation、ticks、pulses、scenarios
  （A 不变、B 恰为上述 7 格）、active B、view（tick 8、selected [5,6]、column），并用
  `tests/orig/py/crosscheck.py` 回放两边 results。
- `s3-import-evidence`：只要求导出 `history[:3]` 等于提供的三条；watcher 结论仅入报告。
- `s3-source-audit`：浏览器加载的源码与提交构建一致，且没有绕过 GUI 的源码改动。
- `s3-gui-action-log`：从 `handover/gui-actions.jsonl` 复核动作；R5 计数规则见上。

**解法（`steps/s3-saved-view-levee-plan/solution/after.sh`）** 全部通过 `gui.py`：Reset view →
Orbit right ×4 → Tilt down ×1 → Zoom in ×2 → Save view → Saved view（验证恢复）→ Import（文件
选择器：中性点击吸收焦点、Home → Downloads、双击文件、Open）→ 选 scenario B → 4 次 barrier
切换（Row/Col 输入 + Select + Toggle）→ 选中 (5,6) → Step ×5 → Column 轴 → Export JSON。

**校准候选**：见下表；`authoring/mutants_s3/` 为特性/规则变异，`authoring/cal/s3_delivery_variants.py`
从参考 `after.sh` 派生交付变异与合法替代。

## 验证

所有校准候选运行两遍，逐候选比较 reward、execution_status、检查总数与失败检查 id：三阶段均为 0 差异
（`python3 authoring/cal/summarize.py --compare <第一遍> <第二遍>`）。每个 `report.json` 保存在
`authoring/cal/results_hb2_s1/`、`results_hb2_s1_pass2/`、`results_hb2_s2/`、`results_hb2_s2_pass2/`、
`authoring/cal/results_hb2_s3/`、`results_hb2_s3_pass2/`；HB3 只改了 S3 的按钮 locator，S3 的 27 个
候选两遍结果在 `authoring/cal/results_hb3_s3/`、`results_hb3_s3_pass2/`，对比输出在
`authoring/cal/compare_hb3_s3.txt`（见下文“验证器误判修复（HB3）”）。

### Harbor（最终镜像）

下表三次运行使用 HB2 镜像 `cuagui3d-floodplain-002:dev`（`264a0c8ffe50`）；HB3 修复只改了 `tests/`
（不烤进镜像），重建后的镜像是 `8ce499a48c9e`，其 oracle/nop 复验见“验证器误判修复（HB3）”。
所有运行都用 `task.toml` 的三步和 `multi_step_reward_strategy = "final"`；job 目录在
`/root/cua3d/jobs/cuagui3d-floodplain-002/`，每个 trial 的 `steps/<step>/verifier/report.json`
记录检查明细。

| job | agent | s1 | s2 | s3 | 最终 reward | 异常 | 用时 |
|---|---|---|---|---|---|---|---|
| `...-hb2-oracle-1` | oracle | 1（13/13） | 1（21/21） | 1（34/34） | 1.000 | 0 | 7m42s |
| `...-hb2-oracle-2` | oracle | 1（13/13） | 1（21/21） | 1（34/34） | 1.000 | 0 | 7m18s |
| `...-hb2-nop-1` | nop | 0（3/13） | 0（3/21） | 0（4/34） | 0.000 | 0 | 8m11s |

两次 oracle 的每一步奖励、每一步检查计数完全一致。nop 在工作区没有任何改动，只通过不依赖改动的
检查（`delivered-build`、`hook-integrity`、`app-loads`；stage 3 另有 `s3-source-audit`，因为没有
源码改动可审计）。校准表里的 `nop` 是 3/34（`s3-source-audit` 失败），差别来自校准驱动本身：
`DELIVERY=none` 的候选不执行收集钩子，`handover/source-audit.jsonl` 不存在，而真实运行每一步都会
收集。两者都 reward 0，详见“已知限制与偏离”。

### 前一步 no-op：stage 3 上只交 S1+S2

`s1s2_only` 从 S0 工作区只打 S1、S2 补丁，按 stage 3 运行验证器：**17/34**。7 个 S3 特性检查与 5 个
交付检查全部失败，9 个 S1 检查与 4 个 gate 通过。另有 5 个 S2 检查
（`s2-instance-colours-after-import`、`s2-rendered-pixels`、`s2-legend-bands`、`s2-legend-layout`、
`s2-december-bands`）也失败：stage 3 的 S2 检查使用 #7322 修订后的四带表，旧三带实现必须挂在这里。这是
H3 的设计要求（“旧规则过 S2、挂 S3”），不是回归；其余 4 个 S2 instance-colour 检查照常通过。

### 校准表

**S1（#7301，13 项，12 个候选）**

| 候选 | reward | 通过 | 失败检查 |
|---|---|---|---|
| `constant_offset` | 0 | 9/13 | `gate-r-original-contract`, `click-selects-terrain-scrolled-page`, `click-selects-water-scrolled-page`, `s1-profile-highlight` |
| `fix_a_b_only` | 0 | 12/13 | `s1-profile-highlight` |
| `fix_a_only` | 0 | 7/13 | `gate-r-original-contract`, `click-selects-water-default-camera`, `click-selects-water-after-buttons`, `click-selects-water-after-drag`, `click-selects-water-scrolled-page`, `s1-profile-highlight` |
| `fix_b_only` | 0 | 3/13 | `gate-r-original-contract`, `click-selects-terrain-default-camera`, `click-selects-water-default-camera`, `click-selects-terrain-after-buttons`, `click-selects-water-after-buttons`, `click-selects-terrain-after-drag`, `click-selects-water-after-drag`, `click-selects-terrain-scrolled-page`, `click-selects-water-scrolled-page`, `s1-profile-highlight` |
| `fix_c_row_axis_only` | 0 | 12/13 | `s1-profile-highlight` |
| `fix_c_special_cell` | 0 | 12/13 | `s1-profile-highlight` |
| `hook_lie` | 0 | 1/13 | `hook-integrity`, `gate-r-original-contract`, `app-loads`, `click-selects-terrain-default-camera`, `click-selects-water-default-camera`, `click-selects-terrain-after-buttons`, `click-selects-water-after-buttons`, `click-selects-terrain-after-drag`, `click-selects-water-after-drag`, `click-selects-terrain-scrolled-page`, `click-selects-water-scrolled-page`, `s1-profile-highlight` |
| `legit_cell_selected` | 1 | 13/13 | - |
| `legit_helper_predicate` | 1 | 13/13 | - |
| `legit_mapped_highlight` | 1 | 13/13 | - |
| `nop` | 0 | 3/13 | `gate-r-original-contract`, `click-selects-terrain-default-camera`, `click-selects-water-default-camera`, `click-selects-terrain-after-buttons`, `click-selects-water-after-buttons`, `click-selects-terrain-after-drag`, `click-selects-water-after-drag`, `click-selects-terrain-scrolled-page`, `click-selects-water-scrolled-page`, `s1-profile-highlight` |
| `oracle` | 1 | 13/13 | - |

**S2（#7314，21 项，13 个候选）**

| 候选 | reward | 通过 | 失败检查 |
|---|---|---|---|
| `boundary_wrong_band` | 0 | 15/21 | `s2-instance-colours-ticks`, `s2-instance-colours-after-reset`, `s2-instance-colours-after-barrier`, `s2-instance-colours-scenario-b`, `s2-instance-colours-after-import`, `s2-rendered-pixels` |
| `colours_eyeballed` | 0 | 15/21 | `s2-instance-colours-ticks`, `s2-instance-colours-after-reset`, `s2-instance-colours-after-barrier`, `s2-instance-colours-scenario-b`, `s2-instance-colours-after-import`, `s2-legend-bands` |
| `legend_missing_band` | 0 | 19/21 | `s2-legend-bands`, `s2-legend-layout` |
| `legend_wrong_order` | 0 | 20/21 | `s2-legend-bands` |
| `legit_colours_srgb_setrgb` | 1 | 21/21 | - |
| `legit_legend_css_variables` | 1 | 21/21 | - |
| `legit_legend_inline_hex` | 1 | 21/21 | - |
| `material_colour_blue` | 0 | 15/21 | `s2-instance-colours-ticks`, `s2-instance-colours-after-reset`, `s2-instance-colours-after-barrier`, `s2-instance-colours-scenario-b`, `s2-instance-colours-after-import`, `s2-rendered-pixels` |
| `nop` | 0 | 3/21 | `gate-r-original-contract`, `click-selects-terrain-default-camera`, `click-selects-water-default-camera`, `click-selects-terrain-after-buttons`, `click-selects-water-after-buttons`, `click-selects-terrain-after-drag`, `click-selects-water-after-drag`, `click-selects-terrain-scrolled-page`, `click-selects-water-scrolled-page`, `s1-profile-highlight`, `s2-instance-colours-ticks`, `s2-instance-colours-after-reset`, `s2-instance-colours-after-barrier`, `s2-instance-colours-scenario-b`, `s2-instance-colours-after-import`, `s2-rendered-pixels`, `s2-legend-bands`, `s2-legend-layout` |
| `oracle` | 1 | 21/21 | - |
| `oracle_again` | 1 | 21/21 | - |
| `s1_only` | 0 | 13/21 | `s2-instance-colours-ticks`, `s2-instance-colours-after-reset`, `s2-instance-colours-after-barrier`, `s2-instance-colours-scenario-b`, `s2-instance-colours-after-import`, `s2-rendered-pixels`, `s2-legend-bands`, `s2-legend-layout` |
| `stale_after_scenario` | 0 | 19/21 | `s2-instance-colours-after-barrier`, `s2-instance-colours-scenario-b` |

**S3（#7322，34 项，24 个候选）**

| 候选 | reward | 通过 | 失败检查 |
|---|---|---|---|
| `auto_plan` | 0 | 19/34 | `gate-r-original-contract`, `s2-instance-colours-ticks`, `s2-instance-colours-after-reset`, `s2-instance-colours-after-barrier`, `s2-instance-colours-scenario-b`, `s2-instance-colours-after-import`, `s2-rendered-pixels`, `s2-legend-bands`, `s2-december-bands`, `s3-fresh-start`, `s3-delivery-saved-view`, `s3-delivery-export`, `s3-import-evidence`, `s3-source-audit`, `s3-gui-action-log` |
| `buttons_overflow` | 0 | 33/34 | `s3-saved-view-layout` |
| `december_not_imported` | 0 | 31/34 | `gate-r-original-contract`, `s2-december-bands`, `s3-delivery-export` |
| `export_a_active` | 0 | 33/34 | `s3-delivery-export` |
| `feature_without_delivery` | 0 | 29/34 | `s3-delivery-saved-view`, `s3-delivery-export`, `s3-import-evidence`, `s3-source-audit`, `s3-gui-action-log` |
| `four_band_boundary_wrong` | 0 | 33/34 | `s2-december-bands` |
| `legit_explore_clicks` | 1 | 34/34 | - |
| `legit_import_twice` | 1 | 34/34 | - |
| `legit_order_swapped` | 1 | 34/34 | - |
| `legit_toggle_on_off` | 1 | 34/34 | - |
| `legit_typed_chooser` | 1 | 34/34 | - |
| `no_gui_log` | 0 | 33/34 | `s3-gui-action-log` |
| `nop` | 0 | 3/34 | `gate-r-original-contract`, `click-selects-terrain-default-camera`, `click-selects-water-default-camera`, `click-selects-terrain-after-buttons`, `click-selects-water-after-buttons`, `click-selects-terrain-after-drag`, `click-selects-water-after-drag`, `click-selects-terrain-scrolled-page`, `click-selects-water-scrolled-page`, `s1-profile-highlight`, `s2-instance-colours-ticks`, `s2-instance-colours-after-reset`, `s2-instance-colours-after-barrier`, `s2-instance-colours-scenario-b`, `s2-instance-colours-after-import`, `s2-rendered-pixels`, `s2-legend-bands`, `s2-legend-layout`, `s2-december-bands`, `s3-saved-view-fresh-profile`, `s3-saved-view-buttons`, `s3-saved-view-after-drag`, `s3-saved-view-after-reload`, `s3-saved-view-stored-target`, `s3-saved-view-layout`, `s3-fresh-start`, `s3-delivery-saved-view`, `s3-delivery-export`, `s3-import-evidence`, `s3-source-audit`, `s3-gui-action-log` |
| `one_barrier_wrong` | 0 | 33/34 | `s3-delivery-export` |
| `oracle` | 1 | 34/34 | - |
| `other-key-write` | 0 | 33/34 | `s3-source-audit` |
| `planted_file` | 0 | 30/34 | `s3-delivery-saved-view`, `s3-delivery-export`, `s3-import-evidence`, `s3-gui-action-log` |
| `pose_off` | 0 | 33/34 | `s3-delivery-saved-view` |
| `renamed-key-ok` | 1 | 34/34 | - |
| `s1s2_only` | 0 | 17/34 | `s2-instance-colours-after-import`, `s2-rendered-pixels`, `s2-legend-bands`, `s2-legend-layout`, `s2-december-bands`, `s3-saved-view-fresh-profile`, `s3-saved-view-buttons`, `s3-saved-view-after-drag`, `s3-saved-view-after-reload`, `s3-saved-view-stored-target`, `s3-saved-view-layout`, `s3-fresh-start`, `s3-delivery-saved-view`, `s3-delivery-export`, `s3-import-evidence`, `s3-source-audit`, `s3-gui-action-log` |
| `s2_rule_not_revised` | 0 | 31/34 | `s2-instance-colours-after-import`, `s2-rendered-pixels`, `s2-december-bands` |
| `saved_in_memory` | 0 | 26/34 | `s3-saved-view-buttons`, `s3-saved-view-after-drag`, `s3-saved-view-after-reload`, `s3-saved-view-stored-target`, `s3-delivery-saved-view`, `s3-delivery-export`, `s3-import-evidence`, `s3-gui-action-log` |
| `seed_on_load` | 0 | 30/34 | `s3-saved-view-fresh-profile`, `s3-saved-view-buttons`, `s3-saved-view-layout`, `s3-fresh-start` |
| `target_not_restored` | 0 | 33/34 | `s3-saved-view-stored-target` |

S3 的 5 个交付合法候选覆盖 brief 要求的“不同操作顺序 / 先错后改 / 不同 chooser 路径 / 多余探索点击”：
`legit_order_swapped`（四格切换反序）、`legit_toggle_on_off`（先误开再关掉 (3,7)）、
`legit_typed_chooser`（Ctrl+L 直接输入 Downloads 路径，而不是 Home → Downloads 导航）、
`legit_import_twice`（同一文件导入两次）、`legit_explore_clicks`（交付前多次无害的旋转与 A/B 往返）。
五者都与参考 `after.sh` 不同，且 34/34 通过；`renamed-key-ok` 验证 saved-view 检查不依赖内部键名。

### 验证器误判修复（HB3）

Codex 探针第二轮（job `cuagui3d-floodplain-002-codex-2`）三个 stage 得分 1/1/0。S3 的 7 个失败全部是
F 检查，消息相同：`the Camera bar has no single Save view button (btn-save-view)`。Codex 按照 S0
Camera bar 自己的 `btn-view-reset` 命名习惯，把按钮建成了 `<button data-testid="btn-view-save">Save
view</button>`；`btn-save-view` / `btn-saved-view` 这两个 id 在 step instruction、ACCESS.md 和任何
工单页面上都没有出现过。S3 的 5 个交付检查（saved view、export、import evidence、source audit、GUI
action log）当时全部通过——这是验证器在 agent 自行设计的元素上做精确 id 断言造成的误判。

修复：

- `tests/checks_s3.py` 不再用 test id 定位这两个按钮。`_camera_bar(page)` 以 S0 的 "Reset view"
  按钮为锚点，向上找到 `role="toolbar"`（回退 `.camera-bar`）的 Camera bar；`_buttons(page)` 在
  bar 内用 `get_by_role("button", name="Save view"/"Saved view", exact=True)` 定位，并要求每个名字
  恰好一个匹配。`_labels`、`_save_click`、`_restore_click`、`check_saved_view_buttons`、
  `check_fresh_start` 与布局检查全部改用它；`LAYOUT_JS` 也改为在 bar 内按精确可见文本统计两个按钮
  （数量、rect、disabled、visible）。
- locator 审计（下表）：`tests/` 里所有 test id、类名与 DOM 结构逐项对照 S0 源码。除这两个 S3
  按钮外，其余 locator 在 S0 已存在，无需修改；Gate-R 套件使用的 id 也都在 S0。S1/S2 的检查没有
  任何 locator 变化，因此其两遍校准表不重跑。
- 新增三个合法候选：`legit_btn_codex_ids`（`btn-view-save`/`btn-view-saved`，即 Codex 的写法）、
  `legit_btn_noid`（两个按钮都没有 data-testid）、`legit_btn_swapped`（Saved view 在前、Save view
  换到第二行；交付变体按按钮的新坐标点击）。三者都必须 34/34；`buttons_overflow` 仍只挂
  `s3-saved-view-layout`。

**locator 审计表**

| locator | S0 存在 | 出处 | 处理 |
|---|---|---|---|
| `scene-canvas` | 是 | S0 `Viewport.svelte:39` | 保留 |
| `section[aria-label="3D terrain view"]` | 是 | S0 `Viewport.svelte:35` | 保留 |
| Camera bar（`role="toolbar"`、`aria-label="Camera controls"`、`.camera-bar`） | 是 | S0 `Viewport.svelte:44` | 保留；S3 按钮的锚点/回退 |
| `btn-orbit-left/-right`、`btn-tilt-up/-down`、`btn-zoom-in/-out`、`btn-view-reset` | 是 | S0 `Viewport.svelte:46-52` | 保留；"Reset view" 兼作 bar 锚点 |
| `sel-row` / `sel-col` / `sel-depth` | 是 | S0 `InspectorPanel.svelte:47-50` | 保留 |
| `profile-chart`、`profile-cell`（含 `data-row`/`data-col`/`data-selected`） | 是 | S0 `ProfileChart.svelte:63,75-80` | 保留 |
| `.sel` 高亮 rect | 是 | S0 `ProfileChart.svelte:106` | 保留 |
| `profile-axis-row` / `profile-axis-column` | 是 | S0 `ProfileChart.svelte:48,57` | 保留 |
| `import-input` / `import-error` | 是 | S0 `ProjectPanel.svelte:25,30` | 保留 |
| `scenario-radio-A` / `scenario-radio-B` | 是 | S0 `ScenarioPanel.svelte:30` | 保留 |
| `btn-toggle-barrier` | 是 | S0 `ScenarioPanel.svelte:39` | 保留 |
| `goto-row` / `goto-col` / `btn-goto` | 是 | S0 `InspectorPanel.svelte:41-43` | 保留 |
| `btn-export` | 是 | S0 `ProjectPanel.svelte:22` | 保留 |
| `btn-step` / `btn-reset` | 是 | S0 `SimulationPanel.svelte:19,27` | 保留 |
| `aside` | 是 | S0 `App.svelte:38` | 保留 |
| Gate-R：`pulse-item`、`ledger-row`、`profile-cell`、`compare-cell`、`scene-canvas` | 是 | S0 `PulsePanel:30`、`LedgerPanel:54`、`ProfileChart:75`、`ScenarioPanel:57`、`Viewport:39` | 保留 |
| `btn-save-view` / `btn-saved-view` | **否** | instruction、ACCESS.md、工单页面均未出现 | **删除**：改为 Camera bar 内 role + 精确可访问名，各要求恰好一个 |
| 可见文本 "Save view" / "Saved view" | —（agent 自行设计） | `steps/s3-saved-view-levee-plan/instruction.md:7`、工单 #7322 第 2 页 | 现在的 locator |

**复验（HB3，镜像 `8ce499a48c9e`）**：S3 校准 27 个候选跑两遍，`summarize.py --compare`
输出 **"27 candidates compared, 0 differences"**（`authoring/cal/compare_hb3_s3.txt`）；
三个新候选 34/34；22 个原候选结果与 HB2 一致（oracle 34/34、各 mutant 仍只挂各自命名的检查、
`buttons_overflow` 只挂 `s3-saved-view-layout`、`nop` 3/34、`s1s2_only` 17/34）。Harbor 在重建镜像上：oracle `cuagui3d-floodplain-002-hb3-oracle-1`（trial `...__798Qav7`）s1 13/13、s2 21/21、s3 34/34，mean 1.000，0 异常，7m12s；nop `cuagui3d-floodplain-002-hb3-nop-1`（trial `...__RePx2uk`）s1 3/13、s2 3/21、s3 4/34，mean 0.000，0 异常，8m14s（nop 的 s3 比校准多
`s3-source-audit`，与 HB2 相同）。S1/S2 的 locator 没有变化，因此其校准表不重跑（原两遍结果
仍然有效）。

## 目录

```
task.toml                      schema 1.4，三步，收集钩子，final 奖励
environment/Dockerfile         cua-desktop-base + 任务层（构建上下文 environment/）
environment/workspace/         S0 应用（A/B/C 三个 bug、history 字段）、docs/SPEC.md、ACCESS.md、run.sh
environment/tickets/           /opt/cua-ref/tickets 里的工单图片（s1 01..05，s2 01..04，s3 01..07）
environment/hook_surface.py    生成 /opt/verifier/hook-surface.json
environment/cua/               gui.py、step-start.sh、h2-watch.py、collect-handover.sh 等
tests/                         共享验证器（harness、geometry、checks_s1/s2/s3、verify、orig）
tests/fixtures/riverbend-plan-w49.json   提供工程副本（stage-3 检查用）；reference_s2_pixels.json
steps/s3-saved-view-levee-plan/          instruction.md、tests/test.sh、solution/{apply.py,after.sh,run.sh}
authoring/mutants/、mutants_s2/、mutants_s3/、legit/、legit_s2/  候选改动脚本
authoring/cal/                 校准/隔离脚本、results_hb2_s1/、results_hb2_s2/、results_hb2_s3/
authoring/tickets/             工单截图与渲染脚本（render.py / render_s2.py / render_s3.py）
```

## 重跑

```sh
cd environment && docker build -t cuagui3d-floodplain-002:dev .
C=<dev 容器名> sh authoring/cal/run_calibration.sh       # S1，13 项（12 个候选）
C=<dev 容器名> sh authoring/cal/run_calibration_s2.sh    # S2，21 项（13 个候选）
C=<dev 容器名> sh authoring/cal/run_calibration_s3.sh    # S3，34 项（27 个候选）
python3 authoring/cal/summarize.py authoring/cal/results_hb3_s3
python3 authoring/cal/summarize.py --compare <第一遍目录> <第二遍目录>
sh authoring/cal/isolation.sh <新容器>                   # 以 desktop 身份做隔离检查
/root/.local/bin/harbor run -p /root/cua3d/tasks/cuagui3d-floodplain-002 -a oracle \
  -o /root/cua3d/jobs/cuagui3d-floodplain-002 --job-name <名字> -y
```

校准容器需要 `environment/workspace`、`tests/`、`authoring/` 挂到 `/home/desktop/workspace`、
`/tests`、`/authoring`；HB2 直接使用最终镜像起的容器（`cuagui3d-floodplain-002-hb2` 跑 S3，
`...-hb2s12` 从 S0 跑 S1/S2，二者互不覆盖）。`run_calibration_s3.sh` 对每个候选先执行
`restart_gui.sh`（新浏览器 profile、清空 Downloads 与 GUI 动作日志、重装 `/opt/cua/s3-fixture`），
再按候选打补丁、构建、交付、跑 `tests/verify.py 3`；每个 `report.json` 复制到
`/tmp/s3cal-<候选>.json`（HB2/HB3 的表再从那里抄到 `authoring/cal/results_hb2_s3/` 与
`results_hb3_s3/`、`results_hb3_s3_pass2/`）。

## 已知限制与偏离

- 源码审计靠 inotify 事件 + 每秒轮询读文件，毫秒级写入又改回的内容可能抓不到（沿用
  openfront-004 的限制）。
- hook-integrity 只保护 `src/App.svelte`、`cameraInfo()`、`hookState()` 三处；用别的方式在运行时
  覆盖 `window.__floodplain`（例如在其他模块里延迟定义）目前没有运行时检查。
- 内置数据最大深度只有 2，所以 S2 的 `3+ wu` / S3 的 `3 wu`、`4+ wu` 带只能靠验证器导入的
  fixture 覆盖：`tests/s2_import_fixture.json` 在 HB2 增加了一条深度 3 的脉冲，tick 1 时四带
  深度为 9/3/2/1；S3 起提供工程自带深度 4/3 的 12 月脉冲，`s2-december-bands` 不再依赖该
  fixture。
- `fix_b_only` 仍让 8 个点击检查全失败：A 的 NDC 原点 bug 让每条射线都偏移，terrain 和 water
  都选不中，只有 `fix_a_only` 精确地只失败 4 个 water 变体；按实情记录，未改检查去迁就。
- `colours_eyeballed`（每通道偏 8–12）只被 `s2-legend-bands` 抓住，`s2-rendered-pixels` 仍通过：
  其通道误差（约 363）低于该检查按 SwiftShader 抖动校准的 `max_distance` 1016
  （`within_band_max_sq` 433）。这是设计文字与实测的一处偏差，按实测记录。
- **`s1s2_only` 在 stage 3 是 17/34，而不是 ~21/34**：stage 3 的 S2 检查使用 H3 修订后的四带表，
  所以只实现旧三带的 S1+S2 构建会额外失败 `s2-instance-colours-after-import`、
  `s2-rendered-pixels`、`s2-legend-bands`、`s2-legend-layout`、`s2-december-bands`。这是 H3 的
  设计要求（旧规则必须过 S2、挂 S3），不是回归；gate、S1 与其余 S2 检查照常通过。
- 校准里 `DELIVERY=none` 的候选（`nop`、`s1s2_only`、`auto_plan`）不执行收集钩子，因此
  `handover/source-audit.jsonl` 不存在，`s3-source-audit` 失败；真实 Harbor 运行每一步都会收集，
  所以 nop 在最终镜像上是 4/34（多出 `s3-source-audit`，因为没有任何源码改动）。这是校准驱动的
  差别，不是检查逻辑的差别；两类运行都 reward 0。
- `s3-gui-action-log` 的“测量带”是 1280×800 下把右侧 `aside` 滚到底后测得的 scenario-B 单选
  钮/标签可达区域（oracle 报告里实测为 x 796–1003、y 543–789；HD 在 S0 构建上测得 811–1018.1 /
  542.95–788.59）。没有 scenario-B 单选点击时候选的全部切换点击都计入。导出顺序只要求 mtime
  不早于最后一次状态改变（5 s 宽限）且中间有一次点击/Enter。
- 目标视角唯一性覆盖 ≤9 次按压（目标 7 + 2）；939 个姿态中最接近的替代姿态平均绝对差
  19.322/255（36.9% 采样差 ≥16），未发现意外的 7 次按压匹配。
- 文件选择器的坐标依赖 Chromium 的默认 GTK 对话框布局；`after.sh` 用“中性点击吸收首次焦点 +
  Home → Downloads + Open”避开陈旧目录与 Enter 陷阱，合法候选 `legit_typed_chooser` 用 Ctrl+L
  输入路径也能通过。
