# cuagui-homebox-002 — Homebox 家庭库存的强 GUI 三阶段任务（加固版）

本任务把真实开源项目 [Homebox](https://github.com/sysadminsmedia/homebox)（Go 后端 + 内嵌 Nuxt 前端的单二进制
家庭库存应用）包装成一台“只有图形界面可用”的桌面：agent 以 `desktop` 用户登录，只能通过
`python3 /opt/cua/gui.py`（截图、鼠标、键盘）看到并操作桌面，同时在 `/home/desktop/workspace` 里修改源码，
用 `appctl restart` 重新构建并启动应用。客户请求只以“支持工单”窗口中的页面图片出现，agent 必须自己翻页、
读图并把需求落到前后端代码和真实 GUI 操作上。

任务沿上游 Homebox 的三个改动（标签树 #1327/#1392、分数数量 #1372、外链附件 #1481）设计为三个连续阶段，
每个阶段都在前一阶段已交付的代码和数据库上继续，Harbor 按阶段依次运行、逐步验收。`-002` 在 `-001` 的
链上加固：每个阶段新增一组真实产品行为、一组新的验收检查、变体和独立实现候选，详见
`authoring/HARDENING.md`。

## 目录

- `task.toml`：Harbor 任务定义（3 个步骤、健康检查、收集钩子、超时和资源）。
- `task_spec.json`：任务规格（来源提交、阶段需求、R 门禁文件清单、预算等最终版本）。
- `environment/`：镜像构建上下文（桌面、GUI 网关、Homebox 依赖与 S0 种子库、工单页面、收集钩子）。
- `steps/<stage>/`：每个阶段的 `instruction.md`（agent 可见指令）、`solution/`（参考解与脚本化交付）、
  `tests/`（隐藏验收器，含浏览器检查）。
- `authoring/`：设计、加固设计、公平性说明、工单渲染脚本与证据。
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
| S1 | 标签树 | 9 条父子边、5 个图标、重复标签合并、分隔标签、标签页与深度/循环/清空操作、按祖先过滤、物品页祖先展示；**加固**：树中每个标签显示“本标签及所有子标签下的非归档物品数”，标签页顶部显示同一总数，且与页面列出的条目一致 |
| S2 | 分数数量 | 所有数量支持小数、Pantry 合计精确为 38.50、负数拒绝、零接受、CSV 小数导入导出（含 `spice-rack.csv` 的内容令牌）；**加固**：在集合表中勾选多行，一次把数量设为 `2.5`，只写数量、不动地点/标签/描述，表格无需刷新即显示新值 |
| S3 | 外链手册与保修 | 通过物品页表单添加 3 条外链（精确 URL、标题、Kind）、非法 scheme/userinfo 拒绝、302 精确跳转、新标签打开、不做任何网络抓取；并把 S1 的祖先标签改为单个全路径 chip `Tools › Power tools › Drills › Cordless`；**加固**：每行显示链接种类，可在物品页原地改正标题与种类（地址与 id 不变、无整页刷新）、链接永不存为 photo/thumbnail、跨条目 PUT 找不到、空标题回退为地址，复制条目保留链接、小数量与标签 |

每个阶段的需求、被撤回/更正的早期选项和验收契约放在工单的后续页；第 1 页只写目标、用户规则和交付请求，
并列出后续页。所有必须交付的值只出现在页面图片里（第 5 页是 QA 验收说明，不含值）。

## 验收维度

隐藏验收器对每个阶段给出 7 个维度，全部为 1 才 `reward=1`：

- **F**：本阶段的新功能。
- **R**：S0 契约与上游测试（`task_spec.json` 的 `R_S1/R_S2/R_S3` 文件清单，离线运行），以及此前阶段的
  行为不回退。
- **D**：交付数据（S3：三条链接、旧附件、S1/S2 数据仍在）。
- **O**：离线构建/启动、在 pristine S0 数据库上升级、重启后数据与链接仍精确。
- **U**：匿名、跨组、XSS 与桌面/文件系统边界。
- **G**：GUI 证据（网关动作日志与数据库 `updated_at` 的活动窗口、弹窗点击、Cancel 无副作用）。
- **H**：`handover/NOTES.md` 与 `manifest.json` 完整、无令牌/密码泄漏。

验收器与被测工作区分离：它把 agent 的源码复制到 `/opt/homebox/verify` 的依赖旁，用提交的 `run.sh` 离线构建，
在私有端口启动自己的服务器，使用收集钩子拿到的 `handover/data`（应用停止时复制的 SQLite 与附件），并用
Playwright Chromium 在真实页面上操作；同一次运行还会在 pristine S0 fixture 上启动同一二进制检查升级路径。

## 参考解与脚本化交付

每一步的参考解按 `solve.sh → restart → after.sh` 组织：`solve.sh` 把该阶段的文件覆盖进
`/home/desktop/workspace` 并调用 `appctl restart`；`after.sh` 等待应用就绪，再用 `gui.py` 以真实鼠标/键盘
完成该阶段的 GUI 操作，最后写 `handover/NOTES.md` 与 `handover/manifest.json`。参考解与 GUI 交付脚本只用于
证明任务可完成和生成验收基线，不随任务交给被测 agent。

加固阶段新增的行为同样由 `solve.sh` 落地；S2 的批量数量对话与 S3 的链接改正由新增的 F 检查驱动，不进入
脚本化交付的固定序列（原因见 `STATUS.md` 决策 3、4）。

## 运行

```sh
# 直接跑参考解（每个阶段 reward 应为 1）
harbor run -p /data/cuasw/tasks/cuagui-homebox-002 -a oracle \
  -o /data/cuasw/jobs/cuagui-homebox-002 --job-name <name> -n 1 -y

# 空操作基线（每个阶段 reward 应为 0）
harbor run -p /data/cuasw/tasks/cuagui-homebox-002 -a nop \
  -o /data/cuasw/jobs/cuagui-homebox-002 --job-name <name> -n 1 -y
```

Harbor 会自己构建 `environment/Dockerfile`。若需本地镜像：

```sh
docker build -t cuagui-homebox-002:final /data/cuasw/tasks/cuagui-homebox-002/environment
```

镜像较大（含 Go/pnpm 依赖、Chromium、桌面与应用），构建需要宿主机具备足够磁盘和内存；构建与运行均在离线
allowlist 网络（仅 localhost）下完成。

## 约束

- agent 只能通过 `gui.py` 看屏幕，不能用其他方式读取工单窗口；不得读 `/tests`、`/solution`、`/logs/verifier`。
- 所有交付必须通过 UI 完成，数据库里被改动的行必须能对应到网关日志中的真实输入与点击。
- 工作区不能新增依赖，`run.sh` 必须离线完成 SPA 构建和 Go 构建。
- `Downloads/` 里的干扰 CSV 与 `spice-rack.csv` 列相同但令牌无效；真实令牌只出现在工单图片和任务提供的
  文件中，不会出现在种子数据库或任何可提前读取的位置。

## 加固与验证

D1–D5 的目标、每阶段的第二原因、D4 现场事实、D3 跨阶段耦合与 H3 修订、工单改动、检查、变体与候选，见
`authoring/HARDENING.md` 与 `authoring/HD_GATE.md`；每个检查的公平性与合法替代见 `authoring/FAIRNESS.md`。

本地控制矩阵（每阶段 oracle=1、nop=0、变体只挂预期检查、独立实现候选通过）与两次完整控制表的结果记录在
`STATUS.md` 的 `## Phase gate` 与 `authoring/FINAL_DONE`。
