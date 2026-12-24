# CUA-StackWeave Harbor 题包 v1

<!-- tasks:begin -->
（题目表由 scripts/build_stackweave_pack.py 按收录的题目生成。）
<!-- tasks:end -->

## 目录结构

```text
cua-stackweave-pack-v1/
├── README.md  MANIFEST.json  SHA256SUMS  VALIDATION.md  validation.json
├── tools/
│   ├── validate_stackweave_pack.py
│   └── k8s-root-sim.compose.yaml
└── tasks/<task-id>/
    ├── task.toml                  # schema 1.4，[[steps]] 多阶段
    ├── task_spec.json  README.md
    ├── environment/
    │   ├── Dockerfile             # 自包含：桌面阶段 + Playwright 阶段 + 题目阶段
    │   ├── runtime/               # 桌面运行时文件和 cua-as-desktop
    │   ├── workspace/             # S0 代码与数据
    │   └── ...
    └── steps/<stage>/
        ├── instruction.md
        ├── solution/solve.sh
        └── tests/test.sh
```

## 针对 Kubernetes 平台的改动

和 `cua-harbor-pack-v2` 一样，每题只通过 `environment/Dockerfile` 构建，没有任务级 Compose 文件，也不依赖本地父镜像：Dockerfile 先从 `debian:bookworm-slim` 构建桌面（与 v2 相同的 `cua-desktop` 阶段），再加一层固定版本的 Playwright（`cua-evolution` 阶段），题目阶段从它开始。

Kubernetes 后端会以 root 启动任务容器（`runAsUser: 0`，忽略镜像的 `USER desktop`），不指定用户的钩子也以 root 执行，智能体则用 `su desktop` 执行。源任务在 Docker 下所有进程都是 desktop，换到这种启动方式后会出现以下问题，本包逐项处理：

| 现象（以 root 启动源任务镜像时） | 本包的处理 |
| --- | --- |
| 应用、数据库、桌面都由 root 启动；PostgreSQL 的 `pg_ctl` 拒绝以 root 运行，使用 PostgreSQL 的题应用起不来，健康检查超时 | entrypoint 开头检测到 root 时用 `setpriv` 切换为 desktop，再启动桌面和应用 |
| 应用进程和它写的文件（数据库、日志、密钥）属于 root；智能体和参考解以 desktop 运行，无法重启应用、改数据库，`pkill` 报 `Operation not permitted` | 同上，应用及其文件都属于 desktop |
| 各阶段的健康检查以 root 启动轨迹录制，desktop 用户执行的收集钩子停不掉录制进程 | 健康检查经 `/usr/local/bin/cua-as-desktop` 以 desktop 启动录制 |
| 未指定用户的验证器以 root 运行，验证器里的 `initdb`/`pg_ctl` 拒绝 root，停止 entrypoint 应用的方式也依赖同一用户 | `task.toml` 的 `[verifier]` 设为 `user = "desktop"` |
| VS Code 以 root 运行时要求 `--user-data-dir` | 各题的 `task-session.sh` 已带 `--user-data-dir` 和 Chromium 的 `--no-sandbox`；切换用户后不再需要，保留作兜底 |

切换用户需要容器保留 `CAP_SETUID`/`CAP_SETGID`，这和 Harbor 用 `su` 切换智能体用户的要求相同。若平台去掉了这两项能力，`cua-as-desktop` 会打印警告并以 root 继续运行。

题面、参考解、验证器、智能体和验证器时限、资源、运行时网络策略与源任务一致。构建时限至少为 3600 秒，因为桌面阶段不再预先构建。每题的具体差异记录在 `task_spec.json` 的 `platform_pack` 字段。

## 平台需要支持的 Harbor 功能

v2 的三道题都是单阶段、共享验证环境，本包另外用到下面这些 Harbor 0.24 功能。平台适配层若有不支持的项，题目无法按设计运行：

- `[[steps]]` 多阶段，各阶段独立的 `instruction.md`、`solution/` 和 `tests/`；`multi_step_reward_strategy = "final"`。
- `[verifier] environment_mode = "separate"`：每个阶段用同一 Dockerfile 再起一个验证容器，按 `[[artifacts]]` 把 `/home/desktop/workspace` 传过去。
- `[[steps.verifier.collect]]` 收集钩子（`user = "desktop"`），在验证前录制停止、导出数据库快照、交接种子数据和密钥。
- 每个阶段的 `[steps.healthcheck]`，以及各阶段单独的 `[steps.verifier] timeout_sec`。
- `network_mode = "allowlist"`，运行时只放行 `127.0.0.1` 和 `localhost`（与 v2 的 Taskboard 相同）；运行模型时另需放行模型网关。

资源要求见上面的题目表。镜像较大（本地构建 4.6–8 GB），验证容器每个阶段都要重新启动一次。

## 构建与网络

首次构建需要访问 Debian 源、Docker Hub（`debian`、`node`、`golang`、`php`、`python` 等官方镜像）、`ghcr.io`（uv）、`oven/bun`、PyPI、npm、Go 模块代理和 VS Code 下载地址；镜像建成后，运行和评分都不需要外部网络。工具链镜像用标签引用，没有固定摘要，日后重建可能拿到更新的小版本。

## 校验与本地运行

静态检查需要 Python 3.11+；`--harbor` 额外调用 Harbor 自身的任务解析，需要在装有 Harbor 0.24.0 的 Python 环境里运行。从题包根目录：

```sh
shasum -a 256 -c SHA256SUMS
python3 tools/validate_stackweave_pack.py .
uv run --no-project --python 3.12 --with harbor==0.24.0 python tools/validate_stackweave_pack.py . --harbor
```

用 Docker 后端运行对照（oracle 预期每阶段奖励 1，nop 预期 0），输出路径用绝对路径：

```sh
harbor run -p tasks/cua-evo-game2048-001 -a oracle -n 1 -k 1 -o "$PWD/jobs/oracle" --delete -y
harbor run -p tasks/cua-evo-game2048-001 -a nop -n 1 -k 1 -o "$PWD/jobs/nop" --delete -y
```

要在本机复现 Kubernetes 的 root 启动，在 job 配置里加上 `tools/k8s-root-sim.compose.yaml`（Harbor 只把它用于智能体环境）：

```yaml
# k8s-root-sim.job.yaml
environment:
  type: docker
  extra_docker_compose: [/absolute/path/to/tools/k8s-root-sim.compose.yaml]
```

```sh
harbor run -c k8s-root-sim.job.yaml -p tasks/cua-evo-game2048-001 -a oracle -n 1 -k 1 -o "$PWD/jobs/oracle-root" --delete -y
```

运行模型时，多阶段会话应使用支持恢复会话的 agent 并加 `--resume-trajectory`，否则每个阶段换新会话，结果需单独标注。凭据通过运行环境提供，不写入题目。

## 已知限制

本地只验证过 Docker 后端 + Linux arm64，没有在 Kubernetes 集群和 amd64 上实跑。上面的 root 启动问题是用 Docker 以 root 启动同一镜像复现并验证修复的，平台适配层的其他差异（构建方式、镜像拉取、多阶段和独立验证容器的实现）无法在本地覆盖。运行验证结果见 `VALIDATION.md`。
