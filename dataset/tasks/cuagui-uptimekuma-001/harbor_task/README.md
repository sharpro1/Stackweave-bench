# cuagui-uptimekuma-001 — Uptime Kuma 多阶段 GUI 任务

本任务基于真实开源项目 [louislam/uptime-kuma](https://github.com/louislam/uptime-kuma)（MIT 许可，
基线 `531748df`，版本 2.1.0-beta.0，2026-01-03），在一个持续演进的 Node + Vue 3 + SQLite 应用上
连续完成三个阶段的需求。评测采用 Harbor 多步骤任务（`multi_step_reward_strategy = "final"`），
三个阶段全部通过才得 1 分。

## 阶段

| 阶段 | 目录 | 需求（来自工单） |
| --- | --- | --- |
| S1 `s1` | `steps/s1` | 状态页分析设置从"只有 Google 标签"扩展为多厂商（Umami、Plausible、Matomo、自定义脚本 URL）；四张状态页各自的配置与展示都不变，空配置页不得发出请求 |
| S2 `s2` | `steps/s2` | 新增 Rybbit 厂商；`None` 可选并且所有选项都能保存；修正 SQLite CHECK 约束与表单把翻译标签当值发出去的缺陷；Bluefin Internal 与公开页迁到 Rybbit，Bluefin Labs 无分析，Bluefin Staging 不动 |
| S3 `s3` | `s3` | 每张状态页的访客分析同意：脚本在接受前保持惰性；接受后加载、拒绝后不加载且记住选择；页脚"Cookie preferences"可重新打开横幅；Staging 页不参与同意机制 |

每个阶段都有 `steps/<stage>/`：`instruction.md`（工位说明）、`solution/`（参考实现与 GUI 交付
脚本）、`tests/`（该阶段验证器入口）。工单是 1280×800 的图片（由 `environment/ticket-src/` 渲染），
S2/S3 的工单包含用户截图与 QA 说明。

## 运行方式

- 环境镜像由 `environment/Dockerfile` 构建；前端构建、Node 依赖、Chromium、Playwright 与工位
  （Xvfb 1280×800、fluxbox、GUI 网关、`gui.py`、`appctl`、工位用户 desktop/gui/ref/app）都在镜像内。
- `task.toml` 定义三个 `[[steps]]`（`s1`、`s2`、`s3`），每步健康检查
  `/opt/cua/step-start.sh <阶段>`，收集钩子 `cua_trajectory.py stop` + `collect-handover.py`。
- 验证器在独立环境中运行：从 `/home/desktop/workspace` 取回 `handover/`，在私有副本上
  `npm run build`、用种子数据库启动真实服务器，再以种子用户登录、用真实浏览器检查
  F/R/D/O/U/G/H 七个维度。
- 参考解：`steps/<stage>/solution/solve.sh` 以 `desktop` 用户覆盖源码、`appctl restart` 重建并
  重启，`after.sh` 再通过 `gui.py` 在真实桌面里完成本阶段的设置交付。

## 目录

```
environment/     镜像定义、工位基座（cua-base）、种子脚本、工单源、浏览器策略、离线 R 门禁文件
steps/<stage>/   instruction.md、solution/（solve.sh、after.sh、files/）、tests/（该阶段验证器）
authoring/       设计文档（DESIGN/FAIRNESS/P0_GATE）、链与对照实验、验证器源码、证据
task.toml        Harbor 任务定义
task_spec.json   任务规格（来源、阶段提交、适配说明）
STATUS.md        逐阶段记录、决策与 Phase gate（英文）
```

## 本地验证

- 链检查：每个阶段 tag 离线构建、通过上游测试，并在上一阶段的线上数据库上运行迁移
  （`authoring/` 记录构建时间与测试数）。
- 对照表：每阶段 oracle、全局 nop、上一阶段 nop、≥5 个源码突变（每个声明目标维度并在该维度
  失败），以及每个 how-check 的至少两个合法替代（不同代码结构 / 不同手势路径 / 重复保存）。
  how-check 的替代还包含两种不同的 UI 呈现（单选组、组合框）和两种不同的页脚入口（按钮、
  链接角色 span）。
- Harbor：`harbor run -p . -a oracle` 两次、`-a nop` 一次，逐步检查 reward。

## 评分

七个维度全部通过时 `reward = 1`：F（新行为）、R（基线回归）、D（种子数据保持与迁移）、
O（构建/启动/升级/重启）、U（权限与可见性）、G（GUI 交付证据）、H（防绕过审计）。
每个阶段的具体检查见 `authoring/verifier/plan.py`；最终校准与 Harbor 结果汇总在
`authoring/FINAL_DONE` 与 `STATUS.md`。

## 隔离与限制

- 隔离按机制 1：应用属于 `app`（10004），工位用户 `desktop`（10001）无权读取应用数据目录；
  GUI 由 `gui`（10002）持有 X；工单由 `ref`（10003）持有，`desktop` 不可读。
- 浏览器策略禁用 DevTools 与 `javascript:`；Chromium 750 root:gui，`desktop` 不可执行。
- 构建与测试完全离线：`node_modules` 预装在 `/opt/uptime-kuma/node_modules`，验证器构建时离线
  链接，不访问网络；浏览器检查只访问 `127.0.0.1`。
- 交付值（Umami/Rybbit 的 URL 与站点 id）只出现在验证器的 `values.json` 与工单截图中，不在
  workspace 中硬编码；源码审计检查这一点。
