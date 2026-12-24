# cuagui-superproductivity-001 — Super Productivity 多阶段 GUI 任务

本任务基于真实开源项目 [super-productivity/super-productivity](https://github.com/super-productivity/super-productivity)（MIT 许可），
在一个本地运行的 Angular 单页应用（IndexedDB + localStorage 持久化）上连续完成四个阶段的需求。
评测采用 Harbor 多步骤任务（`multi_step_reward_strategy = "final"`），只有四个阶段全部通过才算成功。
所有交付动作都通过可见浏览器窗口里的真实界面完成（工单截图 + `gui.py` 动作日志 + 应用导出状态作为证据）。

## 阶段

| 阶段 | 目录 | 需求 | 参考实现来源 |
| --- | --- | --- | --- |
| S1 | `steps/s1` | 侧边栏“Views”列表与 `/boards/:boardId` 路由；List/Board 视图与规则引擎（包含/排除标签、完成/计划/积压、截止日期、估时/耗时、优先级、无标签、仅父任务）；标签式视图编辑器；Save as view；旧视图迁移与未知 id/值保留 | #11349 |
| S2 | `steps/s2` | 从项目/标签列表保存视图时保留已完成任务（Today 仍为未完成）；视图标题栏的筛选按钮打开唯一编辑器并移除列表内规则菜单（普通列表 customizer 保留）；`PANEL_SHOWN_LIMIT=100` 与 `Show all (N)`；编辑视图保留手动顺序 `taskIds`；拖拽排序持久化 | #11392 #11395 #11400 #11415 #11418 |
| S3 | `steps/s3` | 视图内添加任务栏预填芯片（项目、包含标签、计划日）并可移除，移除后显示 “Hidden by this view” 与 “Add back”；创建任务只应用剩余规则并去重标签；已完成任务内联显示在同一分区、分区标题扁平并只计未完成数；底部导航固定视图仅设备本地 | #11426 |
| S4 | `steps/s4` | 视图编辑器改为规则芯片 + 添加规则菜单（分组、已设置禁用 “Already set”、冲突 “Conflicts with …”）；标签匹配模式（包含默认 AND、排除默认 OR）与 “Other (kept)” 未知值保留；Today 虚拟标签不出现在标签菜单；内联标题编辑与空标题校验 “This field is required”；每行列数步进器 | #11428 |

每个阶段都有：`instruction.md`（代理任务说明）、`solution/`（参考实现、`solve.sh`、`after.sh` GUI 交付脚本）、
`tests/`（独立验证器）、`environment/tickets/<阶段>/` 中的 1280×800 工单页面（参考实现使用的值只出现在图片里，
文字 QA 页只给出技术契约）。

## 运行方式

- 环境镜像由 `environment/Dockerfile` 构建：Debian bookworm 底座上的共享强 GUI 工位
  （desktop 10001 代理用户、gui 10002 X 会话与 Chromium 应用窗口、ref 10003 工单查看器、app 10004 构建/静态服务），
  Xvfb :101 1280×800、fluxbox、Chromium 锁定策略、Node 22 / npm / Codex CLI 0.175.0 位于 desktop 的 PATH，
  基础镜像自带 Claude Code。
- `task.toml` 定义四个 `[[steps]]`（s1..s4），每步有健康检查（`sh /opt/cua/step-start.sh s1..s4`，
  该步骤开始时清理上一步 `handover/` 并记录步骤起点）和收集钩子
  （`cua_trajectory.py stop` + `collect-handover.py`，导出通过应用界面完成，复制浏览器 profile、
  下载记录、GUI 动作日志与源码审计日志到 `/home/desktop/workspace/handover`）。
- 验证器在独立容器中运行（`[verifier] environment_mode = "separate"`）：解包代理工作区 artifact（不含
  `node_modules/.git/dist`），挂载到固定路径并以 12345:12345 拥有；测试使用 `/opt/verifier/bin/python`
  与容器内固定的 `/opt/super-productivity/node_modules`，在无外网环境内离线构建、跑 Karma 回归与 Playwright 行为检查。
- 应用本身没有后端 API：`app` 用户只静态提供构建产物 `/srv/app/dist`（`appctl restart` 从工作区离线重建并发布）。
  持久化是 gui 用户 Chromium profile 内的 IndexedDB `SUP_OPS` 等与 localStorage `SUP_*`。

## 目录

```
environment/        镜像 Dockerfile、cua-base 工位脚本、种子（161 个任务，固定锚点）、工单渲染源码与图片、源码审计与静态服务器
steps/<stage>/      instruction.md、solution/（参考实现 + GUI 交付）、tests/（验证器 test.sh / verify.py / sp_verify.py）
tests/              跨阶段静态检查、对照实验配方与校准脚本
authoring/          设计文档（DESIGN.md）、契约（FAIRNESS.md）、时钟（CLOCK.md）、对照结果、最终汇总（FINAL_DONE）
task.toml           Harbor 任务定义
task_spec.json      任务规格
STATUS.md           逐阶段记录、决策与 Phase gate
```

## 评分

七个维度每个阶段都通过时 `reward = 1`（部分运行仅按已运行维度计算，完整运行要求全部为 1）：

- **F（新行为）**：隐藏行为检查（Playwright + 导出状态），按角色与可访问名称操作，不依赖生成的 id。
- **R（S0 回归）**：从 S0 基线恢复原始 spec 文件（988 个不变 + 尚未被替代的；S1 992 / S2 991 / S3 988 / S4 988）
  后离线运行 `ng test`（验证器仅在临时副本的 `src/karma.conf.js` 中固定 `jasmine: { random: false }` 以获得确定的 spec 顺序）；只排除已知环境相关的 Caldav 单测失败，需执行总数与成功数均 ≥17,000。最终镜像实测（1 个已知失败 + 2 个跳过）：S1 执行 18,658/18,660（成功 18,657）、S2 18,640/18,642（18,639）、S3·S4 18,522/18,524（18,521）。
- **D（数据保持/幂等）**：从 handover 状态与种子出发，两次打开应用导出应一致；打开并保存目标视图后状态不变。
- **O（构建/升级/重启）**：在独立构建目录离线执行 `build:packages && buildFrontend:prodWeb`，启动静态服务，
  用 handover profile 与原始 S0 profile 启动应用均无未捕获错误，重启后仍能启动。
- **U（权限与隔离）**：镜像与运行时用户/路径权限、Chromium 策略、静态服务拒绝写请求等。
- **H（源码审计/防绕过）**：对比工作区与 `/opt/cua-audit/s0`，只允许 `src/` 内源码改动，禁止改测试/构建配置、
  硬编码交付值（扫描 `values.json` 令牌）、伪装下载/动作，source-audit 中无受保护路径改动。
- **G（GUI 交付）**：handover 新鲜度、GUI 动作日志、Chromium History 下载行、Downloads 导出文件与状态一致性，
  以及实时导出等于 handover 状态。

## 本地验证

- 对照实验（在镜像内以独立容器运行，宿主重活通过 `/data/cuasw/cache/heavy-build.lock` 串行）：
  - `python3 tests/controls/calibrate.py oracle --image <image> --out authoring/results/run1/oracle`
    —— 四阶段参考链：应用 solution、`after.sh` GUI 交付、收集 handover、独立验证器完整运行。
  - `python3 tests/controls/controls.py mutants|axis_g|axis_h|prevnop|globalnop|legit ...`
    —— 每阶段 ≥5 个变异体（F/R/D/O/H）、G/H 轴绕过、上一步 nop、全局 nop、两套合法替代实现。
  - `python3 tests/controls/controls.py summary --out authoring/results/run1` —— 汇总对照结果。
- 静态检查（需镜像内 Pillow，或 `/opt/verifier/bin/python`）：
  `tests/controls/check_page1.py`、`check_legibility.py`、`check_qa_no_values.py`、`contract_quotes.py`。
- `recipes.py --check` 校验变异/绕过/替代配方均可解析到对应阶段基线。
- Harbor：`harbor run -p . -a oracle|nop --job-name <名字> -n 1 -o /data/cuasw/jobs/cuagui-superproductivity-001/...`
  （先 `harbor_like_verify.sh`，每次运行后检查 `trial.log` 的 `exited with code`）。

## 对抗与对照证据

- 交付状态只能通过 GUI 产生：step-start 删除旧 `handover/`；G 检查要求动作日志中有本步骤的鼠标/键盘动作、
  Downloads 中的导出文件带有本步骤的修改时间并在 Chromium History 中有对应的 `blob:http://127.0.0.1:8080/` 或
  `http://127.0.0.1:8080/` 下载行，实时导出等于 handover 状态。
- 绕过变异体每阶段覆盖：(a) 直接写应用 profile/IndexedDB；(b) 调用应用 HTTP/CLI（静态服务无写接口）；
  (c) 复制上一步 handover 或提供的文件；(d) 删除/修改测试文件；(e) 在源码中硬编码交付值；均为 0 分。
- F 探针使用变更过的种子（不同标题/ID/标签）并在 pristine S0 夹具上启动，确保不是识别固定值。
- 固定时钟：种子、工单、验证器与交付脚本不依赖运行当天日期；运行时剩余时钟用途记录在 `authoring/CLOCK.md`。

## 结果

最终校准结果、两次完整对照运行、Harbor oracle×2 / nop、最终无缓存重建镜像的 Fresh-build Oracle、
GUI 交付时间与占比、镜像大小、范围测量以及所有偏差与已知风险见 `authoring/FINAL_DONE` 与 `authoring/STATUS.md`。

已完成的 Harbor 运行（均为最终镜像，奖励取自各任务 `result.json`）：

- 缓存镜像 oracle：`cuagui-superproductivity-001-p3-oracle-cached-r3`，四阶段奖励 1/1/1/1。
- 无缓存重建镜像 oracle：`cuagui-superproductivity-001-p3-fresh-oracle`，奖励 1/1/1/1（与缓存运行一致）。
- nop：`cuagui-superproductivity-001-p3-nop`，奖励 0/0/0/0。

最终无缓存镜像 `cuagui-superproductivity-001:final` 大小 8,718,336,274 字节，构建 978 秒；桌面用户 PATH 上 `node`/`npm`/`codex` 均可用（`/usr/local/bin/{node,npm,codex}`，codex-cli 0.175.0）。
