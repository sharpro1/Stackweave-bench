# cuagui-ketcher-001：Ketcher 化学编辑器强 GUI 四阶段题

同一台桌面、同一个浏览器会话里连续到达的四张工单，构成一个持续演进的任务。上游是
[epam/ketcher](https://github.com/epam/ketcher)（Apache-2.0）：一个 TypeScript 单仓库，
浏览器里的独立编辑器；用户数据是浏览器 profile 里的 `localStorage` 和 Downloads 里的
结构文件，没有账号、没有应用服务器。评测采用 Harbor 多步骤任务
（`multi_step_reward_strategy = "final"`），四个阶段都通过才拿到最终奖励。

## 概况

| 项 | 内容 |
| --- | --- |
| 上游 | [epam/ketcher](https://github.com/epam/ketcher)，Apache-2.0 |
| 初始状态 | `adda61402bacaee38d34760a10bf4cfdb47aa85e`（2026-12-01），`git archive` 导出，一个提交，没有历史 |
| 参考解 | 上游 #12964、#12187、#13000、#12994（按链顺序移植到 S0 上） |
| 技术栈 | Node 24.24.0、TypeScript、React、Vite、Indigo WASM 1.50.0-rc.2（随包）、serve 14.2.8、Chromium |
| 种子数据 | Priya Raman 的编辑器实例：monomer library 有 3 条更新（2 个改过的默认单体 + 1 个自建单体）、1 个用户模板、1 个自定义 RNA 预设；Downloads 有 7 个结构文件（三阶段的输入文件、它们的旧副本和一份预览） |
| 资源 | 6 CPU、10240 MB 内存、20480 MB 存储；镜像构建 5400 秒；智能体每步 5400 秒；验收每步 2400 秒 |
| 账户 | 没有登录。浏览器 profile 就是用户的会话；用户来源固定为 `127.0.0.1:4002`，localStorage 按 origin 区分 |

## 阶段

| 阶段 | 工单 | 上游 PR | 要求 | 只能在 GUI 里完成的交付 |
| --- | --- | --- | --- | --- |
| `s1-revert-monomer` | K-2184，4 页 | #12964 | 把被改过的默认单体恢复成出厂版本：该单体的存储更新消失，其他更新和自建单体保留，用户的 RNA 预设重新引用出厂单体，刷新后不再回放被删的修改 | 在 monomer library 里对被圈出的单体执行 revert，并确认对话框 |
| `s2-remove-grouping` | K-2191，5 页 | #12187 | 对折叠的单体执行 Remove Grouping 后，离开的原子保留化学元素（O），`rglabel` 被清空，其余原子/键不变；另存 KET 和 MOL，重新打开图不变 | 打开 Downloads 里的 KET，选中折叠单体，Remove Grouping，另存 KET 与 MOL |
| `s3-rgroup-labels` | K-2202，6 页 | #13000 | macromolecules 模式显示 R1/R2 标签与连接点标记，位置正确；molecules 模式不受影响；保存的 KET/MOL 保留标签与连接点，重新打开仍可见 | 打开 R-group KET，切到 macromolecules 模式，保存 KET 与 MOL |
| `s4`（阶段 `s4-faithful-reopen`） | K-2210，6 页 | #12994 | 重新打开 fragment 形式的 KET：嵌套在 fragment 里的 `rg-label` 原子保留 `rglabel`，连接点恰好挂一次（上游读取器在两条路径里重复添加）——用户只看到“文件打开是错的”，真正有两处原因 | 打开 `archive-assay-r2.ket`，确认嵌套标签是 “R2”、连接点恰好 2 个，保存 |

每张工单都是 1280×800 的截图，共 21 页，由 `authoring/tickets/render/render.py` 渲染：
正文 16–25 px、最小 15 px；单体名、文件内容等值只出现在图片里，工单文字不提。S3 的工单
线先允许“连接点标记可以等”，随后用带时间戳的更正要求每个存储的连接点都画出自己的标记，
以更正为准；S4 在 Priya 看到 S3 的结果后再次重述契约，以最后一条消息为准。

## 角色与数据

- `desktop`（智能体）：拥有 `/home/desktop/workspace`（Ketcher 单仓库）和终端，只能通过
  `python3 /opt/cua/gui.py` 截图、点击、输入；看不到 `/home/gui`、`/srv/ketcher` 和工单。
- `app`：运行 `serve`，把构建产物发布到 `/srv/ketcher`，在 `127.0.0.1:4002` 提供静态编辑器；
  没有 API，也没有自己的数据。`appctl restart` 负责构建、发布、重启。
- `gui`：拥有 Chromium profile（`localStorage`）和 `/home/gui/Downloads`。
- `ref`：拥有工单图片；智能体只能通过桌面的 “Support ticket” 窗口看。

持久化的三条真实路径：`localStorage.ketcher_editor_saved_settings.monomerLibraryUpdates`
（单体更新列表）、`ketcher-tmpls` / `ketcher_custom_presets`（模板与预设，存引用）、
Downloads 里的 KET / MOL V3000 文件。每个阶段的检查都直接读这些持久化状态（收集到的
profile 或保存的文件），不只看 DOM。

## 评分

七个维度全部通过时 `reward = 1`：F（新行为）、R（S0 回归，四套工作区的原有单测）、
D（持久化数据保持）、O（构建、启动、重启）、U（权限、可见性、无 DevTools）、
G（GUI 交付证据：`gui-actions.jsonl` 中的真实操作序列 + 收集到的状态在时间窗内）、
H（防绕过审计：源码与原始夹具中不得出现工单里的值，检查原始 S0 夹具、内容令牌、
Chromium History 下载来源和活动时间窗）。每个阶段在 `tests/plan.py` 中列出具名检查，
`tests/verify.py` 在独立环境里用 Playwright 驱动真实鼠标键盘并读取收集到的状态。

## 对照实验

每个阶段在 `authoring/controls` 下各跑一组：oracle、全局 nop、上一阶段 nop、5 个
mutant、以及每个 how-check 至少 2 个合法替代（其中一个先做错再改对）。S1 的合法替代
先用 Cancel 关掉确认框、再点背景，然后重做手势并确认；S3 的合法替代是一个约 54 行的
最小实现（3 个文件），用来证明验收范围公平可达。所有对照都在最终镜像上运行；
`authoring/controls/calibrate.sh`（lane 1）和 `/data/cuasw/cache/probe/calibrate-l2.sh`
（lane 2）使用互不相同的阶段/变体名。逐项结果和 Phase gate 见 `STATUS.md`。

## 运行方式

- 环境镜像由 `environment/Dockerfile` 构建：Node 24.24.0、依赖、standalone 构建、
  Chromium、Playwright 验证器环境、种子 profile 与 Downloads、工单图片、审计用 S0 快照。
- `task.toml` 定义四个 `[[steps]]`，每步有健康检查（`/opt/cua/step-start.sh <阶段名>`）
  和收集钩子（`cua_trajectory.py stop` + `collect-handover.sh`）。
- 验证器在独立环境中运行：恢复 handover，用真实的 Chromium profile 副本驱动应用；
  O/D/H 另起一份原始 S0 夹具。

## 目录

```
environment/        镜像定义、工作区、种子 profile/Downloads、工单图片、收集与审计脚本
steps/<stage>/      instruction.md、solution/（参考实现 + after.sh GUI 交付）、tests/（验证器）
authoring/          DESIGN.md、FAIRNESS.md、task_spec.json、工单渲染器、对照实验与结果
task.toml           Harbor 任务定义（四个 [[steps]]）
STATUS.md           逐阶段记录与 Phase gate
```

## 本地验证

- `authoring/controls/calibrate.sh <stage> <variant> [soldir]`：lane 1，默认在最终镜像
  `cuagui-ketcher-001:final` 上跑一个对照用例（`CAL_IMAGE` 可覆盖），结果写入
  `authoring/controls/results/<stage>/<variant>/`。
- `/data/cuasw/cache/probe/calibrate-l2.sh <stage> <variant> [soldir]`：lane 2，跑在
  `:final` 镜像上，日志 `calibrate-l2.log`。
- `authoring/controls/legibility.sh`：在 1280×800 截图里检查 21 页工单的字号。
- Harbor：`/root/.local/bin/harbor run -p . -a oracle|nop --job-name <名字> -n 1`。
