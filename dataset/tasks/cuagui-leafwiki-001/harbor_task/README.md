# cuagui-leafwiki-001 — LeafWiki 多阶段 GUI 任务

本任务基于真实开源项目 [perber/leafwiki](https://github.com/perber/leafwiki)（MIT 许可），
在一个持续演进的 Go + React wiki 上连续完成四个阶段的需求。评测采用 Harbor 多步骤任务
（`multi_step_reward_strategy = "final"`），只有四个阶段全部通过才算成功。

## 阶段

| 阶段 | 目录 | 需求 |
| --- | --- | --- |
| S1 `s1-viewer-role` | `steps/s1-viewer-role` | 新增 Viewer 角色：只读访问、禁止写入、禁止自我提权；管理员可管理用户角色 |
| S2 `s2-page-metadata` | `steps/s2-page-metadata` | 每个页面有 owner、review date、tags；写入页面头部块（front matter），保留用户已有行与正文的字节不变 |
| S3 `s3-guest-editing` | `steps/s3-guest-editing` | 管理员设置页新增“Allow editing without login”开关，默认关闭、重启和重建后保持；开启后访客与 Viewer 可编辑 |
| S4 `s4-branding` | `steps/s4-branding` | 管理员 Branding 设置页：站点名称、Logo、Favicon；JSON 配置持久化、公开提供、仅管理员可改 |

每个阶段都有：`solution/`（参考实现与 GUI 交付脚本）、`tests/`（验证器）以及
`environment/tickets/<阶段>/` 中的 1280×800 工单截图。

## 运行方式

- 环境镜像由 `environment/Dockerfile` 构建（前端构建、Go 依赖、浏览器与工位均在镜像内）。
- `task.toml` 定义四个 `[[steps]]`，每步有健康检查（`/opt/cua/step-start.sh <阶段全名>`）
  和收集钩子（`cua_trajectory.py stop` + `collect-handover.sh`）。
- 验证器在独立环境中运行：恢复 handover、在 S0/S1 原始夹具上启动代理构建，用 root-only
  的种子密码登录并检查 F/R/D/O/U/G/H 七个维度。

## 目录

```
environment/        镜像定义、工位种子、工单图片、品牌素材
steps/<stage>/      solution/（参考实现与 after.sh 交付）、tests/（验证器）
authoring/          设计文档、对照实验（mutants/legit/deliveries）、校准脚本与结果
tests/              跨阶段静态检查
task.toml           Harbor 任务定义
task_spec.json      任务规格
STATUS.md           逐阶段记录与 Phase gate
```

## 本地验证

- `authoring/calibrate.py`：S1 对照表（15 个候选，含 oracle、nop、mutant、legit、delivery）。
- `authoring/calibrate2.py --stage s2|s3`：S2/S3 对照表。
- `authoring/calibrate3.py --stage s4` 与 `authoring/calibrate3b.py --stage s4`：
  S4 对照表，分别在 `authoring/results3`、`authoring/results3b` 中独立运行两遍。
- Harbor：`/root/.local/bin/harbor run -p . -a oracle|nop --job-name <名字> -n 1`。

## 评分

七个维度全部通过时 `reward = 1`：F（新行为）、R（S0 回归）、D（磁盘/数据保持）、
O（升级与重启）、U（权限与可见性）、G（GUI 交付证据）、H（防绕过审计）。
每个阶段在 `tests/plan.py` 中列出具体检查；`authoring/FINAL_DONE` 汇总最终校准与 Harbor 结果。

## Codex 探针复核（codex-1）

探针任务路径：`/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-codex-1/cuagui-leafwiki-001__LSrdpJj`，
四个阶段 reward 为 1/0/0/0。失败检查共 25 项，分类结果是 **0 项真实失败 (a)**、**17 项验证器
假阴性 (b)**、**8 项级联 (c)**。逐项证据见 `STATUS.md` 的 `## Probe review (codex-1)` 表；
下表是同一分类的中文摘要。

| 检查 | 阶段 | 类别 | 证据摘要 |
| --- | --- | --- | --- |
| `ui-admin-metadata-save` | S2/S3/S4 | (b) | 工单只要求“从页面编辑”，QA 只规定 Owner/Review date/Tags 三个标签。Codex 用只读 `<dl>` 加 `Edit metadata` 按钮打开内联表单（`PageReview.tsx:53,56,71,85,123,145`），旧检查只找名为 Page Settings 的控件。 |
| `ui-editor-metadata-save` | S2/S3/S4 | (b) | 同一个表单，编辑者也能打开；旧检查同样只找 Page Settings。 |
| `delivery-metadata-gui-actions` | S2/S3/S4 | (b) | Codex 用原生日期控件逐位按键输入，`gui-actions.jsonl` 记录 102–109 等为 `0 1 1 5 2 0 2 7`（即 01152027）；旧检查要求一次写入完整字符串 `2027-01-15`。 |
| `delivery-metadata-dialogs` | S2/S3/S4 | (b) | 同一批按键记录已经包含三个日期；旧检查按完整字符串计数为 0。 |
| `ui-admin-metadata-preserves-header` | S2/S3/S4 | (c) | 因 `ui-admin-metadata-save` 前置失败而跳过。 |
| `metadata-write-permissions*` | S2/S3/S4 | (c) | 因 `ui-admin-metadata-save` 前置失败而跳过。 |
| `source-audit-clean` | S4 | (b) | 审计把 `index.html` 与 `vite.config.ts` 的修改标成 `serve-setup-changed`。品牌工单要求在浏览器标签页显示 favicon、`GET /favicon.svg` 提供上传的图标（`render_s4.py:166,173`），Codex 因此在 `index.html:5` 增加 `<link rel="icon" href="/favicon.svg" />`，并在 vite 配置中加 `/favicon.svg` 与 `/branding/<file>` 代理；这是功能的一部分。 |
| `ui-branding-admin-page` | S4 | (b) | QA 规定字段标签是 Site Name，按钮是 Upload Image/Upload Favicon/Save Settings（`render_s4.py:154`）。Codex 的实现完全符合；旧检查额外要求一个标签为 “Logo” 的文件输入。 |
| `ui-branding-upload` | S4 | (b) | 旧检查等待 `img[alt="Logo"]`；工单只规定两个上传按钮。Codex 的按钮打开文件选择器，`app.log` 1420/1422 显示两个 POST 均 200，预览图使用 `alt="Current logo"`。 |
| `ui-branding-header` | S4 | (b) | QA 只说“页头显示 logo 和站点名”，未规定 alt 文本；Codex 使用 `alt=""` 的 `<img src="/branding/...">`，旧检查要求 `alt="Logo"`。 |
| `ui-branding-login` | S4 | (b) | QA 只说登录页使用站点名（`render_s4.py:173`），旧检查却要求 logo 且 alt 为 Logo。 |

修复（只改 (b)，不动 (a)）：

- **页面元数据表单**（S2/S3/S4 `checks_ui.py`）：三个标签和至少两个可见输入必须属于同一个
  最小元素；打开控件依次接受已有表单、常见名称、含 metadata 的控件，以及三个标签所在区域内
  的任意可见按钮（包括纯 `Edit`）。标签与输入必须同域，页面别处的输入不算。
- **交付日志**（S2/S3/S4 `checks_api.py`）：连续的单数字 `keyboard/press` 合并为一个输入串；
  日期接受 ISO、`M/D/YYYY` 和 mmddyyyy/ddmmyyyy/yyyymmdd 三种 8 位顺序，不要求特定控件
  按键序列或点击路径。
- **源码审计**（`environment/audit/source-audit.py`）：`INFRA` 只匹配 `run.sh` 与 `ACCESS.md`；
  `index.html`、vite/tsconfig 与内部 Go 文件按 served source 扫描新增行。该修改已烘焙进
  `cuagui-leafwiki-001:p5`。
- **品牌**（S4 `checks_ui.py`）：管理页只检查题面声明的 Site Name、已保存值和三个按钮；
  上传检查用两个声明按钮触发文件选择器，再核对 `GET /api/branding` 与
  `GET /branding/<file>` 的字节；页头检查可见且已加载的 `/branding/` 图片、站点名和标签页
  标题，favicon 链接允许 `?v=` 缓存参数；登录页只要求站点名。

新增合法候选（每项修复至少一个，均按 Codex 的设计建模）：S2/S3 `legit:codex-inline-form`、
S2 `legit:edit-button`、S2/S3 `legit:codex-date-widget`、S4 `legit:codex-alts`（Codex 的
`index.html`、vite 代理、隐藏文件输入上传按钮、空 alt 页头、`Current logo` 预览、可切换
元数据表单）。未放宽任何 mutant 或 oracle。

验证（镜像 `cuagui-leafwiki-001:p5`，2026-12-14）：四张对照表各跑两遍，每项候选一个新容器，
验证器使用本树中的测试；日志与汇总在 `authoring/evidence/probe/run1/`、`run2/`。

| 阶段 | 候选数 | 第一遍 | 第二遍 |
| --- | --- | --- | --- |
| S1 | 15 | 15/15：oracle 1、nop 0、9 个 mutant 各自在目标维度为 0、3 个 legit 1、2 个 delivery 1 | 逐行相同 |
| S2 | 18 | 18/18：oracle 1、nop/nop:s1 0、6 个 mutant 0、4 个 legit 1、2 个 delivery 1，新增 `codex-inline-form`/`codex-date-widget`/`edit-button` 均 1 | 逐行相同 |
| S3 | 17 | 17/17：oracle 1、nop/nop:s1s2 0、8 个 mutant 0、2 个 legit 1、2 个 delivery 1，新增 `codex-inline-form`/`codex-date-widget` 均 1 | 逐行相同 |
| S4 | 16 | 16/16：oracle 1、nop/nop:s1s2s3 0、7 个 mutant 0、2 个 legit 1、3 个 delivery 1，新增 `codex-alts` 1 | 所有候选的通过/失败行相同 |

S4 第二遍中 `mutant:no-trim` 多出 4 项失败：其他构建者占满容器队列、主机负载约 30 时，
一次匿名 `DELETE /api/pages/<id>` 返回 401，未删除的探针页改变了页面树，开关相关检查因此
跳过。该 mutant 仍在目标 F 维度失败；相关检查本次未改，同一时段两次 oracle 都是 1，按主机
负载瞬时波动记录。

修复后的 Harbor 结果来自已完成的作业：

- `jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-probe-oracle-1/result.json`：eval 均值 1.0，
  0 个错误 trial；trial `cuagui-leafwiki-001__hPobdpf` 四步 reward `1/1/1/1`，无异常。
- `jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-probe-oracle-2/result.json`：eval 均值 1.0，
  0 个错误 trial；trial `cuagui-leafwiki-001__z3JQfYU` 四步 reward `1/1/1/1`，无异常。
- `jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-probe-nop/result.json`：eval 均值 0.0，
  0 个错误 trial；trial `cuagui-leafwiki-001__bVq5jQe` 四步 reward `0/0/0/0`，无异常。

## 交接目录清理修复（2026-12-15/16）

操作员发现 step-start 钩子从未删除 `handover/`，因此 stage k 的 agent 可以读取 stage k-1 结束时
导出的用户数据，违背“用户状态只存在于应用中”的规则。修复与验证如下（镜像
`cuagui-leafwiki-001:p6`，详细记录见 `STATUS.md` 的 `## Handover fix` 与
`authoring/evidence/handover-fix/`）：

- **修复**：`environment/cua-base/step-helper.sh` 在每步开始执行
  `rm -rf /home/desktop/workspace/handover`，并写入 `/var/lib/cua/step-start` 与
  `step-start-iso`（与 `cuagui-zerobyte-001` 的钩子一致）。`collect-handover.sh` 仍在每步结束时
  从运行中的实例重新导出 `handover/`；验证器不读取 `step-start*`（grep 0 处）。
- **审计**：所有 stage k 的检查只通过 `harness.handover()` 读本阶段导出；各 `solution/after.sh`
  不读取上一步的 handover，也没有 oracle 依赖旧导出。`harness.py` 复制提交时排除 `handover/`。
- **ACCESS.md**：该文件没有关于 handover 的段落，本次无需修改。
- **新增 mutant**：`mutant:stale-handover` 在每个阶段把上一阶段的导出覆盖到本阶段导出之上，
  四个阶段均为 reward 0、G=0（S2 同时 F/D/O=0，S3 同时 F/O=0），证明陈旧导出无法通过。
- **`go test` 抖动**：上游 `TestWiki_MovePage_ReindexesRelativeLinks` 的临时目录清理竞态会让
  正确提交偶发 R 失败，`Server.go_test` 改为 4 次尝试（间隔 2 秒）；确定性失败仍然失败
  （S4 `store-no-save`、`no-trim` 两遍都 R=0）。见 `authoring/evidence/handover-fix/go-test-flake.md`。
- **验证**：四张对照表在 p6 上各跑两遍，逐行相同：S1 16/16、S2 19/19、S3 18/18、S4 17/17；
  oracle 1、nop 0、既有 mutant 仍按目标维度失败、legit/delivery 仍为 1。
- **Harbor**：`cuagui-leafwiki-001-hf-oracle-1` 与 `-hf-oracle-2` 的 eval 均值 1.0、四步
  `1/1/1/1`；`cuagui-leafwiki-001-hf-nop` 均值 0.0、四步 `0/0/0/0`；均 0 个错误 trial。

## Codex 探针复核（codex-2）

探针任务路径：`/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-codex-2/cuagui-leafwiki-001__RVAH4xX`，
四个阶段 reward 为 1/0/0/0（任务行 `final=0 steps=1,0,0,0 exc=-`，无超时、无 relay 错误、
无空 transcript，四步都写出了完整 `verifier/report.json`）。失败检查共 15 项（S2 4、S3 5、
S4 6），分类结果是 **0 项真实失败 (a)**、**7 项验证器假阴性 (b)**、**8 项级联 (c)**。逐项证据
见 `STATUS.md` 的 `## Probe review (codex-2)` 表与 `authoring/evidence/probe2/classification.md`。

| 检查 | 阶段 | 类别 | 证据摘要 |
| --- | --- | --- | --- |
| `ui-admin-metadata-save` | S2/S3/S4 | (b) | 消息 "the page has no usable page metadata form"。Codex 确实渲染了表单，旧检查因两点拒绝：(1) 它用隐式标签 `<label>Owner <Input/></label>`（`PageDetails.tsx:49–110`，标签在 55/68/84），旧定位器只接受不含子元素的标签；(2) 夹具填写 owner `compliance-owner`，而 QA 明确 “The owner is the person's wiki account — a username or a display name, in any case.”（`render_s2.py:254`），Codex 按 wiki 账号校验（`update_page_metadata.go` 的 `w.GetUsers()`，否则 400 `validation_error`），保存从未发生。用旧检查重放 Codex 的 S2 产物复现同样四项失败（`authoring/replay/s2-before-fix/report.json`，reward 0），换用新检查后同一产物 reward 1、`failed=[]`（`authoring/replay/s2-after-fix2/report.json`）。 |
| `ui-editor-metadata-save` | S2/S3/S4 | (b) | 同一消息、同一精确叶标签定位器；编辑者通过同一隐式标签表单保存（`authoring/replay/s3-after-fix/report.json`：reward 1、`failed=[]`）。 |
| `metadata-write-permissions-on` | S3/S4 | (c) | “skipped: prerequisite failed”，前置是 `ui-admin-metadata-save` 捕获的保存请求。 |
| `metadata-write-permissions-off` | S3/S4 | (c) | 同一前置（先有 on 状态保存再以 viewer 读回）。 |
| `metadata-write-permissions` | S2 | (c) | 同一前置。 |
| `ui-admin-metadata-preserves-header` | S2/S3/S4 | (c) | “skipped: prerequisite failed”，需要管理员保存成功。 |
| `ui-branding-upload` | S4 | (b) | 消息 "the 'Upload Image' button did not open a file chooser"（10 秒超时）。QA 只点名按钮，不规定控件形式（`render_s4.py:154`）。Codex 在每个资产一个 `<form onSubmit>` 中渲染可见的原生 `<Input id={kind} type="file" name="file" required>` 加提交按钮（`BrandingSettings.tsx:39–106`），点击不会弹出选择器事件。这是合同允许的多种实现之一。 |

修复（只改 (b)，不动 (a)，不放宽任何 mutant）：

- **页面元数据表单**（S2/S3/S4 `checks_ui.py`）：标签可见性与打开逻辑接受隐式 `<label>`——文本
  与题面完全一致且内含 input/textarea/select；三个声明标签与至少两个可见可用输入仍须同域。
  `_fill` 依次用 `data-testid`、`get_by_label(label, exact=True)`、标签后跟输入解析，且在每次
  填写前重新解析（标签内受控 `<textarea>` 会改写标签文本）。
- **owner 夹具**：管理员保存写入 "Priya"，编辑者保存写入检查创建的探针账号用户名；
  `_wait_fields` 与头部比较按 casefold 处理，对应 QA 的 “a username or a display name, in any
  case”。该规则原本就在 QA 备注中，未新增说明，也未放宽合同。
- **品牌上传**（S4 `checks_ui.py`）：`ui_branding_upload` 先在声明按钮所在表单（或最近的含文件
  输入的祖先）中找可见可用的原生文件输入，其 id/name/aria-label/标签上下文命名该资产或为唯一
  文件输入时直接设置文件、等待并点击声明按钮作为提交回退；愿意弹出选择器的设计仍走
  `expect_file_chooser`。`GET /api/branding`、实际字节与 SHA-256 断言不变。
- **只改测试**：镜像不变（`cuagui-leafwiki-001:p6`，
  `sha256:b2cdd82843810f8d89b0cfbaed97a33a46bd70c7a35dddd85e766beede9a9353`），step 测试在验证时
  才复制进 `/tests`。

新增合法候选（按 Codex 设计建模，均须通过）：S2/S3/S4 `legit:codex-implicit-label`、
S2/S3/S4 `legit:codex-owner-account`、S4 `legit:codex-native-file-input`。

验证（镜像 p6，测试来自本树，2026-12-16）：四张对照表各跑两遍，每项候选一个新容器；每阶段
oracle 1、nop 0，每个 mutant 两遍都在目标维度失败且失败检查列表相同，所有 legit/delivery 为 1。
日志在 `authoring/evidence/probe2/`。

| 阶段 | 候选数 | 第一遍日志 | 第二遍日志 |
| --- | --- | --- | --- |
| S1 | 16 | `run1/s1-retry.log` | `run2/s1.log` |
| S2 | 21 | `run1/s2.log` | `run2/s2.log` |
| S3 | 20 | `run1/s3.log` | `run2/s3.log` |
| S4 | 20（9 + 11） | `run1/s4a.log`、`run1/s4b.log` | `run2/s4a.log`、`run2/s4b.log` |

Harbor 结果来自已完成的作业（三个作业均 exit 0，任何 `trial.log` 中都没有
`exited with code`）：

- `jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-pr2-oracle-1/result.json`：eval 均值 1.0，
  0 个错误 trial；trial `cuagui-leafwiki-001__NvSmDAZ` 四步 reward `1/1/1/1`。
- `jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-pr2-oracle-2/result.json`：eval 均值 1.0，
  0 个错误 trial；trial `cuagui-leafwiki-001__V9778yz` 四步 reward `1/1/1/1`。
- `jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-pr2-nop/result.json`：eval 均值 0.0，
  0 个错误 trial；trial `cuagui-leafwiki-001__QYoNaTq` 四步 reward `0/0/0/0`。

主机门槛插曲：两遍对照表都曾被旧的“最多 8 个容器 / `/` 至少 6 GiB”门槛中断，用
`authoring/evidence/probe2/resume.py` 与 `finish-tables.sh` 续跑后，又按 2026-12-16 的新主机
规则替换了门槛（见 `STATUS.md` 的 `## Host rule update (2026-12-16)`）。S1 第一遍日志有
三行重复（`mutant:stale-handover`、`legit:route-readonly`、`legit:ignore-role`），来自续跑
助手对无前缀 S1 名称折叠 `:` 的 bug；重复行的值与原始行一致，没有缺失行。

## 说明

- 交付值只出现在工单图片中（经过被否定的早期选项之后），工单正文与 QA 备注不泄露答案。
- 下载目录中混有干扰文件，验证器按内容令牌与 SHA-256 校验最终资产。
- 所有缓存与构建均位于 `/data` 下；镜像与容器按任务 ID 命名，不做 prune。
