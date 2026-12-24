# 架构与接口

```text
Agent / Codex exec -- screenshot + GUI operations --> Desktop API
                                                         |
Browser -- noVNC --> websockify --> x11vnc ------------> X11/Xvfb
                                                         |
                                            GNOME Shell + VS Code + terminal
```

参考试验中 Codex 运行在本机 Mac，通过 SSH 隧道访问 forward-1 上独立的桌面容器。模型通过用户配置的 OpenAI 兼容 Responses 网关调用，截图作为图片输入。Agent 与桌面容器分离；并发任务要使用独立桌面和工作目录，避免鼠标、焦点和文件状态互相干扰。

## 运行时

- `runtime/agent_server.py`：控制 API，单进程串行处理 HTTP 请求，调用 `xdotool`，使用 Pillow `ImageGrab` 返回 PNG。
- `runtime/server.py`：早期桌面 API，负责 `/health`、`/screenshot` 等；它与 Agent API 是不同服务。
- `runtime/coding-entrypoint.sh`、`coding-session.sh`：启动 Xvfb、VNC/noVNC、GNOME Shell、VS Code 及两个 API。
- `runtime/codex-trial-entrypoint.sh`：独立试验容器启动方式；端口与日常 coding 桌面不同。
- `client/desktop_client.py`：E2B 风格的轻量客户端；`client/agent_tools.py` 提供工具 schema 和分发。

GNOME 使用私有会话 D-Bus 替代系统总线，提供可操作的图形界面；系统服务并不完整。VS Code 与 Chromium 目前均使用 `--no-sandbox`。桌面是 1280×800，坐标与 PNG 像素对应。

## Agent API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/v1/info` | 固定的宽、高及截图格式 |
| GET | `/v1/screenshot` | PNG 图片；这比 `/v1/info` 更能反映显示是否可抓取 |
| POST | `/v1/mouse/move` | `{ "x": 100, "y": 200 }` |
| POST | `/v1/mouse/click` | 可指定坐标、左右/中键及单击/双击 |
| POST | `/v1/mouse/drag` | 指定 `x1,y1,x2,y2` |
| POST | `/v1/mouse/scroll` | `amount` 正数向上，负数向下 |
| POST | `/v1/keyboard/write` | 可打印 ASCII；中文与换行暂不支持 |
| POST | `/v1/keyboard/press` | 单键或组合键，如 `{ "keys": ["ctrl", "a"] }` |
| POST | `/v1/keyboard/hold` | 按住单键或组合键一段时间后松开，如 `{ "keys": ["left", "space"], "duration_ms": 400 }`，时长 1–5000 ms |
| POST | `/v1/keyboard/down`、`/v1/keyboard/up` | 按下或松开键并保持该状态，用于按住一个键的同时点按另一个键，如 `{ "keys": ["d"] }` |

POST 要求 JSON，坐标及请求体有边界检查。该接口借鉴 E2B 的操作能力，**不实现 E2B SDK/协议兼容、沙箱创建、认证或多会话调度**。返回的 PNG bytes 要被模型适配层转为图片输入；base64 文本本身不是可视化输入。

日常 coding 容器的端口：Agent API 8004、早期 API 8002、noVNC 6082、VNC 5902。试验容器单独使用 8006、6086、5906。按实际容器启动参数检查端口，不要假设不同实例可以共享 host 网络端口。
