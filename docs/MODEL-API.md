# 项目共用模型 API

后续数据构建和模型运行共用项目根目录的 `.env.local`。它包含
`OPENAI_BASE_URL`、`ANTHROPIC_BASE_URL` 和共用的 `OPENAI_API_KEY`，
权限应为 `0600`，已从 Git 和 Docker 构建上下文中排除。公开的
`.env.example` 只提供字段示例，不含密钥。

两个端点的格式如下，实际地址只写在本地的 `.env.local` 里：

| 入口 | 环境变量 | 地址 |
| --- | --- | --- |
| Codex / OpenAI 协议 | `OPENAI_BASE_URL` | `https://YOUR-GATEWAY/v1` |
| Claude Code / Anthropic 协议 | `ANTHROPIC_BASE_URL` | `https://YOUR-GATEWAY` |

需要更换网关或 key 时只修改 `.env.local`。Claude Code 默认复用共用
key，并作为 `ANTHROPIC_AUTH_TOKEN` 传给子进程；不在文件内再复制一份。
也可单独设置 `ANTHROPIC_AUTH_TOKEN` 或 `ANTHROPIC_API_KEY`。

显式进程环境优先于文件配置；在每个来源内部，Codex 优先读取
`OPENAI_*`，其次读取兼容的 `TRIAL_MODEL_*`。Claude 的 key 按
`ANTHROPIC_AUTH_TOKEN`、`ANTHROPIC_API_KEY`、`OPENAI_API_KEY`、
`TRIAL_MODEL_API_KEY` 的顺序读取非空值；地址只读取
`ANTHROPIC_BASE_URL`，不从 OpenAI 地址推导。选择 Claude 时，子进程
只保留选中的 Anthropic 认证变量，并移除继承的 OAuth、Bedrock、Vertex、
Foundry 路由开关及 Bedrock bearer token，使该入口使用配置的网关。
文件解析仅支持字面的 `KEY=value`、引号和注释，不执行 shell 命令或变量展开。

从项目根目录检查配置（不发送请求，也不显示 key）：

```sh
python3 scripts/with_api.py --check
python3 scripts/with_api.py --provider anthropic --check
```

数据构建、生成或其他需要模型的脚本，通过共用入口启动：

```sh
python3 scripts/with_api.py -- python3 your_data_builder.py
python3 scripts/with_api.py --provider anthropic -- claude
```

默认子进程会收到 `OPENAI_API_KEY`、`OPENAI_BASE_URL` 和相同的
`TRIAL_MODEL_*` 别名；`--provider anthropic` 则注入 Claude 的地址与
认证变量。程序仍须使用这些环境变量；本入口不会修改程序中硬编码的
endpoint。新 Python 入口也可直接导入
`client.model_config.load_model_config`，Claude 配置通过
`load_model_config(provider='anthropic')` 读取。

`examples/codex/run.py` 已直接接入上述 loader，从任意工作目录启动都
会定位项目配置。Harbor 使用以下入口，默认 agent 为 Codex、模型为
`openai/gpt-6-astra`，其余选项转交 `harbor run`：

```sh
CUA_HARBOR_BASE_IMAGE=cua-local:agent python3 scripts/run_harbor.py \
  -p examples/harbor/tasks/cua-fullstack-taskboard -o jobs/fullstack-model \
  -n 1 -k 1 --delete -y
```

Codex 分支将网关写入 `.local/harbor-provider.toml`，配置里只有
`env_key = "OPENAI_API_KEY"`，没有实际 key；key 经进程环境提供。
入口设置模型网关的 agent 阶段网络白名单，不改变任务本身的网络策略。
首次安装 Codex 所需的 npm/下载网络仍由 Harbor 环境负责配置。
`-m` 可选择其他模型；provider config 由入口统一管理。

Claude Code 使用独立分支，不生成 Codex 配置。必须用 `-m` 指定网关
支持的实际模型 ID；该 ID 原样传给 Claude，不自动加减 `anthropic/` 前缀：

```sh
CUA_HARBOR_BASE_IMAGE=cua-local:agent python3 scripts/run_harbor.py \
  -a claude-code -m '<网关支持的 Claude 模型 ID>' \
  -p examples/harbor/tasks/cua-fullstack-taskboard -o jobs/fullstack-claude \
  -n 1 -k 1 --delete -y
```

Harbor 0.24.0 会把宿主机 `ANTHROPIC_AUTH_TOKEN` 自动改名为
`ANTHROPIC_API_KEY`。本入口为 token 认证加入字面的环境变量引用
`ANTHROPIC_AUTH_TOKEN=${ANTHROPIC_AUTH_TOKEN}`，并将 agent 的
`ANTHROPIC_API_KEY` 设为空，保持 Bearer 认证。启动器参数和生成的
配置不包含实际 key。未选中的认证字段使用带空默认值的变量引用，避免
Harbor 将空字符串序列化为脱敏占位值后影响恢复运行。

启动器设置 `PYTHON_DOTENV_DISABLED=1`，禁止 Harbor 再次自动加载当前
目录的 `.env.local`，以免覆盖已选定的认证方式或给控制运行重新注入
凭证。此入口不接受 `--env-file`；额外配置通过进程环境传入。

Harbor 自身的 Docker backend 仍会将 exec 环境
转换为 Docker 子进程的 `-e KEY=VALUE` 参数；这一上游行为不属于本
启动器的密钥隔离保证。

Oracle / no-op 控制无需模型凭证，可以继续使用原来的 `harbor run`，
或给本入口加 `-a oracle` / `-a nop`；后两种情况下不读取本地 key，
并清除继承环境中的 OpenAI、Anthropic 和 Claude OAuth key。

桌面 Docker 镜像构建本身不需要模型 API，`runtime/build.sh` 保持原有
方式。不要把 key 放入 Dockerfile 的 ARG/ENV 或任务文件；数据作者与
模型运行进程在宿主机读取共用配置即可。

2026-11-09 配置验证已完成：两个端点、本地共用 key、进程环境覆盖、
旧变量兼容、错误信息脱敏、通用子进程和 Harbor 两个 agent 分支均通过。
使用假凭证调用已安装 Harbor 0.24.0 的实际 AgentFactory，确认两种
Claude 认证方式在 AgentConfig 序列化后仍可正确恢复，保存的配置只含
变量引用；同时验证重复 dotenv 加载已禁用。检查确认 `.env.local`
权限为 `0600`，受 Git/Docker 忽略规则保护，公开项目文件中没有实际
key。本轮验证没有执行模型生成或新的模型 benchmark trial。
