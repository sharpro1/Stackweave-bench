# CUA-SWE 全量任务调研：本项目环境的缺口

## 摘要

本文逐个检查了 CUA-SWE 全部 105 个任务的环境需求，并与 ab-eva-cua 当前的 Docker 桌面环境对比。上游是 kingofspace0wzz/cua-swe，提交 `ace4d97`。

**结论：**
- **可直接跑**：21 个任务（A 层）可以套用已经跑通的 Game 任务模板，不需要新的基础设施。
- **补一个通用模板就能跑**：49 个任务（B 层），即全部 Web 和 DevOps 任务中不依赖 WebGL 的那些，缺的是一个能处理 npm 依赖、Node 版本、自定义视口和隐藏服务的通用任务模板。
- **需要 GPU**：15 个任务（C 层）离不开 WebGL。没有 GPU 也能运行，但游戏时间会被拉长到原来的 5–10 倍，结果没法和论文比较。
- **需要另做运行时**：20 个任务（D 层）全是 Mobile，要另外搭一套移动场景运行时。
- **已覆盖**：目前 2 个任务。2048 跑了一次 Codex + gpt-6-astra，通过；Captain Callisto 只跑了 oracle 和 nop 对照。

比"任务能不能跑"更大的缺口在评测协议上。CUA-SWE 的成功判定是 S = P × U：
- P 看补丁对不对，我们已经实现。
- U 看轨迹是否合规，靠 bubblewrap 沙箱隔离加上 strace 审计 agent 的每一次进程执行。这一层我们没有，现在只能检查截图有没有真的被看过。在这个缺口补上之前，我们的结果只能当作 P 的估计，不能当作论文里的 S。

---

## 1. 方法

1. 用脚本读取每个任务的 `task.yaml`（Mobile 是 `task.json`）、`runtime-contract.yaml`、`package.json` 和 `package-lock.json`、评分器源码以及应用源码，统计以下几类信息：
   - 运行时和启动方式：安装与启动命令、视口、时间与动作预算；
   - 依赖：npm 包数量、Node 版本下限、构建工具链；
   - 隐藏服务的形态；
   - 评分器使用的浏览器能力。
2. 自动统计结果中我人工核实过两类：
   - **WebGL 是否真的必需**：只在源码里搜索容易误判，所以在无头 Chromium 里实际加载了 Boxel、Astray 和 Fabric，记录页面运行时创建的画布上下文类型。
   - **Node 版本下限**：从每个锁文件里取出所有依赖包 `engines.node` 中要求最高的值。
3. 第 4 节的验证数据来自之前实际跑过的 2048 和 Captain Callisto 两个任务，见 `evidence/CUASWE-2048-REPRO.md` 和 `evidence/CUASWE-CALLISTO-BUILD.md`（运行记录随样例题目移出本仓库）。

**局限**：除这两个任务外，其余 103 个任务都没有实际搭建运行，结论来自对定义和源码的静态分析，可能还有遗漏的运行时问题。

**复现**：统计脚本在 [examples/harbor/scripts/cuaswe_survey/](../examples/harbor/scripts/cuaswe_survey/)。先运行 `survey.py <上游仓库> survey.json`，再运行 `coverage.py survey.json coverage.json`，就能得到第 3 节的分层计数。

---

## 2. CUA-SWE 的评测体系

### 2.1 没有统一环境

CUA-SWE 不提供共享的桌面镜像，每个任务自带一套运行配置。各领域共享的只有宿主机运行时和评测程序，详见 [CUASWE-ENVIRONMENTS.md](CUASWE-ENVIRONMENTS.md)。

| 领域 | 任务数 | 评测程序 | 浏览器接入方式 | 观察方式 |
| --- | ---: | --- | --- | --- |
| Web | 36 | `scripts/frozen_web/.../run_clean_ablation.py` | Playwright 页面 | 只给截图 |
| Game | 29 | `scripts/run_game_clean_ablation.py` | Playwright 页面 | 只给截图 |
| DevOps | 20 | `scripts/run_clean_ablation.py`（TaskBundle） | Playwright 页面 | 只给截图 |
| Mobile | 20 | `scripts/run_mobile_evaluation.py` | 自有的原生运行时，内部仍是 Chromium | 只给截图 |

### 2.2 动作接口

| 操作 | Web / Game / DevOps | Mobile | 本项目 |
| --- | --- | --- | --- |
| 截图 | `observe` | `screenshot` | `screenshot` |
| 点击 | `click(x,y)` | `click` | `click` |
| 输入文本 | `type` | `type` | `write`，只支持 ASCII |
| 按键 / 组合键 | `press` | `press` | `press` |
| 按住键 | `key_hold(keys, ms)` | — | `hold`，另有 `keydown` 和 `keyup` |
| 滚轮 | `scroll(x,y,dx,dy)` | `scroll` | `scroll(amount)`，只能纵向滚，没有坐标和像素量 |
| 拖拽 | `drag(p,p',steps)` | `drag` | `drag(x1,y1,x2,y2)`，不能设步数 |
| 分段拖拽 | `drag_start`、`drag_move`、`drag_end` | — | **没有** |
| 长按 | — | `long_press` | **没有**，只能用鼠标按下再等待来模拟 |
| 改视口大小 | `resize(w,h)` | — | **没有**，桌面固定为 1280×800 |
| 浏览器前进 / 后退 | `back`、`forward` | `reload` | 只能用 `press alt left` 和 `press f5` 代替 |
| 等待 | `wait(ms)` | — | `wait` |

### 2.3 评分

论文附录 A.1 定义：Si = Pi × Ui。
- **Pi（补丁正确性）**：在干净的工作区里应用补丁，跑隐藏测试；测试同时检查目标行为、已有功能是否保留，以及改动是否超出允许范围。
- **Ui（轨迹合规）**：agent 只能用分配给它的接口，并且要满足所在领域对观察证据的要求。截图要求按领域不同：
  - Web 和 Mobile：截图必须被模型看过；
  - DevOps：通过执行记录来核实截图；
  - Game：截图使用情况只记录，不计入成功判定。

官方用三种手段保证 U：
- bubblewrap 沙箱，并在运行前探测受保护文件是否真的读不到；
- strace 记录 agent 的每一次进程执行，事后扫描是否调用了浏览器自动化、curl、嵌套模型、npm install 等；
- 截图和 `view_image` 调用一一对应。

---

## 3. 全部任务按需求分层

| 层级 | 含义 | Web | Game | DevOps | Mobile | 合计 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | 套用现有 Game 模板即可：桌面 Chromium、Python 或 Node 隐藏服务、无需 GPU | — | 21 | — | — | 21 |
| B | 需要通用 Web/DevOps 模板：`npm ci`、指定 Node 版本、自定义视口、Node 隐藏服务 | 29 | — | 20 | — | 49 |
| C | 需要 WebGL：没有 GPU 能跑但时间失真，要可比结果就需要 GPU 主机 | 7 | 8 | — | — | 15 |
| D | 需要移动运行时：400×800 手机场景、`long_press`、`build.sh` 构建 | — | — | — | 20 | 20 |

**C 层具体包括：**
- MapLibre 共 7 个 Web 任务：用 WebGL 渲染地图，评分器还会合成触摸事件。
- Captain Callisto 共 7 个 Game 任务：用 WebGL 渲染，用 Closure Compiler 构建，构建需要 Java 17。
- Astray 1 个 Game 任务：基于 Three.js 的 `experimental-webgl`。

**容易误判的两类任务：**
- **Fabric 共 9 个 Web 任务**：vendored 的 `fabric.mjs` 里有 WebGL 代码，但那只是可选的滤镜后端。实际加载页面时只创建了 2D 画布上下文，所以归入 B 层。
- **Boxel 共 5 个 Game 任务**：EaselJS 带有 WebGL 渲染路径，但实际运行时只用 2D 画布，归入 A 层。

逐个任务的分层结果见附录。

---

## 4. 缺口清单

按"影响的任务数 × 对结果可信度的影响"排序。

### G1. 轨迹合规检查（U）不完整：影响全部 105 个任务

| 官方做法 | 本项目现状 |
| --- | --- |
| bubblewrap 隔离 agent，运行前先验证受保护文件确实读不到 | agent 以 `desktop` 用户运行在任务容器里，与评分器、隐藏服务共用一个文件系统和网络命名空间。目前只靠文件权限把隐藏服务的源码挡在外面 |
| strace 审计每一次进程执行：是否调用浏览器自动化、本地 HTTP、嵌套模型、联网安装 | 只扫描事后的 Codex 命令日志，模型通过 Python 子进程等间接方式发起的调用会漏掉 |
| 68 个任务带 `runtime-contract.yaml`，其中 59 个明确写着 `direct_loopback_http_allowed: false` | 只是提示词里的一条规则。agent 和应用在同一个 loopback 上，技术上能直接请求 `127.0.0.1:4394` |
| Web 和 Mobile 要求截图必须被看过 | 已实现（`score.py`），但没有按领域区分规则 |

**建议：**
1. 把 agent 移到单独的容器里，只给它挂载工作区，通过网络访问桌面 API。这样 agent 就碰不到应用端口和评分文件，也不再需要 bubblewrap。
2. 用 strace，或 eBPF / `auditd`，记录 agent 容器里的所有 exec。
3. 按领域实现 U 的判定规则。

### G2. 没有通用的 Web/DevOps 任务模板：影响 49 个任务（B 层）

现在每接入一个任务，都要手写 Dockerfile、启动脚本、`test.sh` 和 `task.toml`。B 层任务的形态大体相同，可以写一个模板，由导入脚本根据 `task.yaml` 和 `runtime-contract.yaml` 自动生成。模板需要覆盖以下几点：

| 需求 | 数据 | 现状 |
| --- | --- | --- |
| `npm ci` 安装依赖 | 全部 36 个 Web 任务都需要；锁文件最大的 Handsontable 有 2726 个包，MapLibre 有 1032 个 | Callisto 模板已经会在构建镜像时跑 `npm ci` |
| Node 版本 | 8 个任务的依赖要求 Node 22.22 以上（7 个 MapLibre 的 jsdom 30，以及 Handsontable），5 个要求 20.19 以上（rolldown、@napi-rs）；其余 72 个任务用 Node 18 就够 | 镜像里只有 Debian 自带的 Node 18。官方对 Web 和 DevOps 一律用 Node 22.22.2+ |
| 平台相关的二进制包 | 15 个任务用 esbuild，7 个用 sharp，都需要 linux-arm64 的预编译包；Callisto 的 Closure Compiler 在 arm64 上没有原生包，会自动退回 Java 版 | 已经确认 Closure Compiler 走 Java 版能工作；esbuild 和 sharp 没测过 |
| 自定义视口 | Web 有 6 种视口，Game 有 4 种 | 桌面固定 1280×800，Chromium 全屏 kiosk 模式 |
| 隐藏服务 | 68 个任务带隐藏服务：Web 27 个（Node）、DevOps 20 个（18 个 Node，2 个通过 `PORT` 变量启动的 Node）、Game 21 个（18 个 Python、3 个 Node） | 只为 2048 的 Python 服务做过隔离 |
| 端口 | 每个任务固定一个启动端口，DevOps 还要求每次运行分配空闲端口 | 端口写死在模板里 |
| 构建后才能看到改动 | 20 个 Web 任务的启动命令包含构建步骤（`node build.mjs` 或 `npm run build`），7 个 MapLibre 任务在安装阶段构建；Game 的 12 个 `npm run dev` 任务和 6 个只有 `npm run build` 的任务也一样 | Callisto 模板已经处理：提示 agent 改完先构建，评分前也重新构建 |

### G3. 动作接口缺几样：影响 Web 和 Mobile 中的若干任务

| 缺的动作 | 需要它的任务 | 依据 |
| --- | --- | --- |
| 分段拖拽，并能控制步数 | Fabric 9 个（任务要求"抓住某个边再拖动"）、MapLibre 7 个（拖拽地图）、Mobile 11 个 | 14 个 Web 评分器用了 `mouse.down` 和 `mouse.up`，6 个用了带步数的 `mouse.move` |
| 带坐标和像素量的滚轮 | MapLibre 用滚轮缩放，有 6 个 Web 评分器用了 `mouse.wheel`；9 个 Mobile 评分器也用了 | 我们的 `scroll` 只发送滚轮刻度，不能指定位置 |
| 改视口大小 | `web.responsive-masonry-overlap.001` 要求在宽、中、窄三种宽度下来回切换 | 官方有 `resize(w,h)` |
| 长按 | Mobile 20 个 | 官方移动运行时提供 `long_press` |
| Shift+点击 | JupyterLab | 可以用 `keydown shift` 加 `click` 再加 `keyup shift` 组合实现；需要验证 xdotool 发出的修饰键状态能否被页面正确识别 |
| 非 ASCII 文本输入 | 目前没发现任务需要 | `write` 只支持 ASCII，暂时不影响 |

**触摸手势**：MapLibre 的评分器会合成双指 `TouchEvent`，但任务页面本身提供了用鼠标驱动的"演示"按钮，例如 `Move and zoom`、`Move 1–3`、`Release`。所以 agent 只用鼠标也能复现问题，不需要真正的触摸输入。

### G4. WebGL 没有 GPU：影响 15 个任务（C 层）

数据见 [CUASWE-ENVIRONMENTS.md](CUASWE-ENVIRONMENTS.md)。Captain Callisto 在 CPU 渲染下只有 3–7 FPS，游戏时间流速是真实时间的 0.1–0.2 倍。评分器按游戏时间判定，所以 P 的结论仍然正确，但每个检查点只给 8 秒真实时间，CPU 一紧张就会超时：并发跑时，oracle 得了 0 分。agent 侧更严重：它按真实时间按键，按 600 ms 在游戏里只相当于约 0.1 秒。

**建议：** C 层任务放到有 GPU 的 Linux 主机上跑，并把评分并发度固定为 1。MapLibre 的地图画布比 Callisto 的 1920×1080 小得多：6 个任务是 600×480，pinch 任务是 200×200，而且地图只在交互时重绘，不像游戏每帧都渲染，CPU 渲染的负担可能小一些。可以先在本机试一个 MapLibre 任务，确认它的帧率是否够用。

### G5. Mobile 运行时：影响 20 个任务（D 层）

Mobile 的形态和其他三个领域不同：
- 任务描述用的是 `task.json`，没有 `runtime-contract.yaml`；
- 场景固定为 400×800、像素比 1、`en-US`、UTC，状态模式是 `reset_to_scene`；
- 应用通过 `public/build.sh` 构建到 `dist/`，构建时间上限 20 秒；
- 评分用 `protected/setup.py`、`fixture.json` 和 `verifier.py`；
- 每个任务都带对照补丁，包括 gold、alternative、partial 以及若干特定错误类型，运行前要先验证这些对照。

截图对 Mobile 特别关键：code-only 条件下所有模型都是 0 分，因为需求只出现在应用里的图纸和记录中。这一层可以照官方的 `public_mobile.py` 接口实现，也可以在桌面上开一个 400×800 的 Chromium 窗口来模拟。两种方式都需要补上 `long_press`、分段拖拽和 `reload`。

### G6. DevOps 每次评分都要重启服务：影响 20 个任务

DevOps 的评分器（`browser_check.py`）每测一个变体都会重新启动一遍隐藏服务和应用。变体分为可见的 `visible`，以及 `hidden`、`hidden-order`、`hidden-range` 等隐藏变体。也就是说，评分时要能用不同参数（`--profile`）启动服务，而且每次运行要分配空闲端口。我们现在的 `test.sh` 只启动一次服务。这类任务的评分器自己就能拉起服务，需要确认的是，在我们的容器里它找得到 `node` 和服务的入口文件。

### G7. 基线 agent 和实验条件不一致：影响可比性

| 项目 | 论文 | 本项目 |
| --- | --- | --- |
| GPT-6 Astra 的运行方式 | `api-gpt6-astra`：自带的 Responses 循环，只有 `shell`、`view_image`、`finish` 三个工具 | Codex CLI 0.165.0。工具更多，提示词和上下文管理也不同 |
| Codex 系统 | `codex-gpt56-sol`：Codex CLI 0.146.0（Mobile 用 0.155.1），模型是 gpt-5.6-sol，只跑 CUA 条件 | 用的是 gpt-6-astra，论文里没有这个组合 |
| 推理强度 | Game：medium；Mobile：high | medium |
| 尝试次数 | Game 每个条件 3 次，其他领域 1 次 | 1 次 |
| code-only 对照 | 每个任务都有 | 没有 |
| 预算 | 时间、步数、GUI 动作次数、测试运行次数 | 只限制时间 |

论文中 GPT-6 Astra 的 pass@1 结果：

| 领域 | code-only | CUA |
| --- | --- | --- |
| Web | 10/36 | 24/36 |
| Game | 5/29 | 11/29 |
| DevOps | 0/20 | 16/20 |
| Mobile | 0/20 | 11/20 |

要和这些数字比较，需要按 `run_provider_agent.py` 的方式实现一个只有三个工具的 agent，并同时跑 code-only 对照。

### G8. 其他差异

| 差异 | 影响 |
| --- | --- |
| 桌面 Chromium 带 GNOME 窗口装饰，官方是 Playwright 视口 | 坐标系统和可见区域不同。我们改用 kiosk 全屏缓解，但视口尺寸仍然不一致 |
| Debian 自带的 Chromium 默认把 WebGL 列入黑名单 | 已经用 SwiftShader 启动参数绕过 |
| VS Code 的 apt 源签名失效 | 任务镜像构建时已删除这个源 |
| 构建镜像时需要联网（npm、pip、apt） | 官方允许安装阶段联网；我们的任务镜像构建也需要联网，所以 `network: none` 不能用 |
| 评分器会读取像素：Web 8 个、Game 9 个、Mobile 10 个 | 字体和渲染后端不同会改变像素值。我们用的是同一版本的 Playwright 无头 Chromium（1.64.1），但官方没有固定 Chromium 版本 |
| 上游任务文件没有开源许可证 | 只能本地导入使用，不能再分发 |

---

## 5. 建议的实施顺序

| 步骤 | 内容 | 能解锁的任务 | 成本 |
| --- | --- | --- | --- |
| 1 | 把导入脚本扩展到全部 A 层任务（Game 模板已有） | 21 | 低。多数是纯 Python 静态服务，少数要 `npm ci` 加 Node 服务 |
| 2 | 写通用 Web/DevOps 模板：在镜像里装 Node 22.22、`npm ci`、视口参数化、Node 隐藏服务、按参数生成端口 | 49 | 中。先用 1 个无隐藏服务的小任务（例如 `web.responsive-masonry-overlap.001`）和 1 个 DevOps 任务验证 |
| 3 | 补动作接口：分段拖拽、带坐标的滚轮、改视口大小、长按 | 支撑第 2、5 步 | 低 |
| 4 | 把 agent 放到独立容器，加 exec 审计，按领域实现 U 的判定 | 让全部 105 个任务的结果可信 | 中到高 |
| 5 | Mobile 运行时 | 20 | 高 |
| 6 | 在 GPU 主机上跑 C 层任务 | 15 | 依赖硬件 |
| 7 | 实现论文的三工具 Responses agent，跑 code-only 对照，多次尝试 | 和论文可比 | 中，模型调用量大 |

---

## 附录：全部任务

- **层级**：见第 3 节。
- **额外依赖**：指现有 Game 模板之外需要补的东西。
- **"多评分变体"**：评分时要用不同参数多次重启隐藏服务。

| 领域 | 任务 | 层级 | 视口 | 安装 | 隐藏服务 | 额外依赖 | 本项目状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| web | `v3.echarts-linked-datazoom-toolbar.001` | B | 1280×720 | `npm ci` | Node | — | — |
| web | `v3.fabric-viewport-rotation-controls.001` | B | 1000×780 | `npm ci` | Node | — | — |
| web | `v3.jupyterlab-shiftclick-cellselect.001` | B | 1000×780 | `npm ci` | Node | — | — |
| web | `v3.quill-paste-scroll-roundtrip.002` | B | 1280×800 | `npm ci` | Node | — | — |
| web | `v3.react-datepicker-mask-clear-blur.001` | B | 1280×720 | `npm ci` | Node | — | — |
| web | `v3.recharts-responsive-pie.001` | B | 1360×900 | `npm ci` | Node | — | — |
| web | `v3.slate-softbreak-scroll.002` | B | 1280×720 | `npm ci` | Node | — | — |
| web | `v3.tiptap-keyboard-focus-position.002` | B | 1280×720 | `npm ci` | Node | — | — |
| web | `web.account-recovery-frontier-easy.001` | B | 1280×720 | `npm ci` | Node | — | — |
| web | `web.delegated-action-contract.001` | B | 1280×720 | `npm ci` | Node | — | — |
| web | `web.fabric-nested-selection-05.001` | B | 1000×780 | `npm ci` | Node | 第二浏览器上下文 | — |
| web | `web.fabric-nested-selection-06.001` | B | 1000×780 | `npm ci` | Node | 第二浏览器上下文 | — |
| web | `web.fabric-nested-selection-44.001` | B | 1000×780 | `npm ci` | Node | 第二浏览器上下文 | — |
| web | `web.fabric-through-edge-nested-camera-a.001` | B | 1000×780 | `npm ci` | Node | 第二浏览器上下文 | — |
| web | `web.fabric-through-edge-nested-camera-c.001` | B | 1000×780 | `npm ci` | Node | 第二浏览器上下文 | — |
| web | `web.fabric-through-edge-opposite-resize.001` | B | 1000×780 | `npm ci` | Node | 第二浏览器上下文 | — |
| web | `web.fabric-through-edge-resize.001` | B | 1000×780 | `npm ci` | Node | 第二浏览器上下文 | — |
| web | `web.fabric-through-edge-single-nested-return.001` | B | 1000×780 | `npm ci` | Node | 第二浏览器上下文 | — |
| web | `web.handsontable-menu-scroll-anchor.001` | B | 1000×800 | `npm ci --ignore-scripts` + `npm ci --ignore-scripts --pr` + `npm run build --prefix hands` | 无 | Node 22.22+ | — |
| web | `web.maplibre-mouse-ridge-attachment.001` | C | 1000×800 | `npm ci` + `npm run build-dev` | 无 | Node 22.22+、WebGL、触摸事件 | — |
| web | `web.maplibre-post-wheel-reacquisition.001` | C | 1000×800 | `npm ci` + `npm run build-dev` | 无 | Node 22.22+、WebGL、触摸事件 | — |
| web | `web.maplibre-reset-integration-handoff.001` | C | 1000×800 | `npm ci` + `npm run build-dev` | 无 | Node 22.22+、WebGL、触摸事件 | — |
| web | `web.maplibre-reset-terrain-reacquisition.001` | C | 1000×800 | `npm ci` + `npm run build-dev` | 无 | Node 22.22+、WebGL、触摸事件 | — |
| web | `web.maplibre-reset-touch-reacquisition.001` | C | 1000×800 | `npm ci` + `npm run build-dev` | 无 | Node 22.22+、WebGL、触摸事件 | — |
| web | `web.maplibre-reset-wheel-reacquisition.001` | C | 1000×800 | `npm ci` + `npm run build-dev` | 无 | Node 22.22+、WebGL、触摸事件 | — |
| web | `web.maplibre-terrain-pinch-anchor.001` | C | 1000×800 | `npm ci` + `npm run build-dev` | 无 | Node 22.22+、WebGL、触摸事件 | — |
| web | `web.react-spectrum-combobox-selection.lower-1.001` | B | 1280×720 | `npm ci` | Node | Node 20.19+ | — |
| web | `web.react-spectrum-combobox-selection.lower-2.001` | B | 1280×720 | `npm ci` | Node | Node 20.19+ | — |
| web | `web.responsive-masonry-overlap.001` | B | 1180×760 | `npm ci` | 无 | Node 20.19+ | — |
| web | `web.saleor-export-current-search.lower-1.001` | B | 1280×720 | `npm ci` | Node | Node 20.19+ | — |
| web | `web.subscription-renewal-frontier-easy.001` | B | 1280×720 | `npm ci` | Node | — | — |
| web | `web.support-window-contract.001` | B | 1280×720 | `npm ci` | Node | — | — |
| web | `web.tax-rounding-contract.002` | B | 1280×720 | `npm ci` | Node | — | — |
| web | `web.vue-sticky-table-columns.lower-1.001` | B | 1280×720 | `npm ci` | Node | Node 20.19+ | — |
| web | `web.warehouse-cutoff-frontier-anchor.001` | B | 1280×720 | `npm ci` | Node | — | — |
| web | `web.warehouse-cutoff-frontier-easy.001` | B | 1280×720 | `npm ci` | Node | — | — |
| game | `gameqa.2048-seeded-restart-parity.002` | A | 1280×720 | 无 | 无 | — | — |
| game | `gameqa.2048-seeded-restart-parity.005` | A | 1280×720 | 无 | Python | — | 已复现（Codex+Astra 1/1） |
| game | `gameqa.astray-level2-parallax-glass.009` | C | 1280×720 | 无 | 无 | WebGL | — |
| game | `gameqa.boxel-rebound-restart-camera-envelope.010` | A | 1280×720 | `npm run build` | Python | 第二浏览器上下文 | — |
| game | `gameqa.boxel-rebound-restart-camera-envelope.011` | A | 1280×720 | `npm run build` | Python | 第二浏览器上下文 | — |
| game | `gameqa.boxel-rebound-restart-camera-envelope.012` | A | 1280×720 | `npm run build` | Python | 第二浏览器上下文 | — |
| game | `gameqa.boxel-rebound-restart-camera-envelope.013` | A | 1280×720 | `npm run build` | Python | 第二浏览器上下文 | — |
| game | `gameqa.boxel-rebound-restart-camera-envelope.014` | A | 1280×720 | `npm run build` | Python | 第二浏览器上下文 | — |
| game | `gameqa.captain-callisto-collision-offset.005` | C | 1280×720 | `npm ci` + `npm run build` | 无 | Java 17、WebGL | — |
| game | `gameqa.captain-callisto-conditional-physics.002` | C | 1280×720 | `npm ci` + `npm run build` | 无 | Java 17、WebGL | — |
| game | `gameqa.captain-callisto-goal-transition.005` | C | 1280×720 | `npm ci` + `npm run build` | 无 | Java 17、WebGL | — |
| game | `gameqa.captain-callisto-goal-transition.006` | C | 1280×720 | `npm ci` + `npm run build` | 无 | Java 17、WebGL | — |
| game | `gameqa.captain-callisto-temporal-jetpack.006` | C | 1280×720 | `npm ci` + `npm run build` | 无 | Java 17、WebGL | — |
| game | `gameqa.captain-callisto-temporal-jetpack.007` | C | 1280×720 | `npm ci` + `npm run build` | 无 | Java 17、WebGL | 已搭建（oracle/nop） |
| game | `gameqa.captain-callisto-visual-semantic-item.009` | C | 1280×720 | `npm ci` + `npm run build` | Node | Java 17、WebGL | — |
| game | `gameqa.core-ball-attachment-contract.003` | A | 1280×720 | `npm run build` | Node | — | — |
| game | `gameqa.flappy-bird-flight-lab.008` | A | 960×720 | `python3 build_check.py` | Python | — | — |
| game | `gameqa.flappy-bird-flight-lab.010` | A | 960×720 | `python3 build_check.py` | Python | — | — |
| game | `gameqa.flappy-bird-flight-lab.011` | A | 960×720 | `python3 build_check.py` | Python | — | — |
| game | `gameqa.flappy-bird-flight-lab.012` | A | 960×720 | `python3 build_check.py` | Python | — | — |
| game | `gameqa.hextris-cascade-resettle-stable.001` | A | 1280×720 | 无 | Python | — | — |
| game | `gameqa.hextris-cascade-resettle.001` | A | 1280×720 | 无 | Python | — | — |
| game | `gameqa.maze-signal-mode-handoff.001` | A | 1280×720 | `npm ci` + `npm run build` | Python | — | — |
| game | `gameqa.minesweeper-delayed-loss-episode-identity.002` | A | 1280×720 | 无 | Python | — | — |
| game | `gameqa.minesweeper-delayed-loss-episode-identity.003` | A | 1280×720 | 无 | Python | — | — |
| game | `gameqa.phase-relay-checkpoint-hazard-sync.003` | A | 1280×860 | `npm ci` + `npm run build` | Python | — | — |
| game | `gameqa.vector-relay-deferred-ownership.002` | A | 1280×720 | `npm ci` + `npm run build` | Python | — | — |
| game | `gameqa.vector-relay-primed-pulse-balance-handoff.011` | A | 1280×720 | `npm ci` + `npm run build` | Python | — | — |
| game | `gameqa.wordle-finish-replay-inspection.006` | A | 1100×900 | `npm ci` + `npm run build` | Node | — | — |
| devops | `devops.alert-inhibition-equal-labels.harder-1.frontier-hard-r1.001` | B | 1280×720 | 无 | Node | 多评分变体 | — |
| devops | `devops.alert-inhibition-equal-labels.harder-1.frontier-hard-r1.cua-upper-r3.001` | B | 1280×720 | 无 | Node | 多评分变体 | — |
| devops | `devops.alert-pending-identity.receiver-selector-r2.frontier-hard-r1.001` | B | 1280×720 | `npm run build` | Node | 多评分变体 | — |
| devops | `devops.alert-pending-identity.receiver-selector-r2.frontier-hard-r2.cua-upper-r2.001` | B | 1280×720 | `npm run build` | Node | 多评分变体 | — |
| devops | `devops.log-severity-normalization.r1.frontier-hard-r1.001` | B | 1280×720 | `npm run build` | Node | 多评分变体 | — |
| devops | `devops.log-severity-normalization.r1.frontier-hard-r1.cua-upper-r2.001` | B | 1280×720 | `npm run build` | Node | 多评分变体 | — |
| devops | `devops.rate-before-aggregation.harder-1.frontier-hard-r1.001` | B | 1280×720 | 无 | Node | 多评分变体 | — |
| devops | `devops.rate-before-aggregation.harder-1.frontier-hard-r1.cua-upper-r1.001` | B | 1280×720 | 无 | Node | 多评分变体 | — |
| devops | `devops.rate-before-aggregation.harder-1.frontier-hard-r1.cua-upper-r2.001` | B | 1280×720 | 无 | Node | 多评分变体 | — |
| devops | `devops.scrape-response-phase-deadline.owner29-r1.frontier-hard-r2.cua-diff-r3.001` | B | 1280×720 | `npm run build` | Node | 多评分变体 | — |
| devops | `devops.slo-availability-rollup.harder-1.frontier-hard-r1.001` | B | 1280×720 | `npm run build` | Node（PORT 变量） | 多评分变体 | — |
| devops | `devops.slo-availability-rollup.harder-1.frontier-hard-r1.cua-upper-r1.001` | B | 1280×720 | `npm run build` | Node（PORT 变量） | 多评分变体 | — |
| devops | `devops.statsd-gauge-update-mode.owner32-r1.frontier-hard-r4.001` | B | 1280×720 | `npm run build` | Node | 多评分变体 | — |
| devops | `devops.statsd-gauge-update-mode.owner32-r1.frontier-hard-r5.001` | B | 1280×720 | `npm run build` | Node | 多评分变体 | — |
| devops | `devops.tail-sampling-decision-window.owner20-r1.frontier-hard-r2.001` | B | 1280×720 | `npm run build` | Node | 多评分变体 | — |
| devops | `devops.tail-sampling-decision-window.owner20-r1.frontier-hard-r3.cua-diff-r2.001` | B | 1280×720 | `npm run build` | Node | 多评分变体 | — |
| devops | `devops.trace-await-context.lower-1.frontier-hard-r1.001` | B | 1280×720 | 无 | Node | 多评分变体 | — |
| devops | `devops.trace-await-context.lower-1.frontier-hard-r1.cua-diff-r1.001` | B | 1280×720 | 无 | Node | 多评分变体 | — |
| devops | `devops.trace-clock-skew.lower-3.frontier-hard-r1.001` | B | 1280×720 | 无 | Node | 多评分变体 | — |
| devops | `devops.trace-clock-skew.lower-3.frontier-hard-r1.cua-upper-r6.001` | B | 1280×720 | 无 | Node | 多评分变体 | — |
| mobile | `mobile.synthetic.external-campus-wayfinding.001` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-inspection-calibration.001` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-kinetic-gear-plan.001` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-marble-run.001` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-mural-warp.001` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-packaging-proof.001` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-panorama-hotspots.001` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-sprite-exposure-board.001` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-star-plate-registration.001` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-stateful-relay-board.001` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-wallchart-schedule.001` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-wallchart-schedule.004` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-wallchart-schedule.005` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-wallchart-schedule.008` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-wallchart-schedule.009` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-wallchart-schedule.010` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-wallchart-schedule.013` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-wallchart-schedule.015` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-wallchart-schedule.016` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
| mobile | `mobile.synthetic.external-wallet-entitlement.001` | D | 400×800 | `build.sh` | 受保护 setup/verifier | long_press、移动场景 | — |
