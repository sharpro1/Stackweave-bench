# 镜像构建与运维

## 构建

在隔离的 Linux amd64 或 arm64 Docker 构建环境中，从 `runtime/` 执行：

```sh
sh fetch-vscode.sh
sh build.sh
```

`fetch-vscode.sh` 使用微软官方版本化下载地址，校验 VS Code 1.144.0 的 SHA-256；若已有 `code.deb`，脚本会停止而不会覆盖。`build.sh` 同样验证哈希，并依次构建 `cua-handoff:base`、`:browser`、`:gnome`、`:coding` 和 `:agent`。

架构默认取 Docker daemon 的架构（Apple Silicon 上的 Docker Desktop 为 arm64），也可用 `TARGET_ARCH=amd64` 或 `TARGET_ARCH=arm64` 指定；两个脚本使用同一架构对应的包与哈希，见 `vscode-package.sh`。更换架构前先移走已有的 `code.deb`。原型试验只在 amd64 上运行过；arm64 镜像使用相同软件源，需单独验证。

构建默认使用 Docker 默认网络，可通过 `IMAGE_PREFIX` 使用唯一镜像前缀，通过 `BUILD_NETWORK` 配置 Docker build 的网络模式。检查目标标签是否已被其他团队使用，再运行构建。Debian 基础镜像和 apt 软件包未全部固定到 digest/版本，因此这是可重建的原型构建链，不是逐字节可复现或经过供应链认证的发行镜像。第三方包获取需要网络和软件源可用。

forward-1 原型使用独立 Docker daemon，而非系统 Docker；如需在该机器检查，必须显式指定其 Docker 二进制和 socket。不要重启 SSH、系统网络服务或执行宽泛的进程清理命令。

## 验证思路

不要在共享主机直接启动默认 host-network 测试容器：默认端口可能已被现有桌面占用。镜像已包含 `/home/desktop/workspace/hello.py`。服务默认只监听容器内 loopback，因此 `docker run -p` 不能直接访问。需要从宿主机访问时，设置 `CUA_BIND=0.0.0.0` 让 Agent API 和 noVNC 监听容器网络接口，并只把端口发布到宿主机 loopback：

```sh
docker run -d --name cua-desktop -e CUA_BIND=0.0.0.0 \
  -p 127.0.0.1:18004:8004 -p 127.0.0.1:16082:6082 cua-handoff:agent
```

VNC 和早期 API 仍只监听容器内 loopback。也可以在无外网的临时 Docker 环境运行新镜像，在**容器内**读取回环 API：

1. 先验证 Xvfb、GNOME Shell、VS Code 和两个 API 的进程状态。
2. 对 8004 的 `/v1/info` 检查尺寸，对 `/v1/screenshot` 检查 PNG 与实际图像内容。
3. 在专用测试桌面上执行鼠标、按键和截图闭环；不要触碰协作者的现有桌面。
4. 分别验证工作目录持久性、重启行为、资源限制和日志收集。

可从项目根目录对已连通的测试 API 运行只读检查：

```sh
python3 examples/smoke_api.py --url http://127.0.0.1:18004
```

此命令验证截图是 PNG 且尺寸与 `/v1/info` 一致，不验证图像内容、GUI 焦点、键鼠或模型操作。

`/v1/info` 只返回固定尺寸，不能单独证明显示器、窗口管理器或 API 操作均健康。入口脚本把多个组件放到后台，缺少完整的进程监督和级联失败处理；浏览器崩溃后主进程仍可能保持存活。noVNC 的 HTTP 200 也不能单独证明 VNC 会话可用。

模型调用可参考 `examples/codex/`。仅对一次性测试桌面使用，先设置服务地址与模型网关的环境变量；不要把密钥写入镜像、构建参数、配置文件或日志。该示例以环境变量传递 API key，并对日志中的精确 key 和 base URL 做替换；这不保证日志中不存在其他敏感信息。配置、轨迹和截图仍应视作私有数据。

## 重启和数据

桌面镜像的工作目录和应用配置默认处于容器文件系统。需要跨容器保留代码时，显式挂载独立工作目录；VS Code 配置、扩展及其他目录需要单独制定持久化策略。Codex 试验 workspace-write 沙箱和提示词限制不是严格的全系统读取或网络安全边界。

现有 forward-1 daemon 为临时独立进程，未安装为系统服务；宿主机重启后不会自动恢复。实际运行中桌面 API 的源码和入口脚本已写入现有容器，但该容器的重启自动启动路径没有单独验证。交接镜像构建和当前运行容器不是同一份不可变镜像，见 [验证记录](VALIDATION.md)。
