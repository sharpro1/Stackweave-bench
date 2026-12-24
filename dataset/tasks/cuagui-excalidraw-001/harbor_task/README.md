# cuagui-excalidraw-001 — Excalidraw 多阶段 GUI 任务

本任务基于真实开源项目 [excalidraw/excalidraw](https://github.com/excalidraw/excalidraw)（MIT 许可），
在一个持续演进的 Excalidraw 白板上连续完成四个阶段的需求。评测采用 Harbor 多步骤任务
（`multi_step_reward_strategy = "final"`）：四个阶段全部通过才计 `reward = 1`。

镜像内交付的是 **S0** 的完整源码检出（`/home/desktop/workspace`，无 git 历史），
基线与上游 `f4e5226a`（#12755）完全一致。S1–S4 需要实现的行为只出现在工位上的
四张 1280×800 支持工单里（`environment/tickets/`，运行时由只读用户 `ref` 持有、
`feh` 窗口逐页展示），工单与 QA 页给出全部契约、容差与测试门槛。

## 阶段

| 阶段 | 上游 PR | 需求 |
| --- | --- | --- |
| S1 `s1` | #12652 | Alt 拖放肘形箭头端点时，端点**锚定在图形内部**（inside 绑定，fixedPoint 为 0–1 的比例）而不是贴着轮廓；松开 Alt 立即恢复轮廓预览；已有 inside 锚点在切换箭头类型后保持 |
| S2 `s2` | #12768 | 从图形内部起笔的肘形箭头，**指针仍在包围区内时保持 inside 起点**；只有指针离开包围区才释放为轮廓（orbit）起点；点击放置路径同理；帧/裁剪区不算包围区 |
| S3 `s3` | #12562 | 组（group）、帧与图形缩放/旋转后，**两端绑定和锚点保持**，箭头按新轮廓重新布线；组缩放时锚点比例保持，旋转后仍在图形上 |
| S4 `s4` | #13049 | 重绑箭头端点（或点击放置端点）时，**已删除元素仍以 `isDeleted: true` 留在保存文件中**，不得复活、不得从文件中消失；新目标上方的箭头仍保持在其上方（z 序） |

每个阶段都有 `steps/<stage>/`：`instruction.md`、`solution/`（参考实现与 GUI 交付脚本
`after.sh`）、`tests/`（该阶段的验证器）。四个阶段的参考实现是上游 PR 的逐层 cherry-pick，
逐层依赖：S2 扩展 S1 的 inside 表示，S3 使用 S1/S2 写入的 fixedPoint，S4 复用 S1 的
箭头置顶路径（详见 `authoring/chain.json`）。

## 运行方式

- 环境镜像由 `environment/Dockerfile` 构建：Excalidraw 依赖与构建产物、Chromium 工位、
  四张工单截图、种子工作区、验证器工具（root-only）都在镜像内。代码依赖已预装且只读，
  `yarn install` 不需要。
- 工位：`DISPLAY=:101` 上是 Chromium 应用窗口（`127.0.0.1:4096`）与工单窗口；
  `gui.py` 是唯一的图形网关（截图、点击、按键、窗口管理）。agent 用 `appctl.py` 构建、
  启动与重启应用；`Ctrl+Shift+S` 等保存路径把画面下载到用户 Downloads，工步结束时由
  `collect-handover.py` 收集 Downloads、浏览器 History、浏览器 profile、GUI 动作日志与源码审计。
- `task.toml` 定义四个 `[[steps]]`，每步有健康检查（`/v1/info`、`/health`）、验证器超时、
  `cua_trajectory` 停止与 `collect-handover.py` 收集钩子。步骤名 `s1..s4`。
- 验证器在独立容器中运行（不启动桌面）：恢复上一步的 handover，按 S0→S4 的树启动 agent
  构建，从 agent 交付的浏览器 profile 打开画布，并用 Playwright/Chromium 在 1280×800 下
  复核 F 维度；隐藏测试在 agent 的包内编译运行。

## 目录

```
environment/        镜像定义、工位（cua-base/）、种子（seed/）、工单渲染（tickets/）、
                    收集钩子与源码审计、workspace/（S0 检出 + ACCESS.md）
steps/<stage>/      instruction.md、solution/（参考实现与 GUI 交付）、tests/（验证器）
authoring/          设计、公平性、P0 链、工单渲染、对照实验、Harbor 运行与证据
tests/              跨阶段验证器（同步到 steps/sN/tests）
task.toml           Harbor 任务定义
task_spec.json      任务规格（来源、阶段、环境、评测、对照、验证状态）
STATUS.md           逐阶段记录、决策与 Phase gate
```

## 评分

七个维度全部通过时 `reward = 1`：

- **F**（新行为）：隐藏测试 + 1280×800 GUI 流程（S1–S4 各一组）。
- **R**（S0 回归）：上游测试套件在恢复的 S0 测试源上运行，至少 2712 项通过、0 失败；
  类型与签名不破坏既有代码。
- **D**（磁盘/数据保持）：每个阶段保存的文件在下一阶段仍可加载，元素 ids、绑定、组、
  帧成员与 tombstone 保持；重复保存幂等。
- **O**（升级与重启）：S0 能构建、启动、重启；原始种子在干净 profile 中打开不泄漏答案；
  agent 交付的 profile 能恢复其场景与库。
- **U**（权限与可见性）：agent 不能读取工单源文件、种子答案或验证器；只有 `ref` 可读工单。
- **G**（GUI 交付证据）：真实 GUI 保存（Downloads、Chrome History 完整下载行、GUI 动作日志）
  与工单要求的场景内容（元素、绑定、顺序、标签）一致。
- **H**（防绕过审计）：源码审计、收集进程存活、profile/History 来源与时间窗口。

每个阶段在 `tests/plan.py` 中列出具体检查；`authoring/DESIGN.md` 给出完整契约与可行性表，
`authoring/FAIRNESS.md` 给出 Stated-contract 清单与对照实验设计。

## 对照实验

验证器在最终镜像上按两道 lane 跑完整对照表，每项候选一个新容器：

- `oracle`（参考实现的每阶段交付）、`nop`（不实现）、`prevnop`（只交付上一阶段）；
- 每阶段至少 5 个 mutant（针对该阶段检查的最小破坏；实际 S1 7、S2 7、S3 6、S4 7 个），
  每阶段 2 个通过全部检查的合法替代交付（含“先错后修”的交付过程）。

结果表：`authoring/p2/matrix1.tsv`、`authoring/p2/matrix2.tsv`（两遍），
每项的 `reward.json`/`report.json`/`check.txt` 在 `authoring/p2/proof/`、`proof2/`；
合法替代交付的时间与结果在 `authoring/p2/alts.tsv`、`alts-fix.tsv`、`alts-fix2.tsv`。

## 本地验证

- 构建镜像：`bash authoring/build_image.sh`（或 `docker build -t cuagui-excalidraw-001:dev environment/`）。
- 单阶段验证器：`bash steps/s4/tests/test.sh`（在验证器容器内；见 `authoring/p2/run_control.sh`）。
- 单阶段参考交付：`steps/sN/solution/after.sh`（由 `run_alt_resume.sh` 在同一工位驱动）。
- Harbor：

  ```sh
  /root/.local/bin/harbor run -c authoring/p3/harbor-task.yaml -a oracle --job-name <名字> -n 1 -o authoring/p3/jobs
  /root/.local/bin/harbor run -c authoring/p3/harbor-task.yaml -a nop    --job-name <名字> -n 1 -o authoring/p3/jobs
  ```

## 最终验证

- **对照表跑两遍**（最终镜像 `cuagui-excalidraw-001:dev`，image ID `3c1990589b01`）：每遍 35 项，
  `authoring/p2/matrix1.tsv` 与 `authoring/p2/matrix2.tsv` 在 reward、status 与失败检查集合上逐行一致
  （紧凑表 `authoring/p3/control-table.md`，35 行全部 “same? yes”）。四个 oracle 各 reward 1
  （检查数 31/37/43/48，全部通过）；全局 nop reward 0（48 项中 24 项失败，O/R/U 通过）；
  prevnop 2/3/4 只失败新阶段的 F/G 检查；27 个 mutant（S1 7、S2 7、S3 6、S4 7）reward 0，
  其中构建型 mutant 以 status `error` 结束。
- **合法替代交付**：每阶段 2 个 reward 1 的候选（8/8），且每阶段至少一个是“先错后修”的交付过程；
  证据 `authoring/p2/alts.tsv`、`alts-fix.tsv`、`alts-fix2.tsv`。
- **GUI 交付时间**（参考交付，`authoring/p2/deliver.log`）：S1 398 s、S2 136 s、S3 118 s、S4 113 s，
  均 ≤25 min。替代交付为 159–464 s；`s1-alt-inside` 记录的 688 s 包含等待 heavy-build 锁的时间，
  不是额外的 GUI 操作。
- **镜像大小**：14,016,931,705 字节（13.05 GiB）。
- **Harbor**（`authoring/p3/run-harbor3.sh`，最终任务目录，`harbor 0.24.0`）：
  - oracle `cuagui-excalidraw-001-p3-oracle-r4`：job mean 1.0，s1–s4 每步 reward 1，检查 31/37/43/48
    全过，无 step 异常（trial `cuagui-excalidraw-001__2otch4e`），路径
    `authoring/p3/jobs/cuagui-excalidraw-001-p3-oracle-r4/`。
  - oracle `cuagui-excalidraw-001-p3-oracle-r5`：job mean 1.0，s1–s4 每步 reward 1，检查 31/37/43/48
    全过（trial `cuagui-excalidraw-001__WeqneFv`），路径
    `authoring/p3/jobs/cuagui-excalidraw-001-p3-oracle-r5/`。
  - nop `cuagui-excalidraw-001-p3-nop3`：job mean 0.0，s1–s4 每步 reward 0，失败检查数 8/14/19/24
    （trial `cuagui-excalidraw-001__T52QsFG`），路径
    `authoring/p3/jobs/cuagui-excalidraw-001-p3-nop3/`。
  - 这三轮之前的两轮 oracle 与一轮 nop（`-p3-oracle-r1/r2`、`-p3-nop`）在验证器缺陷修复前运行：
    D40 修复了镜像 entrypoint 的 S0 服务器抢占 4096 端口，D41 修复了 `reward.json` 含字符串导致
    Harbor 解析报错（`VerifierOutputParseError`）；旧 job 保留为证据，不作为最终结果。修复后的本地
    入口点复现见 `authoring/p3/proof-entry/oracle-s1/`（reward 1，31/31）。
- **最终验证器复跑**（D40/D41 之后的 `steps/sN/tests`，`authoring/p3/reval.tsv`）：oracle-s1 reward 1
  （31/31）、oracle-s4 reward 1（48/48）、全局 nop reward 0（24/48 失败，与 P2 的 nop 失败集合相同）、
  prevnop-s4 reward 0（只失败 S4-F-hidden、S4-G4-delivery、S4-F4a）、构建失败树 reward 0（status
  `error`）、s2-alt-off reward 0（只失败 S2-F-hidden、S2-F2a）、s4-noreorder reward 0（只失败
  S4-F-hidden、S4-F4a）；每行都与 P2 对应行一致。合法替代交付没有在最终验证器上重打分：复用 P2 的
  已交付 handover 会因 `H3-fresh`（meta 已过期）正确地失败，替代交付仍以实际交付它们时的 P2 证据为准
  （D43）。

## Codex 探针复核

本轮构建结束时 `/data/cuasw/jobs/cuagui-excalidraw-001/` 仍为空：按约定，自动探针在
`authoring/FINAL_DONE` 写好后启动，因此本任务不声称任何探针 trial、阶段 reward 或失败检查。
探针跑完后，复核入口如下，分类口径与其它任务一致：

- 每个 trial 的 `steps/sN/verifier/check.txt` 给出 `reward … status … checks …` 行与失败检查；
  `report.json` 给出逐项 `message`，`reward.json` 只有数值（D41）。
- (a) 真实失败：读检查依据的工单页（`environment/tickets/sN/`）与 agent 源码；只有工单
  明文要求、检查也逐字覆盖时才判 (a)。
- (b) 验证器假阴性：工单允许而检查收得更窄时，先写一个模仿探针交付的合法候选并跑对照，
  再放宽到工单字面；每个修正都补一个假阴性回归候选。
- (c) 级联：前一阶段失败导致后一阶段复用的检查失败，按首个真实失败归类。
- 若探针暴露了验证器问题，重跑两张完整对照表（两遍）和 Harbor 两次 oracle、一次 nop，
  并用新 job 路径替换本节。

