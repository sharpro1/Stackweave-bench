# Codex 桌面试验示例

该示例使用 `codex exec`、截图和 GUI 接口，面向专门为试验准备的一次性桌面。**运行它会移动鼠标、输入文本、修改桌面工作区中的 `hello.py` 并执行代码**；不要对日常桌面运行。

前提：具有可访问的桌面 Agent API、安装了 Codex CLI、模型网关支持 Responses 和图片输入，且测试桌面已打开 VS Code 中的 `/home/desktop/workspace/hello.py`。随包任务说明使用 1280×800 桌面和英文 UI；其他布局、焦点或首次启动弹窗可能导致结果不同。

可用 `runtime/build.sh` 生成的镜像启动专用试验桌面。镜像已包含 `hello.py`。`CUA_BIND=0.0.0.0` 让 Agent API 和 noVNC 监听容器网络接口，端口只发布到宿主机 loopback：

```sh
docker run -d --name cua-trial -e DISPLAY=:106 -e CUA_BIND=0.0.0.0 \
  -p 127.0.0.1:18006:8006 -p 127.0.0.1:16086:6086 \
  --entrypoint /bin/sh cua-handoff:agent /app/codex-trial-entrypoint.sh
```

浏览器打开 `http://127.0.0.1:16086/vnc.html` 可观察桌面。API 无认证，不要把端口发布到 `0.0.0.0`。若桌面在远端主机，改用 SSH 隧道转发 8006。

脚本会自动读取项目根目录 `.env.local` 中的 `OPENAI_BASE_URL` 和 `OPENAI_API_KEY`；也兼容显式设置 `TRIAL_MODEL_BASE_URL` 和 `TRIAL_MODEL_API_KEY`。共用配置说明见 [项目模型 API](../../docs/MODEL-API.md)。然后运行：

```sh
python3 run.py --run-dir ./runs/example-01 --desktop-url http://127.0.0.1:18006 --model gpt-6.1-sol
```

`./runs` 必须预先存在，`example-01` 必须不存在。默认超时 480 秒；可使用 `--timeout` 修改，最大 3600 秒。示例通过进程环境传递 key，配置文件只含环境变量名与 base URL；运行目录为私有用途，不应直接分享。截图、终端输出、操作轨迹和网关错误可能包含敏感信息，日志替换不构成完整脱敏保证。

模型通过 `gui.py` 调用桌面 API，脚本保留动作及截图。`task.txt` 的“只通过 GUI”要求是提示词约束，`workspace-write` 和允许网络的配置不能替代隔离执行环境。不要让桌面或 Agent 接触重要凭据、敏感工作区或不受信任内容。

此示例是根据已通过试验整理的可配置版本；原始试验使用本机专用 runner。参数化 runner 不能仅凭源代码就视为经过真实模型回归测试。
