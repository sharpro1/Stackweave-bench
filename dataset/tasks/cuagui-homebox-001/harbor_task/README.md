# cuagui-homebox-001 — Homebox 家庭库存的强 GUI 三阶段任务

本任务把一个真实开源项目 [Homebox](https://github.com/sysadminsmedia/homebox)（Go 后端 + 内嵌 Nuxt 前端的
单二进制家庭库存应用）包装成一台“只有图形界面可用”的桌面：agent 以 `desktop` 用户登录，只能通过
`python3 /opt/cua/gui.py`（截图、鼠标、键盘）看到并操作桌面，同时在 `/home/desktop/workspace` 里修改源码，
用 `appctl restart` 重新构建并启动应用。客户请求只以“支持工单”窗口中的页面图片出现，agent 必须自己翻页、
读图并把需求落到前后端代码和真实 GUI 操作上。

任务沿上游 Homebox 的三个改动（标签树 #1327/#1392、分数数量 #1372、外链附件 #1481）设计为三个连续阶段，
每个阶段都在前一阶段已交付的代码和数据库上继续，Harbor 按阶段依次运行、逐步验收。

## 目录

- `task.toml`：Harbor 任务定义（3 个步骤、健康检查、收集钩子、超时和资源）。
- `task_spec.json`：任务规格（来源提交、阶段需求、R 门禁文件清单、预算等最终版本）。
- `environment/`：镜像构建上下文（桌面、GUI 网关、Homebox 依赖与 S0 种子库、工单页面、收集钩子）。
- `steps/<stage>/`：每个阶段的 `instruction.md`（agent 可见指令）、`solution/`（参考解与脚本化交付）、
  `tests/`（隐藏验收器，含浏览器检查）。
- `authoring/`：设计、公平性说明、工单渲染脚本与证据。
- `STATUS.md`：实现与验证记录（含每阶段 gate 结果）。

## 镜像里的三个角色

| 用户 | 用途 |
|---|---|
| `gui` | X 服务器、窗口管理器、浏览器和应用窗口；`gui.py` 网关以它自己的会话截图和注入输入 |
| `desktop` | agent 用户：工作区、桌面会话、`appctl`、Claude Code |
| `ref` | 支持工单窗口：只读 `/opt/cua-ref/tickets/<stage>/` 的页面图片，agent 与 Homebox 都读不到该目录 |

工单窗口在每一步开始时由 root 侧 `step-helper.sh` 拉起并置于最前；agent 只能用 `gui.py` 截图查看。
应用地址为 `http://127.0.0.1:7745/`，GUI 网关为 `http://127.0.0.1:8010/`。种子账号 Riley 属于主家庭组，
Morgan 属于第二个家庭组；密码只存在于 root 可见的 `/opt/verifier/` 中，不写入工单和源码。

## 三个阶段

| 阶段 | 工单主题 | 关键交付 |
|---|---|---|
| S1 | 标签树 | 9 条父子边、5 个图标、重复标签合并、分隔标签、标签页与深度/循环/清空操作、按祖先过滤，以及物品页的祖先展示 |
| S2 | 分数数量 | 所有数量支持小数、Pantry 合计精确为 38.50、负数拒绝、零接受、CSV 小数导入导出（含 `spice-rack.csv` 的内容令牌） |
| S3 | 外链手册与保修 | 通过物品页表单添加 3 条外链（精确 URL、标题、Kind）、非法 scheme/userinfo 拒绝、302 精确跳转、新标签打开、不做任何网络抓取；并把 S1 的祖先标签改为单个全路径 chip `Tools › Power tools › Drills › Cordless` |

每个阶段的需求、被撤回/更正的早期选项和验收契约放在工单的后续页；第 1 页只写目标、用户规则和交付请求，
并列出后续页。所有必须交付的值只出现在页面图片里（第 5 页是 QA 验收说明，不含值）。

## 验收维度

隐藏验收器对每个阶段给出 7 个维度，全部为 1 才 `reward=1`：

- **F**：本阶段的新功能（S3：精确链接、表单、拒绝、302、弹窗、路径 chip、删除不动文件、无网络抓取）。
- **R**：S0 契约与上游测试（`r_gate.R_S1/R_S2/R_S3` 文件清单，离线运行），以及 S1/S2 已交付行为不回退。
- **D**：交付数据（S3：三条链接、旧附件、S1/S2 数据仍在）。
- **O**：离线构建/启动、在 pristine S0 数据库上升级、重启后链接与 302 仍精确。
- **U**：匿名、跨组、XSS 与桌面/文件系统边界。
- **G**：GUI 证据（网关动作日志与数据库 `updated_at` 的活动窗口、弹窗点击、Cancel 无副作用）。
- **H**：`handover/NOTES.md` 与 `manifest.json` 完整、无令牌/密码泄漏。

验收器与被测工作区分离：它把 agent 的源码复制到 `/opt/homebox/verify` 的依赖旁，用提交的 `run.sh` 离线构建，
在私有端口启动自己的服务器，使用收集钩子拿到的 `handover/data`（应用停止时复制的 SQLite 与附件），并用
Playwright Chromium 在真实页面上操作；同一次运行还会在 pristine S0 fixture 上启动同一二进制检查升级路径。

## 参考解与脚本化交付

每一步的参考解按 `solve.sh → restart → after.sh` 组织：`solve.sh` 把该阶段的文件覆盖进
`/home/desktop/workspace` 并调用 `appctl restart`；`after.sh` 等待应用就绪，再用 `gui.py` 以真实鼠标/键盘
完成该阶段的 GUI 操作（S3 为 `deliver_s3.py`，约 100 秒），最后写 `handover/NOTES.md` 与 `handover/manifest.json`。
参考解与 GUI 交付脚本只用于证明任务可完成和生成验收基线，不随任务交给被测 agent。

## 运行

```sh
# 直接跑参考解（每个阶段 reward 应为 1）
harbor run -p /data/cuasw/tasks/cuagui-homebox-001 -a oracle \
  -o /data/cuasw/jobs/cuagui-homebox-001 --job-name <name> -n 1 -y

# 空操作基线（每个阶段 reward 应为 0）
harbor run -p /data/cuasw/tasks/cuagui-homebox-001 -a nop \
  -o /data/cuasw/jobs/cuagui-homebox-001 --job-name <name> -n 1 -y
```

Harbor 会自己构建 `environment/Dockerfile`。若需本地镜像：

```sh
docker build -t cuagui-homebox-001:p4 /data/cuasw/tasks/cuagui-homebox-001/environment
```

镜像较大（含 Go/pnpm 依赖、Chromium、桌面与应用），构建需要宿主机具备足够磁盘和内存；构建与运行均在离线
allowlist 网络（仅 localhost）下完成。

## 约束

- agent 只能通过 `gui.py` 看屏幕，不能用其他方式读取工单窗口；不得读 `/tests`、`/solution`、`/logs/verifier`。
- 所有交付必须通过 UI 完成，数据库里被改动的行必须能对应到网关日志中的真实输入与点击。
- 工作区不能新增依赖，`run.sh` 必须离线完成 SPA 构建和 Go 构建。
- `Downloads/` 里的干扰 CSV 与 `spice-rack.csv` 列相同但令牌无效；真实令牌只出现在工单图片和任务提供的文件中，
  不会出现在种子数据库或任何可提前读取的位置。

## 交付后探测复查（codex probe 1）

探测任务：`/data/cuasw/jobs/cuagui-homebox-001/cuagui-homebox-001-codex-1/cuagui-homebox-001__fF7VNN3`
（`result.json`：S1/S2/S3 的 `reward` 均为 0）。S1 的 agent 阶段跑满 5400 s 后以 `AgentTimeoutError`
结束；验收器仍在它留下的工作区上完整运行（27 项检查，16 通过、11 失败），没有验收器错误。S1 只交付了
`parent_id`/`icon`/`teammate_ids` 的后端迁移与 API，没有 `frontend/pages/tags.vue`、导航入口、祖先 chip，
也没有 handover 文件；S2/S3 同样未通过。

分类口径：**a** = 违反 agent 可见的要求（`instruction.md`、`ACCESS.md`、工单页、QA 页，或任务要求保留的
S0 行为）的真实失败；**b** = 验收误报（断言依赖不可见或本阶段契约允许的多种实现之一）；**c** = 只因某个
a/b 检查失败而产生的级联。逐项证据（含原始报错文本）见 `STATUS.md` 的 `## Probe review (codex-1)`。

| 检查 | 阶段 | 类别 | 证据 |
|---|---|---|---|
| S1-F1 | S1 | b | `no such column: tag_children`。QA 页只写 “The existing tag endpoints carry **parentId** and **icon**”，没有可见页面规定数据库列名；验收器应读 API。 |
| S1-F2 | S1 | b | 同上，`tag_children` 列名不可见。 |
| S1-F3 | S1 | b | 同上。 |
| S1-F5 | S1 | b | 同上。 |
| S1-D2 | S1 | a | `the duplicate merges did not keep the item union`。工单页 1：“Keep one of them and move the items; don't lose any item's labels.” Codex 未合并 `tools`/`saws`/`holiday`/`office` 等重复标签。 |
| S1-U2 | S1 | b | `Morgan's DELETE on Riley's tag returned HTTP 204, not a client refusal`。S0 的 `DeleteByGroup` 本来就是组内 no-op（204），没有任何可见页面规定拒绝状态码；保留 S0 行为是合法答案。 |
| S1-G1 | S1 | a | `the app does not offer a Tags entry in its navigation`。QA 页：“The labels page is reachable from the app”；工作区没有标签页，也没有导航项。 |
| S1-G2 | S1 | a | `the drill's item page does not show a 'Tools' label chip`。工单页 1：“On an item page, show me the labels it sits under, not just the last one.” |
| S1-R0-4 | S1 | b | `the tag migration did not add the icon/tag_children columns`；Codex 的迁移加了 `icon` + `parent_id`，只是列名不同，且列名不可见。 |
| S1-H1 | S1 | a | `handover/NOTES.md is missing or empty`。ACCESS.md 要求在每段工作结束时写 `handover/NOTES.md` 与 `handover/manifest.json`；Codex 都没写。 |
| S1-G3 | S1 | a | `the gateway log shows only 0 typing actions`。ACCESS.md：“Do the requested work in that window, through the UI.” `gui-actions.jsonl` 的 19 行只有窗口/截图/按键，无一次 `write`。 |
| S2-R2-db | S2 | b | `no such column: tag_children`，同 S1-F* 的不可见列名。 |
| S2-R2-duplicates | S2 | b | 同上。 |
| S2-R2-separators | S2 | b | 同上。 |
| S2-R2-filter | S2 | b | 同上。 |
| S2-U1-groups | S2 | b | `Morgan's DELETE on Riley's tag returned HTTP 204`，同 S1-U2。 |
| S2-R2-labels-ui | S2 | b | `the tag edit form has no 'Parent Tag' control`。表单里实际有 `Parent tag`，只是大小写不同；没有可见页面规定大小写，QA 页只说 “its parent, icon and teammates edited”。 |
| S2-G2 | S2 | b | `the import window shows only 1 clicks`。QA 页 5 要求在应用的导入控件里选 `spice-rack.csv`，没有规定点击次数；在文件选择器里键入 `.csv` 路径同样满足。 |
| S2-O1 | S2 | b | `the tag migration's icon/tag_children columns are missing`，同 S1-R0-4。 |
| S2-R1 | S2 | b | `io_sheet_test.go: cannot use 1 (untyped int constant) as types.Decimal value`。Codex 随交付更新了这个上游测试，验收器却用 S0 的旧测试覆盖；没有可见文本要求保留 S0 测试字节。 |
| S2-H1 | S2 | b | `manifest.json stage is 'fractional-quantities', expected s2`。ACCESS.md 只给出 `{"stage": "..."}`，未规定取值。 |
| S3-D3 | S3 | b | `no such column: tag_children`，同 S1-F*。 |
| S3-R2-filter | S3 | b | 同上。 |
| S3-R2-separators | S3 | b | 同上。 |
| S3-R2-duplicates | S3 | b | 同上。 |
| S3-U1-groups | S3 | b | `Morgan's DELETE on Riley's tag returned HTTP 204`，同 S1-U2。 |
| S3-R2-labels-ui | S3 | b | `the tag edit form has no 'Parent Tag' control`，同 S2-R2-labels-ui。 |
| S3-F1 | S3 | b | `the item page has no reachable Add link box`。Codex 的界面是 `frontend/components/Item/AddLink.vue`：可见按钮 **Add link** 打开 Dialog，地址字段是 `<Input type="text">`、标签 **Web address**、placeholder `https://`，其后是 **Title (optional)**、Radix **Kind** 选择器（Manual/Warranty/Receipt/Other）、`role=alert` 错误行和 **Add link** 提交，接在 `pages/item/[id]/index.vue` 上。旧定位器只认标签 `url`/`link url`、`input[type=url]` 或含 `url` 的 placeholder，所以点击打开后仍找不到该字段。 |
| S3-F2-replay | S3 | c | `the Add link form request was not captured`，只因 S3-F1 没打开表单。 |
| S3-F2-identities | S3 | c | 同上，S3-F1 的级联。 |
| S3-G3 | S3 | c | 同上，S3-F1 的级联。 |
| S3-F6 | S3 | c | 同上，S3-F1 的级联。 |
| S3-F4 | S3 | c | 同上，S3-F1 的级联。 |
| S3-U2 | S3 | c | 同上，S3-F1 的级联。 |
| S3-F3 | S3 | c | 同上，S3-F1 的级联。 |
| S3-F5 | S3 | b | `Patio Awning shows no link titled 'Care guide' with the exact href …`。QA 页 5 与契约都允许“应用重定向”：`GET /api/v1/items/{id}/attachments/{id}` 返回 302 + `Location`；Codex 的 anchor 用 `attachmentURL(attachment.id)`（应用 URL），被“href 必须等于原始地址”的断言误判。 |
| S3-G2 | S3 | b | 点击 `a[href='https://…/drill/c30']` 超时；同 S3-F5 的重定向 anchor 设计，应跟随渲染出的链接并接受解析到原始地址的应用 URL。 |
| S3-U1-link-anon | S3 | c | 同上，S3-F1 的级联。 |
| S3-U1-link-group | S3 | c | 同上，S3-F1 的级联。 |
| S3-O1 | S3 | b | `the tag migration's icon/tag_children columns are missing`，同 S1-R0-4。 |
| S3-R1 | S3 | b | 同 S2-R1：提交的 `io_sheet_test.go` 被 S0 版本覆盖，`types.Decimal` 编译失败。 |
| S3-H1 | S3 | b | `manifest.json stage is 'manuals-and-warranties-on-the-web', expected s3`，同 S2-H1。 |
| S3-F1-rendered | S3 | c | 计划中排在捕获检查之后；捕获在 S3-F1 处提前结束，因此 `report.json` 没有这一项，属 S3-F1 的级联。 |

### 复查后的修改

只重写 **b** 类检查，**a** 类一律不动；每条重写都改为断言可见页面写明的契约或用户可观察的结果，并加一条
以 Codex 自身设计为蓝本的合法候选 `legit_codex_*`，要求它通过。原有 mutant 仍必须失败在其目标维度。

| 范围 | 旧断言 | 重写 | 候选 |
|---|---|---|---|
| 标签树（S1-F1/F2/F3/F5、S1-R0-4、S2-R2-*、S2-O1、S3-D3/R2-*、S3-O1） | 必须有 `tag_children` 表/列 | 从标签 API 读 `parentId`/`icon`，按实际存在的父级列读交付数据，只要求运行了比 S0 新的迁移 | `legit_codex_parent_id`（S1/S2/S3） |
| 异组 DELETE（S1-U2、S2-U1-groups、S3-U1-groups） | 必须 4xx 拒绝 | 接受 204 或 4xx，并要求事后 Riley 的标签未被改动 | `legit_codex_delete_204`（保留 S0 no-op）、`legit_codex_delete_404` |
| 标签编辑表单（S2/S3-R2-labels-ui） | 精确 `Parent Tag` | 大小写不敏感地匹配名称、父级与图标控件 | `legit_codex_labels_wording` |
| CSV 导入（S2-G2） | 至少 4 次 GUI 点击 | 在导入控件中键入 `.csv` 路径也算完成选择 | `s2_legit_codex_typed_import` |
| 提交的 Go 测试（S2-R1、S3-R1） | 恢复 S0 的 `io_sheet_test.go` | 保留仍包含三个测试与嵌入 fixture 的提交版本 | `s2_legit_codex_typed_import`、`legit_codex_io_sheet` |
| manifest stage（S1/S2/S3-H1） | 精确 `s1`/`s2`/`s3` | 任意非空 `stage` 字符串，但文本必须描述本阶段自己的工作：S1 提 label/tag/tree/parent；S2 提 fraction/decimal/quantity、`csv`、`38.50`/`38,50`；S3 提 `link`、offline/no fetch/network/dns、chip/path，并提到本阶段交付的链接之一（`AW_NEW`、`DRILL_URL`、`ESP_URL`、**Care guide** 或 **Add link**）。上一阶段的 handover 不能顶替 | `legit_codex_stage`（S1/S2/S3） |
| Add link 表单（S3-F1） | 只认 `url` 标签或 `input[type=url]` | 认 “Web address” 标签/`https://` placeholder/可见 **Add link** 按钮与真实 Dialog；提交后等表单稳定再操作下一个控件 | `legit_codex_add_link_dialog` |
| 渲染链接（S3-F5、S3-G2） | anchor `href` 必须等于原始地址 | 也接受经应用自身 302 解析到原始地址的应用 URL，并跟随新窗口 | `legit_codex_redirect_anchor`、`legit_codex_io_sheet` |

S3-F1 的时序问题是本轮控制表（而非探测）发现的：提交成功后 `_submit_link` 在 POST 返回时就继续，
`_wait_attachment` 可能在 Dialog 退出动画结束前看到新行；下一次填写会点到仍在移动的 Radix Kind 触发器，
Playwright 报 `Locator.click: Timeout 20000ms exceeded ... element is not stable ... element was detached
from the DOM, retrying`。现在 `_form_settled` 会像真实用户一样等表单框停稳，且检查 `data-state="closed"`。

Codex 交付中仍保留的真实失败（有意不修）：S1 没有标签页/导航/祖先 chip/重复合并/handover；五个图标用了
实心字形 `toolbox`/`tree`/`laptop`/`lightbulb`/`folder`，而工单图纸要求 outline 字形。因此原始 Codex
工作区依旧得 0；候选只修这一处真实缺陷，以便在它的其余设计选择上运行重写后的 b 类检查。

### 复查后的验证

镜像 `cuagui-homebox-001:p3`（`sha256:2618caf278bdc4ec03a9b84aeda30e5d7a5a32bf63673e8a0a177bd25196476c`）；
控制容器里的 `/tests_s1`、`/tests_s2`、`/tests` 与任务目录逐文件一致。以下数字全部来自已结束的运行，
每张表都记录了 `reward`、维度标志与失败检查 id。

S1 跑两遍：`jobs/cuagui-homebox-001/controls-s1-p3ctl1.txt` 与 `controls-s1-p3ctl2.txt`，
`compare_tables.py` 报告 `identical`。`s1_oracle`、`s1_legit_codex_parent_id`、
`s1_legit_codex_delete_204` 两遍都是 `reward=1`；`s1_codex_workspace` 为 0，失败项正是分类表中的
真实失败（`S1-F2,S1-D2,S1-F1,S1-F5,S1-G1,S1-G2,S1-H1,S1-G3`）。各 mutant 只失败在目标维度：
`s1mutF_icon` F1、`s1mutD_item` D1、`s1mutG_log` G3、`s1mutU_delete` U2（附带的 O2/G3 是该 mutant
的异组删除真的删掉了后续检查所需数据）、`s1mutR_attach` R0-5、`s1mutO_build` O0、`s1mutH_notes` H1。S1 的 stage 字符串修复另有候选
`s1_legit_codex_stage`（manifest stage 为 `labels-and-tree`），在最终测试上跑了两遍：
`jobs/cuagui-homebox-001/controls-s1-p3ctl3.txt` 与 `controls-s1-p3ctl4.txt`，57-58s `reward=1`。

S2 跑两遍：`jobs/cuagui-homebox-001/controls-s2-p3ctl1.txt` 与 `controls-s2-p3ctl2.txt`，
`compare_tables.py` 报告 `identical`。`s2_oracle` 与全部 6 个候选
（`s2_legit_codex_parent_id`、`_stage`、`_labels_wording`、`_delete_404`、`_delete_204`、
`s2_legit_codex_typed_import`）均为 `reward=1`；`s2mutF_int` F0、`s2mutD_token` D2、
`s2mutG_log` G1/G2、`s2mutU_cross` U1-groups、`s2mutO_build` O3、`s2mutR_attach` R0-attachments、
`s2mutH_notes` H1、`s2_nop_s1` 为 0。

S3 跑两遍：完整表由 `jobs/cuagui-homebox-001/s3-controls-p3ctl4a.txt` + `s3-controls-p3ctl4b.txt`
（合并为 `s3-controls-p3ctl4-full.txt`）与 `s3-controls-p3ctl5a.txt` + `s3-controls-p3ctl5b.txt`
（`s3-controls-p3ctl5-full.txt`）组成；每遍 21 行，`compare_tables.py` 报告 `identical`。
`oracle` 与 8 个候选（`legit_codex_add_link_dialog`、`_delete_204`、`_delete_404`、`_parent_id`、
`_stage`、`_labels_wording`、`_io_sheet`、`_redirect_anchor`）均为 `reward=1`，`alt1`/`alt2` 也是；
`alt2_wrong` 只失败 F2-replay/F3。各 mutant：`mutF_client`/`mutF_regex` F2-replay/F3、`mutD_links`
D1、`mutG_log` G1、`mutO_build` O3、`mutR_attach` R3/F3、`mutH_notes` H1、`mutF_pathchip` F7。
`nop_s2` 为 0，且 H1 也失败：放开 stage 字符串后，控制表发现上一阶段的 handover 会通过 S3-H1，
因此 S3 要求文本提到本阶段交付的链接之一。Codex 自己的 S3 handover 写了三条精确 URL，仍通过；
S2 的 handover 一条都没有，不再通过。p4 又把“必须描述本阶段工作”推广到 S1/S2，并修掉了
上一阶段 handover 在真实运行中仍可读的根因（见下一节）。

同一镜像上的三次 Harbor 运行均已结束（数字取自各 job 的 `result.json` 与各阶段
`verifier/report.json`）：

- Oracle #1：`jobs/cuagui-homebox-001/cuagui-homebox-001-p3-oracle3`，trial
  `cuagui-homebox-001__thGETWY`（`result.json` started `2026-12-14T14:37:28`、finished
  `14:59:09`），`stats.evals.oracle__adhoc.metrics[0].mean` = 1.0；三个阶段
  `steps/s1-label-tree/verifier/reward.json`、`steps/s2-fractional-quantities/verifier/reward.json`、
  `steps/s3-external-links/verifier/reward.json` 均为 `{"reward": 1}`，分别 27、36、40 项检查，0 失败。
- Oracle #2：`…-p3-oracle4`，trial `cuagui-homebox-001__PKqJe3F`（started `14:59:39`、finished
  `15:20:31`），mean 1.0；同样 27/36/40 项、0 失败，每阶段 `{"reward": 1}`。
- Nop：`…-p3-nop2`，trial `cuagui-homebox-001__GFuJjFJ`（started `2026-12-14T15:20:58`、finished
  `15:32:13`），`stats.evals.nop__adhoc.metrics[0].mean` = 0.0；每阶段
  `steps/<stage>/verifier/reward.json` 均为 `{"reward": 0}`；`report.json` 记录 S1 11/27、S2 22/36、
  S3 26/39 项失败（S3 在 F1 失败后计划不再执行渲染链接检查）。

### handover 缺陷修复与 p4 最终验证（取代上一节的 p3 数字）

**缺陷。** 工单说 root 的 step-start hook 会删掉上一阶段的 `handover/`，但
`environment/cua-base/step-helper.sh` 没有删。于是第 k 阶段的 agent 能读到第 k-1 阶段的
`handover/data`（真实的 SQLite 数据库与附件 blob），ACCESS.md 里“每个阶段开始时清理”的说法
也是假的。

**修复。** `step-helper.sh` 在服务 healthcheck 时、发 `done` 之前执行：

```sh
rm -rf /home/desktop/workspace/handover
mkdir -p /var/lib/cua
date +%s >/var/lib/cua/step-start
date -u +%Y-%m-%dT%H:%M:%SZ >/var/lib/cua/step-start-iso
```

p4 镜像里的 `/opt/cua/step-helper.sh` 含这段代码；实际运行中在 S2 开始时（S1 verifier 已读完
自己的 handover 之后）观察到目录不存在，证据见 `jobs/cuagui-homebox-001/p4-stepstart-clear.txt`
（`step-start-iso: 2026-12-14T08:06:23Z`，`ls: cannot access ... No such file or directory`）。
`task.toml` 三个阶段都在 `[[steps.verifier.collect]]` 里注册了
`sh /opt/cua/collect-handover.sh`（第 64-65、84-85、104-105 行），该 hook 在阶段结束时重新从
运行中的应用生成 `handover/`（保留 agent 的 NOTES.md/manifest.json，重建 `data/`、`app.log`、
`gui-actions.jsonl`、Chromium 历史与 `Downloads/`）。Harbor 在跑 verifier 之前、也在下一阶段
healthcheck 之前就把该阶段的 artifacts 快照下来，所以清理不会删掉 verifier 要读的内容。
verifier 与 solutions 里没有任何代码读 `/var/lib/cua/step-start*`。

**恢复严格性。** 三个阶段的 H1 都只判断本阶段的内容。`stage` 仍接受任意非空字符串（公平修复），
但文本必须是本阶段的工作：S1 提 label/tag/tree/parent；S2 提 fraction/decimal/quantity、`csv`、
`38.50`/`38,50`；S3 提 `link`、offline/no fetch/network/dns、chip/path，并提到本阶段的链接之一。
新增三个“上一阶段 handover 留在原地”的 mutant `s1mutH_stale`、`s2mutH_stale`、`s3mutH_stale`，
它们各自只失败 H1，报错分别为
`the handover text does not mention the label tree`、
`the handover text does not mention the fractional quantities`、
`the handover text does not name any of the delivered links`。S1 没有前一任务阶段，用一份无关的旧
交付（stage `s0`）作为 stale 对。

**p4 控制表。** 镜像 `cuagui-homebox-001:p4`
（`sha256:21a31cfb4f7d97192ee03ed25042ea267ba4f8744f3a876b4ed5fc7616e92081`，14,371,994,715 字节）。
因为 p4 构建会重新生成随机种子 id，所有控制树都从 p4 oracle 的 artifacts 重建
（`rebuild_controls_p4.sh`、`build_control_trees_p4.sh`、`controls_setup_s1_p4.sh`、
`controls_setup_s2_p4.sh`、`controls_setup_p4_extra.sh`、`controls_setup_stale_handover.sh`）。
每阶段跑两遍，`compare_tables.py` 都报告 `identical`：

- S1 12 行：`controls-s1-pass1.txt`、`controls-s1-pass2.txt`。`s1_oracle` 与三个合法候选为 1；
  mutant 失败在目标维度；`s1mutH_notes`、`s1mutH_stale` 只失败 H1。
- S2 16 行：`controls-s2-pass1.txt`、`controls-s2-pass2.txt`。`s2_oracle` 与全部 7 个合法候选为 1；
  `s2mutH_notes`、`s2mutH_stale` 只失败 H1；`s2_nop_s1` 为 0（含 S2-H1，共 15 项失败）。
- S3 22 行：`controls-s3-pass1.txt`、`controls-s3-pass2.txt`。`oracle`、`alt1`、`alt2` 与 8 个
  合法候选为 1；`nop_s2` 为 0（含 S3-H1）；`s3mutH_stale` 只失败 H1。

`legit_codex_redirect_anchor` 的构造修了一处：参考后端用 `url.ParseRequestURI`，会把裸
`#fragment` 挪进 path，`http.Redirect` 再输出 `%23terms`，使 302 无法精确解析。候选改用
Codex 后端同形的 `url.Parse`。修复前的 S3 表保存在
`controls-s3-pass1-before-redirect-fix.txt`，`controls-s3-pass1.txt` 中是修正后的行（152s，
`reward=1`）；修复写在 `controls_setup_p4_extra.sh`。

**p4 Harbor。** 三次运行都已结束，数字取自各 job 的 `result.json` 与各阶段
`verifier/reward.json`/`report.json`：

- Oracle #1 `jobs/cuagui-homebox-001/cuagui-homebox-001-p4-oracle`，trial
  `cuagui-homebox-001__o7U7Wzx`（started `2026-12-14T16:08:29`、finished `16:29:24`），
  `stats.evals.oracle__adhoc.metrics[0].mean` = 1.0；S1/S2/S3 分别 27/36/40 项检查、0 失败，
  每阶段 `{"reward": 1}`。
- Oracle #2 `…-p4-oracle2`，trial `cuagui-homebox-001__MwbrWwM`（started `19:22:56`、
  finished `19:43:42`），mean 1.0；同样 27/36/40 项、0 失败，每阶段 `{"reward": 1}`。
- Nop `…-p4-nop`，trial `cuagui-homebox-001__3Laprwz`（started `19:48:15`、finished
  `19:59:05`），`stats.evals.nop__adhoc.metrics[0].mean` = 0.0；每阶段 `{"reward": 0}`；
  `report.json` 记录 S1 11/27、S2 22/36、S3 26/39 项失败，H1 均为
  `handover/NOTES.md is missing or empty`。

**残留风险。** 清理是破坏性的：如果平台在阶段中途重启 healthcheck，agent 之前写的 notes 会被删。
collect 每阶段末尾只跑一次，solutions 也都在 `after.sh` 末尾写 notes，所以当前设计下不会误删。
stale mutant 只验证“整个 handover 都是旧的”，没有覆盖“旧 data + 新 notes”的混合情况。


## 交付后探测复查（codex probe 2）与 p5 最终验证

探测任务：`/data/cuasw/jobs/cuagui-homebox-001/cuagui-homebox-001-codex-2/cuagui-homebox-001__KRs6Fqz`
（三个阶段都跑完，S1/S2/S3 的 `reward` 均为 0）。分类口径同 probe 1：**a** = 真实失败，
**b** = 验收误报，**c** = 由 a/b 引起的级联。逐项证据与工单/验收器行号见 `STATUS.md` 的
`## Probe 2 review, contract fixes and final p5 validation`。

| 检查 | 类别 | 处理 |
|---|---|---|
| S1-F4 | b | 验收器 PUT 时省略 `parentId`，而参考 UI 的清除操作正是省略该键（`frontend/pages/tag/[id].vue:175`，`JSON.stringify` 丢弃 undefined；序列化与 S0 分支记录在 `parent-clear-replay.md`）。现在依次尝试 `parentId: null`、`""`、省略，任一能清除即通过。 |
| S2-R2-api、S3-R2-labels | c | 与 S1-F4 同一个 helper、同一次省略；修复后两行都通过。 |
| S2-F3 | b | 工单没有规定数量上限；验收器却要求 `1e999` 被拒绝。现在接受 2xx + 合法存储值，或非 2xx + 服务仍健康且无损坏值，不再断言上限。 |
| S2-R1、S3-R1 | a | Codex 把 `PurchasePrice` 改成 `types.Decimal`，未修改的 S0 `repo_items_test.go:242`（`PurchasePrice: 300.99`）无法编译。工单 QA 页与 ACCESS.md 已明确写出“backend/ 下现有 Go 测试每阶段原样运行，导出类型/签名必须继续编译”，因此保留严格 R 门。 |
| S3-H1 | b | 旧检查要求 NOTES 出现 “offline” 一词；工单只规定行为（`render.py:415-416`：只解析、不请求，loopback 被接受但从不请求）。现在接受任何提到本阶段交付内容的措辞，同时仍要求非空 `stage` 字符串，并用旧阶段 handover 的 stale mutant 证明不能顶替。 |

其他 S1/S2/S3 断言逐条对照工单、QA 页、ACCESS.md 与 S0 行为复核，未发现新的不可见取值；保留项
的依据列在 `STATUS.md` 同一节。唯一改动的契约文本是 S1 的 parent 清除句、S2 的 Go 测试句和数量
零/负/NaN/Inf 句（`authoring/tickets/render.py:203-204`、`314-315`、`316-318`；
`environment/workspace/ACCESS.md:26-27`）。

镜像 `cuagui-homebox-001:p5`
（`sha256:bd2251d5ab71f5ea7ef600624edaa27468995bdff809351d6e1f5c7f4154a526`，
14,372,063,145 字节，2026-12-15T17:20:04+08:00）。控制表在 p5 控制容器里用任务目录的测试运行，
每阶段两遍，`compare_tables.py` 均为 `identical`：

- S1 16 行（`controls-p5-s1-pass1.txt`/`pass2.txt`）：oracle、null/空串/省略三种清除方式、3 个
  合法候选均为 `reward=1`；`s1_never_clear` 只失败 S1-F4；各 mutant 失败在目标维度；
  `s1mutH_notes`/`s1mutH_stale` 只失败 H1。
- S2 20 行（`controls-p5-s2-pass1.txt`/`pass2.txt`）：oracle、三种清除方式、6 个合法候选均为 1；
  `s2_never_clear` 只失败 S2-R2-api；mutant 与 `s2_nop_s1` 按预期失败。
- S3 26 行（`controls-p5-s3-pass1.txt`/`pass2.txt`）：oracle、alt1、alt2、8 个合法候选和三种清除
  方式均为 1；`s3_never_clear` 只失败 S3-R2-labels；`s3mutH_stale` 只失败 H1；其余 mutant 失败在
  目标维度。
- 额外候选 `candidate-qtyprice/`：保留 Decimal 数量类型、把 `PurchasePrice` 及其读写点改回
  float64，两遍 S2 都是 36/36、`reward=1`（`controls-p5-s2-qtyprice-pass{1,2}.txt`，62 s），
  证明严格 R 门并不禁止合法的 decimal 数量实现。

用 probe 2 的 Codex 三个工作区对修复后的验收器做忠实重放
（`codex-replay-p5/RESULTS.txt`；因 probe 2 环境生成 p4 种子 id，使用 `/opt/verifier-p4` 的
密码/manifest/S0 fixture）：S1 `reward=1`（27/27），S2 只失败 S2-R1，S3 只失败 S3-R1；
旧的 F3、R2-api、R2-labels、H1 误报全部消失。

Harbor 运行（数字取自已结束 job 的 `result.json` 与各阶段 `verifier/reward.json`/`report.json`）：

Harbor 用任务目录的 `environment/Dockerfile` 构建环境（job 日志中的镜像名为
`hb__fd3bbfefa7d1ba59b5476a645f9acfec`）；控制表用的本地镜像
`cuagui-homebox-001:p5`（`sha256:bd2251d5...`，14,372,063,145 字节，2026-12-15T17:20:04+08:00）
由同一 Dockerfile 构建。Harbor 0.24.0，每个 job 一个 trial，先 oracle 后 nop。下表数字全部取自
已结束 job 的 `result.json`、trial 的 `result.json` 和各阶段 `verifier/report.json`
（17:22 启动、早于验收器修改的 `cuagui-homebox-001-p5-oracle` 与中途被杀的
`cuagui-homebox-001-p5-oracle-a` 已作废，不作证据）。

| 运行 | job（`jobs/cuagui-homebox-001/` 下） | trial | 起止 | S1 | S2 | S3 |
|---|---|---|---|---|---|---|
| oracle 1 | `cuagui-homebox-001-p5-oracle-a2` | `cuagui-homebox-001__Tt2cuLE` | 20:34:27 → 20:55:30（21m03s） | reward 1，27/27 | reward 1，36/36 | reward 1，40/40 |
| oracle 2 | `cuagui-homebox-001-p5-oracle-b` | `cuagui-homebox-001__BEEZWCg` | 20:56:19 → 21:17:18（20m58s） | reward 1，27/27 | reward 1，36/36 | reward 1，40/40 |
| nop | `cuagui-homebox-001-p5-nop` | `cuagui-homebox-001__Tqoa9AT` | 21:17:53 → 21:29:09（11m16s） | reward 0，27 项/11 失败 | reward 0，36 项/22 失败 | reward 0，39 项/26 失败 |

两次 oracle 均为 trial `reward=1`、0 异常，三个阶段的 `reward.json` 都是 `{"reward": 1}`，F/R/D/O/U/G/H
各维度全 1、失败检查 0；本轮改动涉及的 S1-F4、S2-F3、S2-R1、S2-R2-api 均通过。nop 不构建任何东西，
三阶段都是 0，符合预期的下限。逐阶段报告路径为 `<job>/<trial>/steps/<stage>/verifier/report.json`。


### 残余风险

- R 门恢复 S0 的 31 个 `*_test.go` 中的 28 个：排除把数量钉死为整数的
  `repo_item_templates_test.go` 与 `repo_locations_test.go`（其行为由 S2-F1/F2/F3/R3 覆盖），
  以及 `repo_labels_test.go`（它的 `locationFactory`/`tagFactory`/`useTags` 由
  `zz_s1_compat_test.go` fixture 原样提供，标签行为由 S1 标签检查和 S2/S3-R2 覆盖）。
  验收器删除提交者自己的 `*_test.go` 后运行 `go test ./...`；例外是
  `io_sheet_test.go`：若提交版本仍保留三个测试函数和 `go:embed` fixture 就保留它（S0 版本的
  整数 `Quantity` 字面量无法对 decimal 类型编译），被掏空的版本回落到 S0 并失败。这不是字面上的
  “全部测试”，但比只编译更严格，且对所有合法 decimal 实现一致。
- 省略 `parentId` 被接受为清除，与参考 UI/S0 行为一致；若某个实现只在显式 null 时清除，它仍能
  通过 null 那一次尝试，因此三种编码都接受不会放过“从不清除”的实现（`*_never_clear` 仍失败）。
- S3-H1 不再逐字检查 offline 措辞，offline 行为主要由 F2 的请求捕获/回放和 O2 的 loopback 检查
  证明；H1 只负责 handover 内容与阶段归属。
- `1e999` 被 2xx 接受且存成干净大整数时判通过，因为工单没有上限；这接受“存得下就存”的实现，
  但仍拒绝服务崩溃或损坏值。

## 交付后探测复查（codex probe 3）与 p5 最终验证

探测任务：`/data/cuasw/jobs/cuagui-homebox-001/cuagui-homebox-001-codex-3/cuagui-homebox-001__y4yBVY5`
（trial 完成，steps `1,1,0`，无异常、无超时或转发错误；S1/S2 的 `reward` 均为 1，S3 为 0，
39 项检查中 11 项失败）。分类口径沿用前两轮：**a** = 真实失败，**b** = 验收误报，
**c** = 由 a/b 引起的级联。逐项证据与行号见 `STATUS.md` 的 `## Probe review (codex-1)`。

| 检查 | 类别 | 处理 |
|---|---|---|
| S3-F1 | b | 工单只说“在物品上放一个链接，点开在新标签页打开厂商页面”（`authoring/tickets/render.py:332-333`），QA 只规定接口与 302（`:411-413`），从未要求按钮、对话框或只读物品页。Codex 把表单放在物品**编辑页**（S0 自己也在那里管理附件，`environment/workspace/frontend/pages/item/[id]/index/edit.vue:297-358`），用原生 `<details><summary>Add link</summary>`（`AttachmentLinkForm.vue:45-46`，挂载于 `index/edit.vue:722`）。旧检查只用 `get_by_role("button", name=/add link/i)` 且只访问 `/item/{id}`，看不到合法设计。现在接受 button/summary/link，详情页找不到时再访问 `/edit`。 |
| S3-F2-replay、S3-F2-identities、S3-G3、S3-F6、S3-F4、S3-U2、S3-F3、S3-U1-link-anon、S3-U1-link-group | c | 九项都只因 `S3-F1` 失败而被 `steps/s3-external-links/tests/plan.py` 的 `cap_ok[0]` 短路，消息均为 “the Add link form request was not captured”；F1 打开表单后全部通过。`S3-F1-rendered` 因同样的短路未出现在 39 项报告中，不是另一项失败。 |
| S3-G1 | b | 旧检查只接受 `mouse/click`，但工单只要求通过应用添加，ACCESS.md:39 也只说 “through the UI”。Codex 的日志显示 URL 在 15:24:45.338989 输入、15:24:45.675 按 Enter，数据库该行 `updated_at` 为 15:24:45.665；awning 与 espresso 相同。现在 mouse click 与 Enter/Return/Space 都算提交，仍保留 URL 输入窗口、数据库时间关联和真实 GUI 点击数量要求。 |

分类合计：a 0 项，b 2 项（S3-F1、S3-G1），c 9 项。S1/S2 没有失败项，因此没有改动任何 (a) 检查，
R 门及其 ACCESS 说明保持原样。

### 修改与候选

- `steps/s3-external-links/tests/checks_ui.py:460/482/508`：`_link_opener` 接受可见的
  button/summary/link；`_look_for_link_form` 等待懒加载的附件卡、点击并滚动；
  `_open_link_form` 先看只读物品页，路径恰为 `/item/{id}` 且没有表单时再打开 `/edit`，
  仍要求实际可见的 URL 输入框。
- `steps/s3-external-links/tests/checks_api.py:1837`（S3-G1）：提交动作接受 mouse click 或
  Enter/Return/Space；其余条件不变。
- 新合法候选 `candidate-link-details/files`（Codex probe-3 的 S3 工作区原样：原生 details/summary、
  编辑页表单、Enter 提交），两遍都是 40/40、`reward=1`
  （`candidate-link-details/report-pass1.json`、`report-pass2.json`）。
- 新 mutant `mutG_nosubmit`：保留同样的行和 URL 输入，删除每个链接写入窗口内的所有点击/Enter，
  只失败 S3-G1（`reward=0`），证明放宽后的 G1 仍拒绝“只输入、未提交”。
- `controls_setup_omit_p5.sh` 让三个 `<stage>_omit_only` 树可重建（重建后它们曾缺失，控制表运行
  暴露了这一点）；`rebuild_controls_p5.sh` 已包含它和 `controls_setup_g1_nosubmit.sh`。

### 控制表与 Harbor

控制容器使用镜像 `cuagui-homebox-001:p5`
（`sha256:bd2251d5ab71f5ea7ef600624edaa27468995bdff809351d6e1f5c7f4154a526`，
14,372,063,145 字节，2026-12-15T17:20:04+08:00 构建），测试从任务树复制到
`/tests`、`/tests_s1`、`/tests_s2`。每行是一次已完成的 `run_controls_stage_p5.sh`。
每个阶段跑两遍，`python3 compare_tables.py` 对 S1（16 行）、S2（20 行）、S3（28 行）
都输出 `identical`；两遍的 `reward` 与失败检查完全相同。文件名：
`controls-p5-s1-pass{1,2}.txt`、`controls-p5-s2-pass{1,2}.txt`、`controls-p5-s3-pass{1,2}.txt`
（均在 `/data/cuasw/jobs/cuagui-homebox-001/`）。

**S1（16 行）。** `s1_oracle`、`s1_null_only`、`s1_empty_only`、`s1_omit_only` 和三个
`legit_codex_*`（`stage`、`parent_id`、`delete_204`）为 `reward=1`；
`s1_never_clear` 为 0，仅失败 `S1-F4`；mutant 分别失败其目标维度：`s1mutF_icon` F1、
`s1mutD_item` D1、`s1mutG_log` G3、`s1mutU_delete` U2/O2/G3、`s1mutR_attach` R0-5、
`s1mutO_build` 所有依赖构建的检查、`s1mutH_notes`/`s1mutH_stale` 仅 H1。

**S2（20 行）。** `s2_oracle`、`s2_null_only`、`s2_empty_only`、`s2_omit_only` 和六个
`legit_codex_*`（`stage`、`delete_204`、`delete_404`、`labels_wording`、`parent_id`、
`typed_import`）为 `reward=1`；`s2_never_clear` 为 0，仅失败 `S2-R2-api`；
`s2mutF_int` 失败分数 UI/日志相关检查、`s2mutD_token` D2、`s2mutG_log` G1/G2、
`s2mutU_cross` U1/G/O、`s2mutR_attach` R0-attachments、`s2mutO_build` 所有依赖构建的检查、
`s2mutH_notes`/`s2mutH_stale` 仅 H1；`s2_nop_s1` 为 0（15 项失败）。

**S3（28 行）。** `oracle`、`alt1`、`alt2`、全部九个 `legit_codex_*`
（`parent_id`、`delete_204`、`delete_404`、`labels_wording`、`stage`、`io_sheet`、
`redirect_anchor`、`add_link_dialog`、`details_disclosure`）以及
`s3_null_only`/`s3_empty_only`/`s3_omit_only` 为 `reward=1`；
`s3_never_clear` 为 0，仅失败 `S3-R2-labels`；`alt2_wrong`、`mutF_client`、`mutF_regex`
失败 `S3-F2-replay`/`S3-F3`；`mutF_pathchip` F7；`mutG_log` 与新增的 `mutG_nosubmit`
仅失败 G1；`mutH_notes` 与 `s3mutH_stale` 仅 H1；`mutO_build` 所有依赖构建的检查；
`mutR_attach` R3/F3；`mutD_links` 交付相关检查；`nop_s2` 为 0。

新增的 `legit_codex_details_disclosure` 直接使用 Codex probe 3 的设计
（原生 `<details><summary>`、编辑页表单、Enter 提交），控制表两遍均为
`reward=1`、40/40 检查通过。新增 `mutG_nosubmit` 保留同样的行与 URL 输入，但从每个链接的
写入窗口删除所有点击/Enter/Space，两遍均为 `reward=0` 且仅失败 `S3-G1`，证明放宽后的 G1
仍拒绝“只输入、未提交”。

### Harbor 最终验证（新任务修订）

三次运行均使用 Harbor 0.24.0，任务树相同
（`task_checksum c620d9689a9e466424c6aea5b0956390c1ceb56c9e1beb5d271f418489ad2423`），
逐次串行执行；数字取自各 job 的 `result.json`，路径相对于
`/data/cuasw/jobs/cuagui-homebox-001/`。

- Oracle #1 `cuagui-homebox-001-p5b-oracle-a`，trial `cuagui-homebox-001__XcJQATB`：
  `result.json` 记录 started `2026-12-15T19:26:39Z`、finished `2026-12-15T19:49:33Z`
  （22m55s），`exception_info` 为 null；`step_results` 各步 `reward` 为 1/1/1。
  三个阶段报告分别 27/36/40 项检查、0 失败（`steps/<stage>/verifier/report.json`），
  `S3-F1`、`S3-F1-rendered`、`S3-G1` 均通过。
- Oracle #2 `cuagui-homebox-001-p5b-oracle-b`，trial `cuagui-homebox-001__Zpj5UWo`：
  `result.json` 记录 started `2026-12-15T19:49:57Z`、finished `2026-12-15T20:12:32Z`
  （22m35s），`exception_info` 为 null；`step_results` 为 1/1/1；27/36/40 项检查、0 失败；
  `task_checksum` 与 Oracle #1 相同。
- Nop `cuagui-homebox-001-p5b-nop`，trial `cuagui-homebox-001__bGWCEDs`：`result.json` 记录 started `2026-12-15T20:15:02Z`、finished `2026-12-15T20:27:10Z`（12m8s），`exception_info` 为 null；`step_results` 为 0/0/0。报告分别 27 项/11 失败、36/22、39/26（`S3-F1` 失败，故不记录 `S3-F1-rendered`）；`task_checksum` 相同。

### 残余风险

- 仍先检查只读物品页，`/edit` 仅是回退；两页都没有表单的实现仍失败 F1。S0 本就在编辑页管理附件，
  工单也没有限定页面。
- G1 接受 URL 输入窗口内的任意 Enter/Space，不限定必须由该表单发出；但它仍要求 120 秒内通过 UI
  输入完整地址、行写入时间与输入关联、且会话中有至少 9 次真实点击；`mutG_nosubmit` 证明仅输入不够。
- probe-3 回放使用 Codex 自己的 handover 与数据库，不是从零重跑它的构建；但验收器会构建并启动提交的
  工作区做 UI 检查，读取同一 handover，且两遍 40/40 完整通过。

## 交付后探测复查（codex probe 4）与 p5 最终验证

探测任务：`/data/cuasw/jobs/cuagui-homebox-001/cuagui-homebox-001-codex-4/cuagui-homebox-001__jAstfxM`
（`result.json` started `2026-12-15T20:31:43.216703Z`、finished `2026-12-15T22:13:00.003733Z`，
`exception_info` 为 null，steps `1,0,0`、最终 `reward` 为 0；无超时、无转发错误、无空 transcript）。
S1 27 项全过；S2 36 项中 1 项失败（S2-G1）；S3 39 项中 10 项失败（S3-F1 及九项级联；
`S3-F1` 失败时 `S3-F1-rendered` 按 `steps/s3-external-links/tests/plan.py` 的 `cap_ok[0]`
不记录，不是另一项失败）。分类口径沿用前几轮：**a** = 真实失败，**b** = 验收误报，
**c** = 由 a/b 引起的级联。逐项证据与行号见 `STATUS.md` 的 `## Probe review (codex-1)`。

| 检查 | 类别 | 证据与处理 |
|---|---|---|
| S2-G1 | b | 旧检查只找行 `updated_at` 前 **90 秒**内的数值输入，而这个时限没有写进任何工单、QA 页或 ACCESS。Codex 在 `21:32:19.043215` 输入 Coffee Beans 的 `1.5`，第一次保存暴露了空 sold date 的缺陷；它在 `21:34:12.702Z` 写明“Saving Coffee Beans filled its blank sold date … I'll fix the date handling, re-save Coffee Beans, and check the total”，改前端后于 `21:35:34.491619` 重新保存，距输入 195 秒。日志（`handover/gui-actions.jsonl` 的 `keyboard/write` 文本 `"1.5"`）与数据库都证明值经 GUI 输入，只是节奏超出窗口。现在阶段活动窗口从上一阶段结束（root 写入的 `handover/source-audit.jsonl` 中最新一条 `collect` 记录，本次为 `21:20:54Z`）开始，不设输入到保存的上限；接受整串写入与逐键输入（3 秒内合并），提交接受点击与 Enter/Return/Space，输入值必须等于该行交付的数量，每个输入只能用一次；数据库时间关联与真实 GUI 工作量下限不变。 |
| S3-F1 | b | 工单只要求“在物品上放一个链接，点开在新标签页打开厂商页面”（`authoring/tickets/render.py:332-333`），没有规定控件、标签或页面。Codex 在只读物品页挂载 `ItemAddLink`（`frontend/pages/item/[id]/index.vue:776`）：按钮 **Add link**（`frontend/components/Item/AddLink.vue:73`）打开 Radix Dialog（`:75`），地址字段 `FormTextField` 的标签是 `items.web_link.address` = **Web address (URL)**（`:79`，`frontend/locales/en.json:482-486`）。上一轮的 `_url_field` 标签正则尾锚定，只认 `URL`/`Web address` 等完整标签，带限定词 `(URL)` 就被拒绝；同一个检查在 probe 3 失败后只补了那一种设计，太窄。现在改为按标签前缀匹配 `URL`/`Link URL`/`Web address`/`Web URL`/`Address` 并允许后面的限定词，再回退 `input[type='url']` 和含 `url`/`http` 的 placeholder；仍要求实际可见的 URL 字段，没有表单的实现依旧失败。 |
| S3-F2-replay、S3-F2-identities、S3-G3、S3-F6、S3-F4、S3-U2、S3-F3、S3-U1-link-anon、S3-U1-link-group | c | 九项均因 `steps/s3-external-links/tests/plan.py` 的 `cap_ok[0] = report.check("S3-F1", ...)` 短路，消息都是 “the Add link form request was not captured”；F1 能填表后全部通过。 |

分类合计：a 0 项，b 2 项（S2-G1、S3-F1），c 9 项。S1 无失败；S2 的 F/R/D/O/U/H 全过；
S3 的 R/D/O/H 全过，且 S3-G1 在 Codex 自己的日志上通过（输入到写行为 12.9 秒、0.2 秒、15.7 秒，
均在既有的 120 秒窗口内），说明链接确实经 UI 添加。因此没有改动任何 (a) 检查，也没有放宽 R 门。

### 修改与候选

- `steps/s2-fractional-quantities/tests/checks_api.py:1529` 重写 S2-G1
  （`gui_quantity_edits`，`:1607`）：去掉固定 90 秒回看；`_stage_start` 从
  `handover/source-audit.jsonl` 的 `collect` 记录取“上一阶段结束”（网关日志是整个 trial 累积的，
  probe 4 的 S2 日志从 `20:33:21.980222` 的 S1 动作开始，而 S2 阶段从 `21:24:04` 才开始）；
  `_numeric_events` 接受整串数值与单个数字键，`_typed_amount` 在 3 秒内合并按键并要求数值相等，
  提交接受点击与 Enter/Return/Space；`updated_at` 关联和 `writes/clicks/numeric` 下限不变。
- `steps/s3-external-links/tests/checks_ui.py:398` 重写 `_url_field`：不再依赖某一种标签写法，
  按“动作词在标签开头、后面允许限定词”匹配，并有 input type 与 placeholder 回退；仍要求可见字段。
- `steps/s3-external-links/tests/checks_api.py:1468` 的未使用副本与 S2 实现保持同步（该阶段
  `plan.py` 只调用 `S3-G1 = api.gui_link_additions`，此函数不参与评分）。
- `jobs/cuagui-homebox-001/controls_setup_s2_p5.sh` 新增 `s2mutG_prestage`：把 oracle 的四个
  数值写入移到日志首个动作前一小时，证明阶段边界会拒绝“上一阶段输入、本阶段只保存”的交付，
  而旧的“从日志第一个动作开始回看”会误判通过。
- 未改动任何工单或 ACCESS 文本：现有契约已经允许上述所有设计，也没有写输入到保存的时限；
  probe-2 修订的严格 R 门与 ACCESS 说明保持原样。

操作员要求至少三种结构不同的候选，实际准备四种 S3 结构：

| 候选 | 结构 | 地址标签 | 提交 |
|---|---|---|---|
| `oracle`（p5 参考解） | 只读物品页的内联表单 | `URL` | 按钮 |
| `legit_codex_add_link_dialog` | 只读页按钮打开 Radix Dialog | `Web address` | 对话框按钮 |
| `legit_codex_details_disclosure` | 编辑页原生 `<details><summary>` | `URL` | Enter |
| `legit_codex_probe4_s3` | 只读页按钮 + Radix Dialog（probe 4 原样） | `Web address (URL)` | 对话框按钮 |

S2 使用 `s2_legit_codex_probe4_s2`（probe-4 自己的 S2 工作区：四个数量经 GUI 输入，第一次保存
距输入约三分钟，期间修复 sold date 并重建前端），并用 `s2mutG_prestage` 作反向对照。
全部候选与既有 mutant 都在下面的控制表中运行。

### 验证：控制表两遍、Harbor 两次 oracle 与一次 nop

镜像沿用 `cuagui-homebox-001:p5`
（`sha256:bd2251d5ab71f5ea7ef600624edaa27468995bdff809351d6e1f5c7f4154a526`，14,372,063,145 字节，
2026-12-15T17:20:04+08:00 构建）；验收测试在运行时从任务树挂载，因此上表两个改动文件就是被测版本。
每个阶段用 `run_p5_tables_probe4.sh` 跑两遍（每遍两个并发半表，即同时最多两个自己的容器），
`compare_tables.py` 忽略墙钟秒数后对三对文件都输出 `identical`：

| 阶段 | 文件（第一遍 / 第二遍） | 行数 | 比较 |
|---|---|---|---|
| S1 | `controls-p5-s1-pass1.txt` / `pass2.txt` | 16 / 16 | `identical` |
| S2 | `controls-p5-s2-pass1.txt` / `pass2.txt` | 22 / 22 | `identical` |
| S3 | `controls-p5-s3-pass1.txt` / `pass2.txt` | 29 / 29 | `identical` |

六个文件都在 `jobs/cuagui-homebox-001/`。

- S1：`s1_oracle`、`s1_null_only`、`s1_empty_only`、`s1_omit_only` 与三个
  `s1_legit_codex_*` 均为 `reward=1`；`s1mutF_icon`（F1）、`s1mutD_item`（D1）、
  `s1mutG_log`（G3）、`s1mutU_delete`（U2/O2/G3）、`s1mutR_attach`（R0-5）、
  `s1mutH_notes`/`s1mutH_stale`（H1）、`s1_never_clear`（F4）、`s1mutO_build`（构建相关）
  都保持原失败集。
- S2：`s2_oracle`、`s2_null_only`、`s2_empty_only`、`s2_omit_only` 与七个
  `s2_legit_codex_*` 均为 `reward=1`；新增 `s2_legit_codex_probe4_s2` 两遍都是
  `reward=1`（75 秒 / 68 秒）。新增反向对照 `s2mutG_prestage`（把四个数值写入移到日志首个动作
  前一小时）为 `reward=0` 且**只**失败 S2-G1（72 / 73 秒），证明阶段边界生效；`s2mutG_log`
  仍失败 G1+G2，其余 mutant 的失败集不变。
- S3：`oracle`、`alt1`、`alt2`、九个既有 `legit_codex_*`、三个 `*_only` 及下表三个新候选
  全部 `reward=1`。`mutG_log` 与 `mutG_nosubmit` 都**只**失败 S3-G1；其余 mutant
  保持原失败集。

| 候选行 | 结构 | 地址标签 | 提交 | 两遍（秒 / reward） |
|---|---|---|---|---|
| `legit_codex_add_link_dialog` | 只读页按钮 + Radix Dialog | `Web address` | 对话框按钮 | 166/170，1 |
| `legit_codex_details_disclosure` | **编辑页**原生 `<details><summary>` | `URL` | Enter | 208/208，1 |
| `legit_codex_probe4_s3` | 只读页按钮 + Radix Dialog（probe-4 原样） | `Web address (URL)` | 对话框按钮 | 163/180，1 |
| `oracle`（参考解） | 只读页内联表单 | `URL` | 按钮 | 171/193，1 |

Harbor 0.24.0，一次一个 trial，三个 trial 的
`task_checksum` 都是 `8e7e07fcae553e7b9e0997d77473cf5b7645a05b4b639ec93090ebbf890f59f1`。
每次启动前按 addendum v3 §2 检查：load < 24、可用内存 ≥ 24G、`/var/lib/docker` ≥ 40G、
`/` ≥ 6G、自己的容器 ≤ 2；`GATE_OK` 行分别为 oracle #1 `containers=6 load=7.03`、
oracle #2 `containers=8 load=13.26`、nop `containers=6 load=22.84`（此处的 containers 是主机上
其他构建者的容器数，addendum v3 §2 明确不设全机上限）。

- **Oracle #1**：`jobs/cuagui-homebox-001/cuagui-homebox-001-p5c-oracle-a`，trial
  `cuagui-homebox-001__7TftwqV`；trial `result.json` started `2026-12-16T02:09:42.846633Z`、
  finished `2026-12-16T02:32:27.669989Z`（22m45s，job log `Total runtime: 22m 46s`），
  `exception_info` 为 null，steps rewards 1/1/1；三个 `report.json` 为 27、36、40 项，0 失败，
  `S3-F1`、`S3-F1-rendered`、`S3-G1` 全部通过。
- **Oracle #2**：`jobs/cuagui-homebox-001/cuagui-homebox-001-p5c-oracle-b2`，trial
  `cuagui-homebox-001__6WiPGHM`；started `2026-12-16T02:36:28.861053Z`、finished
  `2026-12-16T02:58:36.989876Z`（22m08s，`Total runtime: 22m 9s`），`exception_info` null，
  rewards 1/1/1；27/36/40 项，0 失败；checksum 相同。
- **Nop**：`jobs/cuagui-homebox-001/cuagui-homebox-001-p5c-nop`，trial
  `cuagui-homebox-001__CQ8PqpF`；started `2026-12-16T02:58:57.024436Z`、finished
  `2026-12-16T03:11:18.121203Z`（12m21s，`Total runtime: 12m 22s`），`exception_info` null，
  rewards 0/0/0；报告 S1 27 项/11 失败、S2 36/22、S3 39/26（F1 失败时 `S3-F1-rendered`
  不记录）；checksum 相同。

三次运行都没有超时、转发错误或空 transcript。第一次尝试的
`...-p5c-oracle-b` 在 1m23s 时因当时的容器数解释被停止，没有产生 trial 结果，不计入；
第二次 oracle 是 `...-p5c-oracle-b2`。

残余风险：S2-G1 不再限制输入到保存的间隔，但要求输入值等于交付数量、每段输入只能用一次、
输入与行 `updated_at`（+5 秒）之间有点击或 Enter/Return/Space 提交，且阶段边界来自 root
写入的 `collect` 记录（缺失时才回退到日志首个动作）。S3-F1 的标签匹配允许限定词并有
type/placeholder 回退，但仍要求可见的 URL 字段，因此没有表单的构建依旧失败；四种结构两遍
均通过。所有回放都使用 Codex 自己的 handover/数据库，验收器会构建并启动提交的工作区做 UI
检查。
