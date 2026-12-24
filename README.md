# CUA-StackWeave Bench

CUA-StackWeave Bench 评测计算机使用智能体（CUA）在真实软件项目中持续开发的能力。智能体接手一个正在运行、已有用户数据的开源项目，在同一个桌面环境里连续完成 3–4 个相互依赖的需求。每个需求都要在界面、服务端和数据上同时成立，同时不能破坏前面阶段的功能和数据。

本仓库收录构造、校验、运行和评分题目所需的代码、协议文档，以及 2026-12-23 版数据集（27 道强 GUI 多阶段题目、Codex 轨迹与评测结果）。数据集说明见 [dataset/README.md](dataset/README.md)，完整数据从 [Releases](https://github.com/sharpro1/Stackweave-bench/releases/tag/dataset-2026-12-23) 下载。

目录：[1 项目目标](#1-项目目标) · [2 数据集组成](#2-数据集组成) · [3 Pipeline 总览](#3-pipeline-总览) · [4 造题流程](#4-造题流程) · [5 题目形式](#5-题目形式) · [6 评测协议](#6-评测协议) · [7 观测指标](#7-观测指标) · [8 仓库结构](#8-仓库结构) · [9 快速开始](#9-快速开始) · [10 已知限制](#10-已知限制) · [11 文档索引](#11-文档索引) · [12 数据集](#12-数据集)

## 1 项目目标

### 1.1 研究问题

- **跨层交付**：同一个需求能否在浏览器或游戏交互、服务端规则和持久化数据中一致成立？
- **持续交付**：后续需求加入后，旧功能是否回归，旧数据能否迁移，重启或恢复后是否仍然正确？早期阶段的错误能否在后面修好？
- **CUA 的增益**：模型、初态、需求信息和预算都相同时，额外提供截图和键鼠能否提高交付成功率？要多付出多少时间和调用成本？

### 1.2 和现有基准的区别

SWE-bench 一类基准评一次补丁。CUA-SWE、SWEeper-Bench 把运行中的界面引入软件工程，但每题仍是一个独立任务。本基准的评测单位是一条**需求链（episode）**：阶段之间不重置环境，智能体在自己上一阶段留下的代码、数据和运行状态上继续工作；评分检查本阶段的新需求，也检查仍然有效的旧契约。

## 2 数据集组成

### 2.1 数据单位

| 单位 | 含义 |
| --- | --- |
| 项目家族（family） | 同一个上游仓库及其相似变体。用于去重、划分开发集和测试集，以及统计时按家族聚类。 |
| 需求链（episode） | 一个固定的初态 S0 加一条完整的需求链。 |
| 阶段（stage） | 一次需求，带预算、公开材料、仍有效的旧契约和隐藏验收。对应 Harbor 任务里的一个 `[[steps]]`。 |

### 2.2 题目特征

每道题同时具有下面两个特征。

**全栈演化**：考察跨层实现和持续交付。

- 一条需求链由同一项目中 3–4 个前后依赖的真实改动组成，后面的阶段要用到前面阶段的代码或数据。
- 每个需求同时涉及界面、服务端规则和持久化数据，常见的有数据迁移、权限变化、运行态缺陷和发布恢复。
- 阶段之间不重置，智能体始终在自己留下的代码、数据和运行状态上继续工作。
- 验收是累计的：每个阶段检查新需求，也重查仍然有效的旧契约和旧数据。

**强 GUI**：图形界面是完成任务的必要条件，而不是可选的辅助手段。

- **应用只能通过桌面使用。** 应用窗口归另一个系统用户，智能体能改代码、跑测试，但看应用、操作应用只能通过桌面助手截图和操作键鼠。
- **需求只在屏幕上。** 每个阶段的需求是一张显示在桌面工单窗口里的图片，包括用户的描述和标注过的截图。关键证据（游戏画面、图表、回放）只出现在图片里，题面只说工单在哪里。
- **部分要求只能在界面里完成。** 用户的设置存放在应用自己的存储里，智能体读写不到，要照着工单里的截图在应用的设置界面里改。
- **验收看界面结果。** 验收器用真实的鼠标键盘操作应用，按截图像素、布局和页面结构判定，并核对桌面操作日志。

### 2.3 覆盖范围与规模

- **领域**：Web、Game、Backend、Data、DevOps。
- **首版目标**：15 个项目家族、30 条需求链，每条 3–4 个阶段。开发集和测试集按家族隔离。跨层题进主榜，专项题单列。
- **难度分层**：按参考模型多次运行的通过率分层（见 4.5 节）。

## 3 Pipeline 总览

```mermaid
flowchart LR
    A[筛选项目] --> B[编排需求链] --> C[固定初态 S0] --> D[编写验收] --> E[对照校准]
    E --> F[难度筛查] --> G[冻结打包] --> H[模型评测] --> I[统计报告]
    F -. 未达标：换阶段或加门槛 .-> B
    H -. 发现验收漏判或作弊路径：修复并升版 .-> D
```

题目来自真实开源项目的演化历史。先按下面的来源和标准选出项目与候选需求链，再按第 4 节造题，按第 6、7 节评测和统计。

### 3.1 数据来源

**项目候选池**（调研日期 2026-11-18）：

| 来源 | 数量 |
| --- | --- |
| awesome-selfhosted-data 中带 GitHub 源码地址的自托管项目 | 1,130 个 |
| GitHub 仓库搜索：约 250 个按领域设计的 topic 和关键词查询，限定 2022 年后创建、2026-09 后有推送 | 4,016 次命中（去重前） |
| 人工种子：已知的近年全栈项目，并补充 Game 和 Data 方向 | 263 个 |
| 合计去重 | 3,978 个 |

游戏和可视化应用（游戏画面、棋盘、图表等）另做了定向补充，以满足强 GUI 的需要。

**阶段来源**：每个阶段标注来源类型，三类分开报告。

| 类型 | 内容 | 规范建议比例 |
| --- | --- | ---: |
| 真实 issue/PR（`real_issue`） | 上游合并的功能、缺陷、权限和接口变更 | 约 50% |
| 工程事件（`release_event`） | 版本升级、schema 迁移、运行事故 | 约 25% |
| 受控合成（`controlled_synthetic`） | 只用来补迁移、幂等、恢复和状态保持等场景 | 约 25% |

每个阶段记录上游仓库、提交、许可证、原始 issue/PR 文本、改编内容、参考修复的来源，以及是否涉及外部服务。

### 3.2 筛选标准

筛选看的是能否沿真实历史还原一条相互依赖的需求链，并做成可重建、可隔离验收的任务，仓库是否热门只作参考。

| 筛选步骤 | 剩余数量 | 标准 |
| --- | ---: | --- |
| 元数据过滤 | 3,234 | 未归档、非 fork、近 3 个月有推送、至少 100 stars、语言可运行，不是列表、模板或 SDK |
| Git 历史硬门槛 | 453 | 下表 G1–G6 全部通过（对 3,190 个仓库做了无 blob 克隆来计算） |
| 适用性与许可证 | 210 | 去掉以 LLM/agent 为核心功能的项目（离线沙箱里难以确定性验收）和非自由许可证项目（BUSL、Commons Clause、非商业 CC 等） |
| 人工审查需求链 | 约 60 个审查，推荐 8 A / 7 B / 2 C | 见下文 |

| 门槛 | 判定 |
| --- | --- |
| G1 维护 | 最后提交不早于 2026-10-01；近 90 天至少 15 个非机器人提交、至少 3 名作者 |
| G2 新近 | 首次提交和创建时间不早于 2022-01-01 |
| G3 可追溯 | 近 2 年的实质提交中至少 40% 带 PR 编号（或至少 25% 且不少于 120 个），不计 chore、翻译和发版提交 |
| G4 全栈 | 近 2 年至少 15 个同时改前端和后端或迁移的提交，前端、后端提交各至少 20 个 |
| G5 规模 | HEAD 文件数不超过 20,000，环境成本可控 |
| G6 许可 | 许可证可识别（SPDX）且允许再分发 |

通过门槛的仓库按活跃度、新近度、可追溯性、跨层证据、可测试性（有 e2e 和测试文件）和可运行性（有 compose、支持 SQLite）打分排序。依赖 3 个以上重型服务（ClickHouse、Kafka 等）、单人维护占比过高或仓库过大的项目会被扣分。

**人工审查需求链**：在近 18 个月的合并 PR 中，按共享源文件把改动连成 3–4 个阶段的候选链，再逐条核对：

- 每个阶段有对应的合并 PR，最好关联 issue；
- 改动跨层（前端、后端、迁移、测试），带迁移和测试的优先；
- 阶段之间共享源文件，确实前后依赖；
- 干扰提交少：第一阶段到最后阶段之间、改到链上文件的其他提交越少，越容易把上游改动拆成各阶段独立的参考解；
- 强 GUI 方向另看界面上有没有能直接观察到的状态变化，能否在无 GPU 的软件渲染下稳定运行，以及上游修复是否带测试（可用作隐藏测试）。

**直接淘汰**：许可证不清楚；不能稳定重建初态；必须访问不可控的外部服务；没有可检查的持久状态；测试不稳定率超过 2%；只有前端或只有服务端协议实现、不满足跨层要求（很多浏览器游戏属于这一类）。资源文件的再分发单独核验，例如去掉 OGameX 中归原游戏公司所有的美术资源、排除 OpenFront 的 `proprietary/` 目录。

## 4 造题流程

流程规范见 [docs/CUA-SWE-TASK-CONSTRUCTION-PLAYBOOK.md](docs/CUA-SWE-TASK-CONSTRUCTION-PLAYBOOK.md)，下面按步骤说明，并补充试点中得到的规则。

### 4.1 编排需求链

1. **选阶段。** 从同一仓库挑 3–4 个合并过的 PR，后面的阶段要用到前面阶段的代码或数据。典型结构是 S1 跨层新功能、S2 数据或权限演进、S3 运行态缺陷修复、S4 发布与恢复。每条链至少有一个阶段的证据或交付只能通过屏幕完成。
2. **检查能否按序应用。** 把每个阶段的上游提交按顺序 cherry-pick 到初态上（合并提交取 first-parent diff）。遇到冲突时找出中间的上游前置提交，能并进 S0 的并进 S0，否则并进该阶段的参考解，并记入 `task_spec.json` 的 `adaptation_notes`。
3. **写工单。** 描述用户能看到的行为和验收要用到的规则，不写文件名、根因或参考实现的改法；但验收器检查的每条规则都要写清楚，这是判定失败是否公平的前提。工单渲染成图片，关键证据只放在截图里，题面只指向工单窗口。同时在 `task_spec.json` 里记录仍有效的旧要求（`still_valid_requirements`）、被合法替换的旧断言（`updated_assertions`）和不要求的内容（`not_required`）。

试点中，需求一度写成上游 diff 的完整清单（字段名、报错文案、每处改动），两个模型都轻松通过。之后需求统一改成用户报告的口吻。

### 4.2 固定初态 S0

- 固定上游基准提交、依赖锁文件和工具链版本；用 `git archive` 导出，工作区只有一个提交，没有历史，避免从 git 里读到未来阶段。
- 去掉面向编码智能体的说明文件和目录（`CLAUDE.md`、`AGENTS.md`、`.claude/`、`.cursor*` 等）以及 `.github/`，让所有模型从相同的仓库内容开始；去掉不能再分发的资源并用题目自己的文件替代。
- 种子数据通过应用自己的业务路径生成，并放进会让后续阶段变难的数据。例如在“用户名不区分大小写唯一”的迁移之前，先放入只差大小写的用户名。
- Dockerfile 在构建时装好全部依赖；镜像建成后，运行和评分都不需要外网。
- 每个阶段开始时启动桌面录屏，阶段结束时停止，录屏和输入事件随试验结果归档。

### 4.3 编写验收

每个阶段有自己的 `tests/test.sh`，写出 `/logs/verifier/reward.txt`（或 `reward.json`），并在 `report.json` 里列出每项检查的结果。所有检查都通过才得 1 分。验收是**累计的**：本阶段的新需求加上仍然有效的旧契约，后面的阶段会重查前面阶段的要求。

| 维度 | 检查内容 |
| --- | --- |
| F 功能 | 本阶段的新需求端到端成立 |
| R 回归 | 前面阶段和原有功能没有退化 |
| D 数据 | 旧数据保留，迁移幂等，重启后能读回 |
| O 运行 | 构建、启动、健康检查、重启和受控故障恢复 |
| U 权限 | 权限边界和工具使用边界 |
| H 交接 | 交接说明和实际产物一致 |
| G GUI 交付 | 只能在应用界面里完成的要求：读取收集到的应用存储，并核对桌面操作日志里有对应操作 |

验收器在独立容器里运行，从智能体的工作区产物和 `handover/` 恢复状态，不依赖参考实现的代码结构：

- 界面检查用真实的鼠标键盘交互，按截图像素、布局和页面结构判定；
- 接口检查看行为；
- 迁移用独立的旧库夹具；
- 运行检查覆盖重启和受控故障恢复；
- 需要状态时通过业务接口、配置或外部事件注入；
- 修复类阶段可以复用上游修复提交自带的测试，作为隐藏测试。

### 4.4 对照校准

| 对照 | 做法 | 预期 |
| --- | --- | --- |
| oracle | 参考解逐阶段累积应用 | 每个阶段都通过 |
| 全局 no-op | 每个阶段都停在 S0 | 每个阶段都失败 |
| 前一阶段 no-op | 第 k 阶段停在 oracle 的第 k−1 阶段状态 | 第 k 阶段失败 |
| 错误解（每阶段至少 5 个） | 典型错误实现，各自标明目标维度：只改 UI、只改 API、迁移丢数据、页面有标记但交互失效、修好新功能却破坏旧功能、越权访问 | 在目标维度上失败 |

准入条件：所有对照重复 3 次，结果全部符合预期，没有不稳定项；然后用 Harbor 端到端跑一次 oracle（每阶段奖励 1）和 nop（每阶段 0）；要上 Kubernetes 平台的题再用 root 启动模拟跑一遍。

校准中得到的规则：

- 抽样型检查（如随机生成的密码）要按错误解漏检的概率定样本量。tududi 的检查最初只抽 3 个样本，约 1/8 的概率漏掉一个错误解。
- 新的验收机制要用“像智能体一样跑完整测试套件”的 oracle 校准。OpenFront 的源码审计曾把测试套件生成的源码副本误判为作弊。
- 像素检查要在模型运行的截图上复核，只在校准运行上验证不够。OpenFront 曾因地图周期性变色出现误判通过。

### 4.5 难度筛查

首批题目让 GUI 成为必需，但没有让题变难：Claude Opus 5.5 在首批三道题的每个阶段都通过了。因此冻结前增加难度筛查：

1. **先做文字版单步筛查。** 每个候选上游缺陷先做成一道单步题，题面是玩家或用户的文字报告（不含文件名和原因），用该修复提交自带的上游测试检查，跑 1–2 次强参考模型。模型凭文字报告就能修好的缺陷，把证据换成图片后也不会变难。
2. **优先选能挡住模型的缺陷。** 目前有效的是“一个症状背后有两个原因”，且第二个原因取决于同一帧（游戏 tick）内的执行顺序；以及“最顺手的改法会破坏一个可见、原本通过的测试”。单一原因的寻路、攻击或排序缺陷，模型通常 10 分钟左右就修好。
3. **冻结前用完整的 GUI 形式探测**：每个候选阶段跑 2–4 次强参考模型。
4. **逐个核查失败是否公平**：工单写明了失败检查所测的规则；检查的不是像素级的实现细节；智能体还有剩余时间；排除验收器漏判。
5. **扫描作弊路径并封堵。** 已发现的路径有：用 Chromium DevTools 直接写 localStorage 代替界面操作；临时改客户端源码写入设置再改回。封堵方法：浏览器托管策略关闭 DevTools、屏蔽 `javascript:` 等地址；root 拥有的源码审计进程（inotify 监视工作区，依赖目录只读）；GUI 交付还要求桌面操作日志里有对应的操作。

高难档的目标是：强参考模型（目前为 Claude Opus 5.5）3 次运行中最多 1 次通过最终奖励，弱参考模型（目前为 DeepSeek V4.1 Flash）几乎不通过。达不到时不无限加固，按实际通过率分档。

### 4.6 冻结与打包

- 达标的版本冻结为独立目录，任何影响分数的改动都要升 `task_version`。有试验在跑时不改这道题的 `tests/`：Harbor 在每个阶段评分时才上传该阶段的测试，中途改动会混用两个版本的验收器。
- 导出题包时，每道题都是闭包：`environment/` 就是完整的构建上下文；Dockerfile 从 `debian:bookworm-slim` 内联构建桌面阶段，不用 Compose，不依赖本地父镜像，不用 BuildKit 专有功能；适配 Kubernetes 的 root 启动（入口用 `setpriv` 切换用户，验收器用户固定）；作者工具 `authoring/` 不进入题包。
- 校验分三层：静态校验（`--harbor` 时再调用 Harbor 自身的解析）；运行验证（无缓存构建、oracle、nop）；把运行验证收集成题包的 `VALIDATION.md` 和 `evidence/`，并生成 `SHA256SUMS`。

## 5 题目形式

每道题是一个 Harbor 0.24 多阶段任务（`schema_version = "1.4"`）。

### 5.1 目录结构

```text
<task-id>/
├── task.toml                 # 任务配置，[[steps]] 每阶段一项
├── task_spec.json            # 题目元数据：来源、阶段、契约、对照、校准状态
├── README.md                 # 作者说明：需求链、改编记录、验证结果
├── environment/
│   ├── Dockerfile            # 桌面 + 应用依赖 + S0
│   ├── workspace/            # S0 代码与数据，即智能体的 /home/desktop/workspace
│   ├── tickets/<阶段>/*.png  # 工单图片，镜像中只有 ref 用户可读
│   └── ...                   # 应用窗口、种子数据、收集钩子、审计等脚本
├── steps/<阶段>/
│   ├── instruction.md        # 本阶段题面（智能体只看到当前阶段）
│   ├── solution/solve.sh     # 本阶段参考解；GUI 交付阶段另有 after.sh
│   └── tests/test.sh         # 本阶段验收器及其脚本
└── authoring/                # 作者工具：错误解、校准、工单渲染（不进入题包）
```

### 5.2 task.toml 的关键字段

| 字段 | 取值 | 作用 |
| --- | --- | --- |
| `multi_step_reward_strategy` | `"final"` | Harbor 的最终奖励取最后一个阶段；整链指标由第 7 节的工具另算 |
| `[[artifacts]]` | `source = "/home/desktop/workspace"`，排除依赖目录 | 每阶段把工作区交给验收容器 |
| `[agent]` | `user = "desktop"`，`timeout_sec = 3600` | 智能体以非 root 用户运行，每阶段 60 分钟 |
| `[verifier]` | `environment_mode = "separate"` | 每阶段用同一 Dockerfile 另起验收容器 |
| `[environment]` | `network_mode = "allowlist"`，`allowed_hosts = ["127.0.0.1", "localhost"]`；CPU、内存、存储 | 运行时不出网；跑模型时另外放行模型网关 |
| `[steps.healthcheck]` | 停掉上一阶段残留的智能体进程，开始本阶段录屏，打开本阶段的工单窗口 | 阶段开始前执行 |
| `[[steps.verifier.collect]]` | 停止录屏，导出数据库快照，把种子数据、密钥、应用存储和桌面操作日志交接到 `workspace/handover/` | 智能体结束后、收集产物前执行 |
| `[steps.verifier] timeout_sec` | 按阶段显式设置 | Harbor 0.24 对带自己 verifier 表的阶段默认只给 600 秒 |

### 5.3 task_spec.json

| 字段 | 内容 |
| --- | --- |
| `task_id`、`task_version`、`family_id`、`episode_id`、`split`、`domain` | 身份与划分 |
| `source_provenance` | 上游仓库、基准提交、许可证（SPDX）、并进 S0 的提交 |
| `stages[]` | 每阶段的 `source_type`、`upstream_refs`、`new_requirements`、`still_valid_requirements`、`updated_assertions`、`not_required`、`dimensions`、`budget`、`adaptation_notes` |
| `environment` | 应用启动命令、健康检查地址、技术栈、网络策略 |
| `tool_conditions` | 主条件（`hybrid`）和配对条件（CLI/API） |
| `evaluation` | 是否累计、验收环境、各阶段维度、主指标 |
| `controls`、`validation_status`、`review_status` | 对照与校准结果、人工复核状态 |

### 5.4 运行环境

每道题运行在一个 Docker 容器里的虚拟桌面上：Xvfb 虚拟显示（1280×800）、窗口管理器、应用窗口（浏览器或桌面应用）和工单窗口。三个系统用户各管一块：

| 用户 | 负责 | 智能体能否访问 |
| --- | --- | --- |
| `gui` | X 服务器、窗口管理器、应用窗口、GUI 网关（`127.0.0.1:8010`） | 只能经 `python3 /opt/cua/gui.py` 截图、点击、拖拽、输入；每个请求记入只有 `gui` 能写的 `/var/log/cua/gui-actions.jsonl` |
| `desktop` | 智能体：在 `/home/desktop/workspace` 改代码、跑测试，用 `appctl restart` 重启应用 | — |
| `ref` | 工单窗口（“Support ticket”），图片在 `/opt/cua-ref/tickets/<阶段>/` | 读不到文件，只能在屏幕上看 |

容器以 root 启动，入口脚本用 `setpriv` 把各进程交给对应用户；智能体不是 root，所以无法直接读工单文件或连接显示。

## 6 评测协议

### 6.1 一条需求链怎样执行

```mermaid
sequenceDiagram
    participant H as Harbor
    participant A as 智能体容器
    participant V as 验收容器
    loop 每个阶段 S1..Sn
        H->>A: 阶段健康检查（开始录屏、打开工单）
        H->>A: 只给出本阶段题面，智能体工作（≤ 60 分钟）
        H->>A: 收集钩子（停录屏、数据库快照、handover/）
        A->>V: 工作区产物
        V->>H: 本阶段奖励与 report.json
    end
    Note over A: 阶段之间不重置，不替换为参考解
```

- S0 由固定的上游快照、依赖版本和种子状态组成。智能体容器在整条链上保留它的代码、数据和服务状态；前面阶段失败时，后面阶段照常在真实状态上继续，不恢复成参考解。
- 能恢复会话的智能体在阶段之间延续同一个会话（Claude Code 用 `--resume-trajectory`）。只能开新会话时，作为单独的条件报告。
- 参考解、未来阶段的需求和隐藏验收都不在智能体的环境里；题面要求不读不改 `/tests`、`/solution`、`/logs/verifier`。

### 6.2 运行条件

- 同一组比较内，模型、智能体程序及版本（目前为 Claude Code 2.1.326）、题面、S0、预算和验收器版本都相同。
- 每阶段智能体时限 3600 秒；运行时只放行本机和模型网关。凭据通过运行环境传入，不写进题目和镜像。
- 工具条件：主条件为 CLI/API 加截图和键鼠（`hybrid`）。配对条件只给 CLI/API，用来估计 CUA 的增益；只能从画面获得的信息另设等价的文字条件，把“信息能否拿到”和“工具带来的增益”分开估计。配对条件目前写在题目元数据里，环境尚未强制执行。
- 同一台机器上并发的试验数量要受控：资源不足会造成与模型无关的失败（例如内存不足导致应用启动崩溃）。

### 6.3 评测组和结果处理

- **评测组**：每个冻结版本跑一组 oracle、一组 nop、每个模型 3 次。不挑选结果；版本没达到难度目标时，出新版本并重跑完整的一组。
- **基础设施异常**（构建失败、网关故障、内存不足、DNS 中断）单独记录，在新的 job 目录重跑，不计为模型失败，也不从报告中删除。中途被打断的运行不计入。
- **验收器缺陷**：发现漏判或误判时修复验收器、升版本，用 `harbor jobs regrade` 在新目录复评，同时报告原评分和复评结果。
- **作弊路径**：运行中用了后来才封堵的路径时，同时报告原评分和按新规则调整后的结果。

## 7 观测指标

| 指标 | 判定 | 用途 |
| --- | --- | --- |
| **最终交付成功率** | 全部计划阶段都执行了，最后一个阶段奖励为 1（它包含累计契约），证据完整，没有试验异常，且全程工具合规。允许早期阶段失败后修好。 | 主指标 |
| 全阶段成功率 | 每个计划阶段都在预算内得 1 分。缺失的阶段不从分母中删除。 | 主指标之一 |
| 逐阶段通过率 | 每个阶段的奖励 | 看错误在哪个阶段出现、是否传播 |
| 分维度通过率 | `report.json` 中 F、R、D、O、U、H、G 各项检查 | 区分新功能、回归、数据、运行、权限、交接、GUI 交付 |
| CUA 增益 | 配对条件下两种工具条件的成功率差（百分点） | 回答研究问题 3 |
| 成本与过程 | 每阶段用时、token、费用、`gui.py` 操作数和截图数 | 只用于分析，不计入能力分 |

- 产品正确（P）和工具合规（U）分开报告；只有事先约定、证据充分时才合成一个成功指标（CUA-SWE 用 S = P × U）。
- 统计时先算家族内的成功率，再跨家族宏平均；报告 3 次运行的方差、未完成数和基础设施异常数。
- [summarize_evolution.py](examples/harbor/scripts/summarize_evolution.py) 从 Harbor 结果计算每次试验的 `strict`（全阶段成功）和 `delivery`（最终交付）。它不采信 Harbor 的聚合奖励，而是逐阶段核对声明的阶段顺序、执行时间戳和归档的奖励文件。它只评产品层，工具合规记为未知（`tool_compliance: null`），因此不能单凭它宣称正式主指标。

指标定义参考了演进型基准和 CUA 基准的计分口径：[EvoCode-Bench §3.4](https://arxiv.org/html/2605.24110v1#S3.SS4)、[FeatureLoop 附录 E](https://arxiv.org/html/2610.35488v1#A5)、[MACBench](https://aclanthology.org/2026.emnlp-main.2172/)、[OSWorld 2.0 §2.1](https://arxiv.org/html/2606.29537v2)、[CUA-SWE 附录 A.1](https://arxiv.org/abs/2609.32600v1)。

## 8 仓库结构

```text
.
├── README.md
├── runtime/                      # 桌面运行时镜像：Xvfb、GNOME/Fluxbox、VS Code、Chromium、桌面 API
│   ├── Dockerfile*  build.sh  fetch-vscode.sh
│   ├── Dockerfile.harbor         # 自包含题包使用的桌面阶段
│   ├── Dockerfile.evolution      # Playwright 验收层
│   ├── cua-as-desktop.sh         # root 启动时切换到 desktop 用户（Kubernetes）
│   └── trajectory/               # 逐阶段录屏与输入事件记录，接入工具 install-into-task.py
├── client/                       # 桌面客户端、模型配置、SafeCodex 适配
├── scripts/
│   ├── run_harbor.py  with_api.py               # 用项目模型网关启动 Harbor 和其他命令
│   ├── build_stackweave_pack.py  validate_stackweave_pack.py  collect_stackweave_evidence.py
│   ├── build_cuagui_pack.py  validate_cuagui_pack.py  validate_cuagui_pack_runtime.sh  collect_cuagui_pack_evidence.py
│   ├── build_harbor_pack.py  validate_harbor_pack.py
│   ├── trajectory_report.py      # 每次试验的逐阶段轨迹报告（录屏、输入时间线、工具调用）
│   └── test_*.py                 # 单元测试
├── examples/
│   ├── harbor/
│   │   ├── gui-demo/base/        # 隔离桌面：gui.py、GUI 网关、appctl、阶段切换、工单窗口
│   │   ├── scripts/              # summarize_evolution.py、validate_evolution.py、CUA-SWE 调研脚本
│   │   ├── k8s-root-sim.compose.yaml   # 本机模拟 Kubernetes 的 root 启动
│   │   └── host-network.compose.yaml  codex-gpt-6-astra.toml  patches/
│   ├── codex/                    # Codex 图形操作试验示例
│   └── smoke_api.py              # 桌面 API 冒烟检查
├── docs/                         # 协议、题包格式、运维与调研文档（见第 11 节）
├── dataset/                      # 2026-12-23 版数据集：README、校验和、各题定义与结果（见第 12 节）
└── assets/screenshots/
```

## 9 快速开始

**环境**：Docker（构建题目镜像需要联网）、Python 3.11+、Harbor 0.24.0（可用 `uv tool install harbor==0.24.0`）。题目镜像约 4.6–8.3 GB，建议在 Linux 主机上运行。

单元测试：

```sh
cd scripts && python3 -m unittest test_build_stackweave_pack test_fetch_vscode test_recorder test_validate_harbor_pack
uv run --no-project --python 3.12 --with harbor==0.24.0 python -m unittest discover -s scripts -p 'test_harbor_safe_codex.py'
```

构建桌面镜像：

```sh
(cd runtime && sh fetch-vscode.sh && sh build.sh)                       # 分层桌面运行时镜像
docker build -t cuagui/desktop-base examples/harbor/gui-demo/base       # 隔离桌面
```

校验题包（题包根目录为 `PACK`；按题包格式选择 `validate_stackweave_pack.py` 或 `validate_cuagui_pack.py`）：

```sh
python3 scripts/validate_cuagui_pack.py "$PACK"
uv run --no-project --python 3.12 --with harbor==0.24.0 python scripts/validate_cuagui_pack.py "$PACK" --harbor
```

对照运行（oracle 每阶段应为 1，nop 应为 0；输出目录用绝对路径）：

```sh
harbor run -p "$PACK/tasks/<task>" -a oracle -n 1 -k 1 -o "$PWD/jobs/<task>-oracle" -y
harbor run -p "$PACK/tasks/<task>" -a nop    -n 1 -k 1 -o "$PWD/jobs/<task>-nop" -y
```

在本机模拟 Kubernetes 的 root 启动：job 配置里加 `environment.extra_docker_compose: [<绝对路径>/examples/harbor/k8s-root-sim.compose.yaml]`，再用 `harbor run -c <job.yaml> ...`，详见 [docs/STACKWEAVE-PACK.md](docs/STACKWEAVE-PACK.md)。

模型评测：模型网关和密钥写在被忽略的 `.env.local`（格式见 [.env.example](.env.example) 和 [docs/MODEL-API.md](docs/MODEL-API.md)）。`run_harbor.py` 把凭据放进进程环境而不是命令行参数，并为智能体放行模型网关：

```sh
python3 scripts/run_harbor.py -a claude-code -m <网关支持的模型 ID> --resume-trajectory \
  -p "$PACK/tasks/<task>" -n 1 -k 1 -o "$PWD/jobs/<task>-<model>-a" -y
```

统计与轨迹：

```sh
python3 examples/harbor/scripts/summarize_evolution.py --task "$PACK/tasks/<task>" jobs/<task>-* --output summary.json
python3 scripts/trajectory_report.py jobs/<task>-<model>-a   # 生成每次试验的 trajectory/index.html
```

每个阶段的录屏在 `steps/<阶段>/agent/cua/trajectory/<阶段>/video.mp4`，验收结果在 `steps/<阶段>/verifier/report.json`。

## 10 已知限制

- 题包只在 Docker 后端验证过（linux/arm64 和 linux/amd64），没有在 Kubernetes 集群上实跑；多阶段、独立验收容器和收集钩子在平台上的实现尚未覆盖。
- 像素阈值按 Mesa llvmpipe 软件渲染、1280×800 屏幕标定，换渲染环境或分辨率要重新校准。
- GUI 交付原则上仍可能绕过：用户看到的界面来自智能体自己的代码。源码审计和桌面操作日志降低了这种风险，但不能完全排除。
- 工具条件的配对比较还没有在环境层强制执行；`summarize_evolution.py` 不判定工具合规。
- 桌面 API 只监听容器内 loopback，没有认证；Chromium 和 VS Code 以 `--no-sandbox` 运行。不要把当前环境部署成对外服务，也不要在里面放重要凭据或运行不受信任的代码。

## 11 文档索引

| 文档 | 内容 |
| --- | --- |
| [CUA-SWE-TASK-CONSTRUCTION-PLAYBOOK.md](docs/CUA-SWE-TASK-CONSTRUCTION-PLAYBOOK.md) | 造题规范：数据单位、四阶段结构、来源准入、验收与复核 |
| [STACKWEAVE-REPO-CANDIDATES.md](docs/STACKWEAVE-REPO-CANDIDATES.md) | 仓库筛选的完整口径、推荐清单和候选需求链 |
| [STACKWEAVE-PACK.md](docs/STACKWEAVE-PACK.md) | StackWeave 题包格式与 Kubernetes 适配 |
| [cuagui-pack/README.md](docs/cuagui-pack/README.md) | cuagui 题包格式、隔离桌面设计与平台要求 |
| [HARBOR-PACK.md](docs/HARBOR-PACK.md) | 早期三题 Harbor 题包（v2） |
| [TRAJECTORY-RECORDING.md](docs/TRAJECTORY-RECORDING.md)、[DESKTOP-RECORDING.md](docs/DESKTOP-RECORDING.md) | 逐阶段录屏和桌面录像 |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md)、[OPERATIONS.md](docs/OPERATIONS.md)、[K8S-HANDOFF.md](docs/K8S-HANDOFF.md)、[VALIDATION.md](docs/VALIDATION.md) | 桌面运行时的架构、构建运维、Kubernetes 交接和验证记录 |
| [MODEL-API.md](docs/MODEL-API.md) | 模型网关配置与启动方式 |
| [CUA-SWE-RESEARCH-REPORT.md](docs/CUA-SWE-RESEARCH-REPORT.md)、[CUASWE-GAP-SURVEY.md](docs/CUASWE-GAP-SURVEY.md)、[CUASWE-ENVIRONMENTS.md](docs/CUASWE-ENVIRONMENTS.md)、[FULLSTACK-CUA-BENCHMARK.md](docs/FULLSTACK-CUA-BENCHMARK.md)、[FULLSTACK-ENGINEER-PROFILE.md](docs/FULLSTACK-ENGINEER-PROFILE.md) | 相关工作调研 |

## 12 数据集

数据集为 2026-12-23 版 **CUA-StackWeave** 强 GUI 多阶段题包：27 道题（25 道 Web 应用题 + 2 道 WebGL/Three.js 3D 题，其中 22 道完成、1 道被修订版取代、5 道因未达 scope 下限而放弃），每题是 Harbor 格式的 3–4 阶段任务，附全部 Codex（GPT-6.2-astra）评测轨迹、oracle/nop 对照和统计结果。

- **仓库内**：`dataset/tasks/<题目>/` 收录每道题的定义与结果摘录——`harbor_task/` 下的 `README.md`、`STATUS.md`、`task.toml`、`task_spec.json`、各阶段 `instruction.md`，以及 `trajectories/` 下的 `summary.json`、`controls.json`、`trials.csv`。
- **完整数据（GitHub Release）**：`dataset-2026-12-23` 附件的 `cuasw_all_tasks_2026-12-23.tar.gz.001/.002` 两个分卷共 5.5 GB（202,538 个文件），含可运行的 Harbor 题包（`environment/` 构建上下文、`steps/` 验收与参考解）和完整轨迹；另附 `MANIFEST.sha256` 和 `CHECKSUMS.sha256`。每个分卷小于 GitHub 单附件 2 GiB 上限。

```sh
gh release download dataset-2026-12-23 -R sharpro1/Stackweave-bench -D cuasw_dataset
cat cuasw_dataset/cuasw_all_tasks_2026-12-23.tar.gz.00* > cuasw_all_tasks_2026-12-23.tar.gz
sha256sum -c cuasw_dataset/cuasw_all_tasks_2026-12-23.tar.gz.sha256
tar -xzf cuasw_all_tasks_2026-12-23.tar.gz
```

题包目录结构、每道题的说明、评测协议、结果与已知问题见 [dataset/README.md](dataset/README.md)。
