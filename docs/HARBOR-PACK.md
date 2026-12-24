# CUA Harbor 三题包 v2

本包整理自 `cua-harbor-pack-v1`，包含以下三道单阶段题。任务说明、参考解和评分契约沿用 v1；调整集中在环境构建、目录布局和交付校验。

| 任务目录 | 内容 | 导入要求 |
| --- | --- | --- |
| `cua-code-fix-tests` | 在桌面开发环境修复 Python 单元测试失败 | 无 |
| `cua-fullstack-taskboard` | 完成优先级功能及 API、UI、CLI、数据库迁移和回归 | 无 |
| `cuaswe-2048-seeded-restart-parity` | 修复 2048 按住方向键重启时的状态差异 | 必须先导入固定版本的 CUA-SWE 资产 |

旧包的 `cua-code-fix-tests/environment/docker-compose.yaml` 含有 `build.network: none`，与收到的 `Compose build fields are not supported by BuildRequest: network` 报错对应。本地没有复现交付平台的 `BuildRequest` 适配层；v2 移除了任务级 Compose 文件，每题仅通过 `environment/Dockerfile` 构建。

每题 Dockerfile 从公共 Debian 基础镜像构建完整桌面，构建上下文内包含所需运行时源文件。无需执行 `base-image/build.sh`，无需预建 `cua-handoff:*` 镜像，也无需设置 `CUA_HARBOR_BASE_IMAGE`。首次构建仍需要下载系统软件、经过 SHA-256 校验的 VS Code，以及适用题目的 Playwright 浏览器。VS Code 下载支持有次数上限的断点续传，只有校验通过的安装包才进入安装步骤。

三题均使用 `schema_version = "1.4"`；首次镜像构建预算统一为 2400 秒。智能体、评分器时限及运行时网络策略沿用 v1，构建缓存可供其他题复用。

```text
cua-harbor-pack-v2/
├── README.md
├── SHA256SUMS
├── VALIDATION.md
├── validation.json
├── tools/
│   ├── import_cuaswe.py
│   └── validate_harbor_pack.py
└── tasks/
    └── <task-id>/
        ├── instruction.md
        ├── task.toml
        ├── environment/
        │   ├── Dockerfile
        │   ├── runtime/
        │   └── ...
        ├── solution/solve.sh
        └── tests/test.sh
```

`instruction.md` 是导入后 2048 题才具备的文件。沿用 v1 的分发边界：上游游戏快照、私有服务、评分器、补丁和任务说明由接收方从固定上游版本导入。未导入时，2048 目录不是完整可评测任务，Harbor 可能直接跳过它，因此评测前必须通过严格完整性检查。

## 准备与导入

静态校验器需要 Python 3.11+；Harbor 0.24.0 需要 Python 3.12+，环境运行需要 Docker。运行时配方支持 Linux amd64/arm64；实际验证的平台、命令和结果以本包 `VALIDATION.md`、`validation.json` 为准，不能由配方支持推断两种架构都已实测。

以下命令均从解压后的题包根目录运行。先核对交付文件：

```sh
shasum -a 256 -c SHA256SUMS
python3 tools/validate_harbor_pack.py . --allow-unimported
```

准备上游仓库并固定提交；如果已经持有该版本的完整 checkout，可直接使用其路径：

```sh
git clone https://github.com/kingofspace0wzz/cua-swe.git /tmp/cua-swe-pinned
git -C /tmp/cua-swe-pinned checkout ace4d97336ba735013f5288d348426efcd6356c4

uv run --no-project --with pyyaml python tools/import_cuaswe.py \
  --upstream /tmp/cua-swe-pinned \
  --task cuaswe-2048-seeded-restart-parity

uv run --no-project --python 3.12 --with harbor==0.24.0 \
  python tools/validate_harbor_pack.py . --harbor
```

导入器校验上游提交及清单中的资产摘要。`--allow-unimported` 只用于检查尚未导入的分发包；正式评测不得带此参数。默认校验遇到缺失资产会失败；`--harbor` 额外检查任务加载，需要校验器与 Harbor 使用同一个 Python 环境（仅 PATH 中有 Harbor 命令并不足够）。`SHA256SUMS` 记录原始分发文件，导入资产另由导入器核验。

## 运行对照与模型

先完成上述导入和严格校验，再运行全部三题。输出路径使用绝对路径，避免相对日志挂载路径在 Docker 后端产生歧义：

```sh
harbor run -p tasks -a oracle -n 1 -k 1 \
  -o "$PWD/jobs/oracle" --delete -y

harbor run -p tasks -a nop -n 1 -k 1 \
  -o "$PWD/jobs/nop" --delete -y
```

oracle 预期奖励为 1，nop 预期奖励为 0；这属于验收预期，实际结果见验证报告。只运行一题时，将 `-p tasks` 替换为 `-p tasks/<task-id>`。

模型使用普通 Harbor agent 配置。以下以 Codex 为例，模型名和外部配置文件路径需替换为评测方实际设置。凭据通过运行环境提供，不写入题目、Dockerfile、命令参数或归档：

```sh
harbor run -p tasks -a codex -m openai/YOUR-MODEL \
  --ak config=/absolute/path/to/codex.toml --ak version=0.165.0 \
  --allow-agent-host YOUR-GATEWAY-HOST \
  --allow-environment-host deb.debian.org \
  --allow-environment-host raw.githubusercontent.com \
  --allow-environment-host nodejs.org \
  --allow-environment-host registry.npmjs.org \
  -n 1 -k 1 -o "$PWD/jobs/model" --delete -y
```

Taskboard 保留 v1 的 loopback 网络 allowlist。上述域名是 Codex 安装源的示例，`--allow-agent-host` 放行实际模型网关；使用其他 agent、安装镜像或网关时，应按实际依赖配置。镜像构建所需网络与任务运行时网络是两个阶段。

任务环境依赖 Dockerfile `ENTRYPOINT` 启动桌面及本地服务，也依赖 `task.toml` 的 healthcheck 和指定用户运行。接入其他执行后端时，需要确认这些行为得到支持；标准目录和纯 Dockerfile 不代表已经验证所有云端执行平台。

## 评分与产物

评分逻辑与 v1 一致：fix-tests 校验测试文件未修改及可见、隐藏测试结果；Taskboard 在副本上检查 API、迁移、CLI、数据库以及真实浏览器中的优先级创建、筛选和完成切换；2048 继续采用上游补丁评分及截图使用证据检查。Taskboard 的浏览器行为检查没有降为静态 HTML 检查。

Harbor 结果及 verifier 奖励写入各 trial 的输出目录；GUI 动作、截图和桌面录像位于 agent 日志中。产品评分不证明智能体遵守了全部 GUI 操作限制，过程结论需结合轨迹审查。对照运行不需要模型凭据。

## 从源仓库重新生成

维护者在 `ab-eva-cua` 仓库根目录运行：

```sh
uv run --no-project --python 3.12 python scripts/build_harbor_pack.py \
  --output deliverables/cua-harbor-pack-v2
```

这条命令用于生成交付包；输出目录必须尚不存在（已有包可改用新目录名）。接收方直接使用解压后的 `tasks/` 和 `tools/` 即可。重新生成后的验证状态以新包中的报告为准，不继承旧包的运行结论。
