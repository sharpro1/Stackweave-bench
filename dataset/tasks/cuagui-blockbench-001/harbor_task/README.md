# cuagui-blockbench-001 — Blockbench 多阶段 GUI 任务

本任务基于真实开源项目 [JannisX11/blockbench](https://github.com/JannisX11/blockbench)（GPL-3.0-or-later 许可），
在持续演进的 Blockbench Web 编辑器（Vue + Three.js + 格式引擎）上连续完成三个阶段的需求。
评测采用 Harbor 多步骤任务（`multi_step_reward_strategy = "final"`），三个阶段全部通过
才得到 `reward = 1`。

用户是 `gui`，其浏览器与文本编辑器构成工作台；桌面用户 `desktop` 在
`/home/desktop/workspace` 中修改 Blockbench 源码，并只能通过 root 属主的 supervisor
`appctl` 重建与重启应用（构建产物在 `/var/lib/blockbench/build`，以 `app` 用户运行，
`serve.py` 监听 `127.0.0.1:4096`）。验证器在独立环境里自建实例（headless Chromium +
swiftshader，端口 4199），不读取提交方的 `DISPLAY`。

## 阶段

| 阶段 | 目录 | 需求 |
| --- | --- | --- |
| S1 `s1-collision-box` | `steps/s1-collision-box` | Tools 菜单新增生成器：从工程里当前选择的盒子里导出 Bedrock 方块的 collision 与 selection 组件（`minecraft:geometry`，`origin` 取 X 反向角点，`size = to - from`；单个整方块输出 `full cube`）；用户在浏览器中把两个组件与工程分别保存到 Downloads |
| S2 `s2-box-functions` | `steps/s2-box-functions` | 每个立方体可标记为 `collision`、`hitbox` 或两者；生成器按标记过滤（任一盒有标记时只导出对应类型的盒子，否则导出全部）；ELEMENT 面板提供 Function 控件；交付 revised 工程与两个组件 |
| S3 `s3-entity-boxes` | `steps/s3-entity-boxes` | 实体工程的 `minecraft:custom_hit_test`（宽度/高度/枢轴，单位为格）与块 selection 的并集（保留下来的盒子映射后取 union 再判 full cube）；交付修订后的块 selection、实体 collision 与 hitbox 三个组件 |

每个阶段都有：`instruction.md`（用户视角的工单文字）、`solution/`（源码补丁与 GUI 交付脚本）、
`tests/`（验证器）以及 `controls/`（合法替代实现、结构候选与反作弊绕过）。

## 运行方式

- 环境镜像由 `environment/Dockerfile` 构建：Blockbench 源码、Chromium、Xvfb、Mousepad、
  `gui.py`、`appctl.py`、工位种子与 `/opt/verifier` 的 Playwright 都在镜像内，并为
  `desktop` 提供 `node`、`npm` 与 Codex CLI（`@openai/codex@0.175.0`）。
- `task.toml` 定义三个 `[[steps]]`；每步健康检查调用 `/opt/cua/step-start.sh <阶段全名>`
  （同时清掉上一步导出的 `handover/`，阻止跨步读取用户数据），收集钩子运行
  `cua_trajectory.py stop` 与 `collect-handover.py`。
- 验证器契约：`tests/test.sh` 退出 0；`/opt/verifier/bin/python -I verify.py` 读取
  `BLOCKBENCH_SOURCE`（默认 `/home/desktop/workspace`）、`EVO_REPORT_DIR`（默认
  `/logs/verifier`）与 `BLOCKBENCH_VERIFIER_PORT`（4199），写出 `reward.json` 与
  `report.json`。验证器复制源码时排除 `node_modules/.git/dist/handover`。

## 评分

七个维度全部通过时 `reward = 1`，每个维度内部“全有或全无”，后续阶段累积检查前面阶段：

- **F**：本阶段新行为的数值/格式检查；
- **R**：S0 与前面阶段的回归；
- **D**：磁盘与数据保持（工作区、种子工程字节一致）；
- **O**：重启/重建后仍然成立；
- **U**：交付文件的属主、权限、sha256 与下载记录；
- **H**：防绕过审计（handover 完整性、mtime 窗口、历史行数、工作区哈希）；
- **G**：GUI 交付证据（浏览器历史中的下载行、本步的鼠标/键盘动作数）。

## Probe review（codex-1）与检查修复

Codex probe 1（`/data/cuasw/jobs/cuagui-blockbench-001/cuagui-blockbench-001-codex-1/`，
steps reward 1/0/0、final 0）四个失败点全部是验证器假阴性（`(b)`），另有一个 `(c)` 级联，
没有真实实现失败：
- `s2.f5`（S2，及 S3 `prior_s2.py` 中的级联副本）：旧检查硬编码参考实现的
  `[form_type='multi_select']`、`.tool`、`.contextMenu` DOM；现改为按用户可见的
  `Function` 标签与 `Collision`/`Hitbox` 选项在可见 element panel 中交互，支持直接复选、
  原生 disclosure、按钮打开 dialog、原生 select 等形态，仍严格断言保存并重开后的
  `function` 数组。
- `s3.f1`/`s3.f2`/`s3.f4`（S3）：旧 `open_generator` 只取 Tools 第一个未知项；现遍历 Tools
  非 S0 项并按工单 Type 契约（实体 `Hitbox`/`custom_hit_test`，块 `Selection Box`/`selection_box`）
  选择目标 dialog，错误入口干净关闭后继续，不依赖 Tools 顺序或唯一入口。
- GUI action log 检查（G/H/U）已用真实 probe log 复核：仅断言动作类型、`ok is True`、动作数
  下限与宽松时间窗，没有 typed/click-before-write 精确顺序限制，因此未改动。
- 只修 `(b)`，未改 instruction/ACCESS/ticket/QA note，未新增需求或提示，未放宽数值与
  provenance 断言；15 个 mutant 仍全部在目标 F 检查失败（`s2-mut-no-panel-control` 仍仅
  `s2.f5` 失败）。
- 新增 7 个结构不同的合法候选并纳入两遍控制面：S2 `legit_codex_inline_multi_select`、
  `legit_button_dialog`、`legit_disclosure_checkbox`、`legit_native_select`；S3
  `legit_codex_dual_generators`、`legit_generator_native_select`、`legit_generator_radio_dialog`，
  全部 reward 1。分类表与候选细节见 `STATUS.md` 的 `Probe review (codex-1)` 与 D29–D30。

## 目录

```
environment/        镜像定义、工位种子（boxlab 六个工程）、工单、serve.py 与 appctl
steps/<stage>/      instruction.md、solution/（after.sh + 源码补丁）、tests/、controls/（含 candidates/）
authoring/          设计文档、对照实验（mutants/alt/nop/candidates）、p4 校准与反作弊证据
tests/              跨阶段静态检查
task.toml           Harbor 任务定义
task_spec.json      任务规格
STATUS.md           逐阶段记录、probe 分类表与 Phase gate
```

## 本地验证（最终镜像 p4，全部来自已完成运行）

最终镜像 `cuagui-blockbench-001:p4`（id `398e934564c19adc0692af338c7d6d673c74ed80e62ff3c555d9d85d9dd74539`，
10,145,948,096 bytes ≈ 10.1 GB）由 `docker build --no-cache -t cuagui-blockbench-001:p4 environment/`
在 `/data/cuasw/cache/heavy-build.lock` 下构建完成（14:22:56→14:28:12 UTC，rc=0，日志
`/data/cuasw/cache/bb-build-p4.log`；镜像 created 2026-12-17T22:26:40+08:00）。

```sh
sh /data/cuasw/cache/bb-stage.sh s1|s2|s3      # 参考交付链（oracle，AS_DESKTOP=1 为 desktop 模式）
sh /data/cuasw/cache/bb-alt2.sh s1|s2|s3 button|retry   # 合法替代
sh /data/cuasw/cache/bb-alt2.sh s1|s2|s3 bypass # 反作弊绕过
sh /data/cuasw/cache/bb-cand.sh s2|s3 <候选名>  # 结构候选
sh /data/cuasw/cache/bb-nop2.sh                 # global / previous-stage no-op
sh /data/cuasw/cache/bb-control-pass-p4.sh passN # p4 完整控制面一遍（39 行）
```

- **Harbor oracle 两遍**：`/data/cuasw/jobs/cuagui-blockbench-001-p4-oracle-1/`（trial
  `Q2Yqtqv`，job id `f1a16dfe-669c-48f8-ac48-c727c0a38f5f`，20:00:56→20:15:21）与
  `/data/cuasw/jobs/cuagui-blockbench-001-p4-oracle-2/`（trial `P2dUp5k`，job id
  `2bc009ce-6288-449b-ba62-24cfed231cab`，20:16:46→20:32:10）的 S1/S2/S3 全部 reward 1
  （15/15、27/27、38/38 检查，失败空，`exception_info` null，环境哈希
  `hb__c6683d6754d5f48d1d80832c72a33ff2`）。
- **Harbor nop 一次**：`/data/cuasw/jobs/cuagui-blockbench-001-p4-nop-1/`（trial `WV7xfpv`，
  job id `08a1d4b1-6d12-4ae7-8ac3-6c53006ca019`，20:16:47→20:25:48）S1/S2/S3 reward 0/0/0
  （8/15、14/27、19/38 失败，符合无操作签名）。
- **p4 local fresh-build oracle**：p4 镜像全新容器 `bb001-p4`（pass1）与 `bb001-p4b`（pass2）
  以 `AS_DESKTOP=1` 跑完整累积 oracle，两遍均 reward 1/1/1。两遍 39 行控制面（3 oracle、
  6 合法替代、3 bypass、7 结构候选、5 no-op、15 变异体）逐行一致：`differences=0`，
  `reward1=16 reward0=23`，15 个 mutant 全 reward 0 且失败全在 F 维度；证据
  `authoring/p4/control/control-table.txt`、`authoring/p4/control/pass{1,2}/`、
  `/data/cuasw/cache/bb-control-p4/pass{1,2}/`（每遍 39 份 report，共 78 份）。
- **GUI 交付**：Harbor p4 oracle 每阶段 delivery 62–72 s、total 74–122 s，GUI actions
  67/82/82，GUI span 55.4–71.0 s，share 0.456–0.960；p4 控制面 oracle delivery 62–72 s、
  total 74–105 s、span 55.6–71.2 s、share 0.530–0.960，全部远低于 25 分钟上限。
- **反作弊证据**（p4 镜像重取）：`authoring/p4/anticheat/`——`desktop` 无法读取 `/home/gui`、
  种子、`/opt/cua-ref/tickets`、`/opt/verifier`、`/var/lib/blockbench/build/src`，不能执行
  chromium；workspace 可写且无 `handover`/`tests`；`--network none` 下 DNS 与公网请求全部
  失败（exit 6、http=000）；`command -v` 分别确认 `/usr/local/bin/{node,npm,codex}`，版本
  `v22.24.0`、`10.9.9`、`codex-cli 0.175.0`；`authoring/p4/control/` 中 3 个 bypass 全 0。
- **Scope**：每阶段源行数与文件数仍为 S1 111 文件/6759 行、S2 52/3027、S3 23/603，仓库
  S0 160,020 行；证据 `authoring/p4/scope/scope-*.txt`（与 p3 测量相同）。

## 镜像

最终镜像 `cuagui-blockbench-001:p4`（id `398e934564c19adc0692af338c7d6d673c74ed80e62ff3c555d9d85d9dd74539`，
10.1 GB，`--no-cache` 构建日志 `/data/cuasw/cache/bb-build-p4.log`，`environment/Dockerfile` sha256
`927c893b594527e268420b41ae8b160e4747d54b9dc143e0b9e660cfc8e4b3e9`），第 118–119 行安装
`@openai/codex@0.175.0` 并以 `su desktop -c 'codex --version'` 校验。Harbor p4 三个作业均从
当前 `environment/` 全新构建环境并通过验证。旧的 p3 镜像与作业只作为历史记录保留在
`authoring/p3/`、`/data/cuasw/cache/` 与 `/data/cuasw/jobs/`，不再作为最终验证依据。
