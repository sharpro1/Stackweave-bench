# CUA 强 GUI 题包 v1（cuagui-pack-v1）

本包收录 3 道多阶段强 GUI 题，Harbor 0.24 格式。每道题从一个真实开源项目的固定提交出发，3 个阶段对应上游三个前后相连的真实 PR。智能体在同一个桌面环境里依次完成各阶段，最终奖励取最后一个阶段。

| 任务目录 | 阶段数 | 应用 | 技术栈 | CPU / 内存 MB / 存储 MB |
| --- | ---: | --- | --- | --- |
| `cuagui-openfront-001` | 3 | OpenFront（浏览器即时战略游戏） | TypeScript、WebGL2、Vite、Node | 8 / 12288 / 20480 |
| `cuagui-encroissant-001` | 3 | En Croissant（国际象棋桌面应用） | Tauri 2、React、Rust | 4 / 8192 / 20480 |
| `cuagui-spliit-001` | 3 | Spliit（分账网站） | Next.js、tRPC、Prisma、PostgreSQL | 6 / 10240 / 20480 |

三道题用同一套强 GUI 设计：
- **应用只能通过桌面使用。** 应用窗口归另一个系统用户 `gui`，智能体（`desktop`）连不上显示，也不能自己启动浏览器或应用，只能用桌面助手 `python3 /opt/cua/gui.py` 截图、操作鼠标键盘。
- **需求只在屏幕上。** 每个阶段的需求是一张渲染成图片的工单，显示在桌面的“Support ticket”窗口里。工单文件只有第三个系统用户 `ref` 能读，智能体收到的题面只说工单在哪里。
- **有些要求只能在 GUI 里完成。** 用户的设置存在应用自己的存储里，智能体读写不到，要照着工单里的截图在应用的设置界面里改。

验收不跑单测：验收器在独立容器里启动提交的代码，用真实的鼠标键盘操作应用，按截图像素、页面结构和布局判定，并读取收集到的用户存储。每个阶段的所有检查都通过才得 1 分，后面的阶段会重查前面阶段的要求。各题的阶段、GUI 交付和验收方式见 `tasks/<任务>/README.md`。

## 每道题都是完整闭包

- **构建只用 `tasks/<任务>/environment/`。** 不依赖本地镜像、Compose 文件，也不依赖题目目录以外的文件。
- **`environment/Dockerfile` 自包含。** 第一个阶段 `cua-desktop-base` 从 `debian:bookworm-slim` 构建共用的隔离桌面，所需文件在 `environment/cua-base/`；题目阶段从这个阶段开始。三道题各带一份完整的 `cua-base/`，可以单独交付和构建。
- **`environment/workspace/` 是初始状态的完整代码。** 内容是上游 `git archive` 导出的代码加沙箱文件，依赖在构建时安装。`environment/tickets/<阶段>/` 是工单图片；其余文件是应用窗口、收集钩子、种子数据等脚本。
- **`steps/<阶段>/` 装题面、参考解和验收器。**
  - `instruction.md`：题面；
  - `solution/`：参考解。`solve.sh` 拷入上游 PR 的改动；需要 GUI 交付的阶段另有 `after.sh`，用桌面助手完成交付；
  - `tests/`：验收器，`test.sh` 加上它用到的 Python 脚本，不依赖题目目录以外的代码。
- **网络。** 首次构建需要联网，所需来源见“构建与网络”。镜像建成后，运行和评分都不需要外网；运行模型时只需放行模型网关。

## 目录结构

```text
cuagui-pack-v1/
├── README.md  MANIFEST.json  VALIDATION.md  validation.json  SHA256SUMS
├── tools/validate_cuagui_pack.py
├── evidence/                        # 运行验证和校准记录（见 VALIDATION.md）
└── tasks/<任务>/
    ├── task.toml                    # schema 1.4，[[steps]] 3 个阶段
    ├── README.md
    ├── environment/
    │   ├── Dockerfile               # cua-desktop-base 阶段 + 题目阶段
    │   ├── cua-base/                # 隔离桌面：入口脚本、桌面网关、gui.py、appctl、录屏、阶段切换、工单窗口
    │   ├── workspace/               # 初始状态的代码（智能体工作区 /home/desktop/workspace）
    │   ├── tickets/<阶段>/*.png     # 工单图片，镜像里只有 ref 用户能读
    │   └── session.sh  task.env  ...# 应用窗口、收集钩子、种子数据等
    └── steps/<阶段>/
        ├── instruction.md
        ├── solution/solve.sh        # 部分阶段另有 after.sh（GUI 交付）
        └── tests/test.sh            # 及验收器的 Python 脚本
```

## 和源任务的差异

源任务在作者仓库的 `examples/harbor/gui-demo/` 下，本包由 `scripts/build_cuagui_pack.py` 导出。和源任务相比：

- **`environment/Dockerfile`**：原来的父镜像是本地构建的 `cuagui/desktop-base`，现在改为内联的 `cua-desktop-base` 阶段，文件拷到 `environment/cua-base/`。其余指令不变，只是题目镜像改为从这个阶段开始。
- **En Croissant 的 Dockerfile**：另外去掉了 `# syntax=docker/dockerfile:1.7` 和两处 BuildKit 缓存挂载（`RUN --mount=type=cache`），避免依赖特定的构建器。去掉后，Rust 构建阶段把 cargo 的下载和编译产物留在构建阶段的层里，最终镜像不受影响。
- **OpenFront 的 `build_timeout_sec`**：从 3600 提高到 5400，因为桌面阶段不再预先构建。
- **README**：每题的 README 改写成本包的说明。
- **没有收入的部分**：作者工具 `authoring/`（工单截图和排版、错误解、校准脚本）和 `environment/workspace-overlay/` 没有收入。后者在出题时已经合并进 `workspace/`，Dockerfile 不用它。macOS 元数据文件也已去掉。

题面、参考解、验收器、隔离桌面的文件、工作区、工单图片、各项时限、资源和网络策略都和源任务一致。验收器代码的注释里提到的 `authoring/` 文件留在作者仓库，运行时不需要。

## 平台需要支持的 Harbor 功能

- **多阶段**：`[[steps]]`，各阶段有独立的 `instruction.md`、`solution/` 和 `tests/`；`multi_step_reward_strategy = "final"`。
- **独立验证容器**：`[verifier] environment_mode = "separate"`。每个阶段用同一个 Dockerfile 另起一个验证容器，按 `[[artifacts]]` 把 `/home/desktop/workspace` 传过去，排除依赖目录。
- **收集钩子**：`[[steps.verifier.collect]]`，在验收前停止录屏，再把只有 `gui` 用户能访问的数据拷进工作区的 `handover/` 交给验证容器：用户的浏览器或应用存储、桌面操作日志，Spliit 还有数据库导出。钩子需要以 root 运行：En Croissant 写明了 `user = "root"`，另外两题沿用镜像的默认用户 root。
- **阶段健康检查**：`[steps.healthcheck]` 执行 `sh /opt/cua/step-start.sh <阶段>`，作用是停掉上一阶段遗留的智能体进程、开始本阶段录屏、打开本阶段的工单窗口。以智能体用户或 root 运行都可以：需要 root 的操作由镜像里常驻的 `step-helper.sh` 完成。
- **智能体用户**：`[agent] user = "desktop"`。隔离依赖智能体不是 root：智能体以 root 运行就能直接读工单文件、连上显示。
- **容器以 root 启动**：镜像最后的用户就是 root。入口脚本先以 root 启动，再用 `setpriv` 把虚拟显示、应用窗口、桌面网关、应用和工单窗口分别交给各自的用户。所以 Kubernetes 后端以 root 启动容器（`runAsUser: 0`）正是预期的方式。容器需要保留 `CAP_SETUID`/`CAP_SETGID`，和 Harbor 用 `su` 切换智能体用户的要求相同。
- **网络**：`network_mode = "allowlist"`，运行时只放行 `127.0.0.1` 和 `localhost`。运行模型时，还要为智能体另外放行模型网关。

## 构建与网络

首次构建需要访问以下来源：

- **基础镜像**：Docker Hub 上的 `debian:bookworm-slim`、`node:24-bookworm-slim`，En Croissant 还要 `rust:1-bookworm`；
- **系统软件包**：Debian 软件源，包括 Chromium、PostgreSQL 15、WebKitGTK 和 Mesa；
- **Claude Code**：从 `downloads.claude.ai` 的安装脚本安装 2.1.326，装给智能体用户；
- **Python 包**：PyPI 上的 Playwright 1.52.0 和 Pillow 11.2.1，只用于验收器，驱动系统自带的 Chromium，不下载浏览器；
- **Node 包**：npm 仓库。En Croissant 用 pnpm 10.18.3，Spliit 构建时还会下载 Prisma 引擎；
- **Rust 包**：En Croissant 从 crates.io 拉取，用于编译 Tauri 应用和 `tauri-driver`。

基础镜像按标签引用，没有固定摘要，日后重建可能拿到更新的小版本；验证时用的摘要记在 `VALIDATION.md`。镜像较大：OpenFront 约 5.3 GB，En Croissant 约 4.9 GB，Spliit 约 8.3 GB。验证容器每个阶段都要重新启动一次。

## 校验与运行

静态检查需要 Python 3.11+；`--harbor` 会额外调用 Harbor 自己的题目解析，需要在装有 Harbor 0.24.0 的 Python 环境里运行。在题包根目录执行：

```sh
sha256sum -c SHA256SUMS                       # macOS：shasum -a 256 -c SHA256SUMS
python3 tools/validate_cuagui_pack.py .
uv run --no-project --python 3.12 --with harbor==0.24.0 python tools/validate_cuagui_pack.py . --harbor
```

对照运行：参考解每个阶段的奖励应为 1，空操作应为 0。输出目录请用绝对路径：

```sh
harbor run -p tasks/cuagui-spliit-001 -a oracle -n 1 -k 1 -o "$PWD/jobs/spliit-oracle" -y
harbor run -p tasks/cuagui-spliit-001 -a nop    -n 1 -k 1 -o "$PWD/jobs/spliit-nop" -y
```

运行模型时，阶段之间要延续同一个会话，所以 claude-code 要加 `--resume-trajectory`；不加的话每个阶段都开新会话，结果需要单独标注。凭据通过运行环境提供，不写进题目。例如在 shell 里先设好 `ANTHROPIC_BASE_URL` 和 `ANTHROPIC_AUTH_TOKEN`（或 `ANTHROPIC_API_KEY`），再执行：

```sh
harbor run -p tasks/cuagui-spliit-001 -a claude-code -m <模型> --resume-trajectory -n 1 -k 1 \
  -o "$PWD/jobs/spliit-<模型>" --ae "ANTHROPIC_AUTH_TOKEN=$ANTHROPIC_AUTH_TOKEN" \
  --allow-agent-host <模型网关的主机名> -y
```

镜像里已经为智能体用户装好了 Claude Code 2.1.326。Harbor 输出目录里，每个阶段的录屏在 `steps/<阶段>/agent/cua/trajectory/<阶段>/video.mp4`，智能体的截图在 `steps/<阶段>/agent/cua/frames/`，验收结果在 `steps/<阶段>/verifier/report.json`。

## 已知限制

- **验证范围**：只在 Docker 后端和 linux/amd64（Ubuntu 24.04、Docker 29）上验证过，没有在 Kubernetes 集群上运行。平台适配层自身的差异无法在本地覆盖，包括构建服务、镜像拉取、多阶段、独立验证容器和收集钩子的实现。运行验证结果见 `VALIDATION.md`。
- **像素阈值**：按 Mesa llvmpipe 软件渲染、1280×800 屏幕标定。换渲染环境或分辨率后要重新校准。
- **GUI 交付原则上能被绕过**：用户看到的应用界面来自智能体自己的代码，智能体原则上可以改代码，让应用自己写入那项设置。En Croissant 另外要求桌面操作日志里有点击，但也不能完全排除这种做法。
- **固定坐标**：参考解的 GUI 交付按固定屏幕坐标点击。改了设置页布局，就要重新标定。
- **二值打分**：一个阶段只要有一项检查没过就是 0 分。每项检查的结果写在验收输出的 `report.json` 里，可以用来分析差在哪里。
