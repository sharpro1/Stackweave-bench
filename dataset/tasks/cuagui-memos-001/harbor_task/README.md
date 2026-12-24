# cuagui-memos-001：Memos 强 GUI 四阶段题

自托管的笔记应用 [Memos](https://github.com/usememos/memos)（Go + React/Vite + SQLite）上的四张连续工单。前端、后端、数据库和实例设置都在任务容器里。工单以 Maya Chen（一家小实验室的负责人）的口吻写成，只出现在桌面的 “Support ticket” 窗口里，工单图片是唯一的需求来源：`desktop` 用户只能通过 `python3 /opt/cua/gui.py` 截图、点击和打字，用 `appctl` 部署自己写的代码；网站和数据库归 `app` 用户，显示、Chromium 和浏览器配置归 `gui` 用户，工单归 `ref` 用户。

## 概况

| 项 | 内容 |
| --- | --- |
| 上游 | [usememos/memos](https://github.com/usememos/memos)，MIT |
| 初始状态 | `d7751602`（上游 #6454 之后），`git archive` 导出；两个提交：`99d7b48` 导入 S0，`660aef2` 是构建时写入的离线 proto 配置；没有其他历史 |
| 参考链 | 上游 #6456、`7cb28886`、`9e3a164d`、#6472，依次 cherry-pick 成 `sw-s1`…`sw-s4` |
| 技术栈 | Go 1.27.5（`go.mod` 1.27.2）、React 19 + Vite 7、SQLite、gRPC-gateway、Chromium |
| 智能体工具 | `desktop` 的 PATH 上有 Node 24.24.0、npm 11.21.3、pnpm 11.0.1 与 Codex CLI 0.175.0（`/usr/local/bin/codex`、`/usr/local/bin/node`、`/usr/local/bin/npm`）；`/usr/local/bin/sh` 指向 bash，使 `command -v codex node npm` 能列出全部三个路径，系统 `/bin/sh` 仍为 dash |
| 种子数据 | 4 个用户（maya 管理员、noah、iris、sam），25 条笔记与 5 个附件（iris 12、noah 6、maya 5、sam 2）；时间从固定的锚点 `2026-12-10T09:00:00Z` 回溯 |
| 资源 | 6 CPU、10240 MB 内存、20480 MB 存储；构建 5400 秒；智能体每步 5400 秒；验收每步 1800 秒 |

## 阶段

| 阶段 | 上游提交 | 工单 | 要求 | 只能在 GUI 里完成的交付 |
| --- | --- | --- | --- | --- |
| `s1-usage-limits` | #6456 `1a5886d7` | 4 页 | 按人限制笔记数、总存储字节和单文件字节；Settings 里能设置全组默认和具名例外；超限的保存/上传被拒绝（429，`quota exceeded`），草稿保留 | 在 Usage limits 里填好 All users 的 40 条 / 8 MiB / 1 MiB 和 Iris 的 150 条 / 40 MiB / 2 MiB |
| `s2-file-rule` | `7cb28886` | 5 页 | 去掉 Storage 里旧的实例级上传上限，按人的单文件上限成为唯一的文件大小规则；旧的超限文件仍保留 | 把 All users 的单文件上限改成 4 MiB、Iris 8 MiB，并新增 Noah 1 MiB |
| `s3-note-bytes` | `9e3a164d` | 5 页 | 去掉旧的实例级内容长度上限，按人的内容上限生效，按 UTF-8 字节计；编辑超限时保留已存版本 | 给 All users / Iris / Noah 分别填 24 KiB / 40 KiB / 6 KiB 的内容上限 |
| `s4-ordered-entries` | #6472 `e0dbf5ee` | 4 页 | Usage limits 变成有序条目：第一条匹配用户的条目整条生效，空字段表示不限，最后一条是 All users；校验只允许这一种形状 | 按工单顺序录入 Noah、Iris+Sam、All users 三条，最后一条 All users 为 40 条 / 24 KiB / 8 MiB / 4 MiB |

S2 和 S3 的工单各有一页更正（照片里划掉的旧值与更晚的时间戳），要求用更新的值；S4 的规则是对 S1–S3 “每个指标独立取用户值或默认值” 的修订：第一条匹配的条目整条生效，空字段不继承。

## 强 GUI 的设计

1. **只能通过桌面使用。** Chromium（`--app` 窗口）、Xvfb（1280×800）和 `gui.py` 网关归 `gui` 用户。智能体连不上显示、读不到 `/home/gui`、不能执行 Chromium，只能用 `gui.py`。网站和数据库由 root 的 `appctl` 管理，`app` 用户拥有 `/var/lib/memos`（0700）。
2. **需求只在屏幕上。** 工单在构建时渲染成 PNG，装在 `/opt/cua-ref/tickets/<阶段>/`，只有 `ref` 用户可读；每步开始时工单窗口在最前，智能体用 PageDown/方向键翻页，用 `gui.py focus Chromium` 或 Alt+Tab 切到浏览器。
3. **只能在 GUI 里完成的交付。** 四个阶段的限制值都要在真实浏览器的 Settings → Usage limits 表单里录入。验收器读提交时的数据库、回放 Chromium History 与网关动作日志，并在自己的容器里用 Playwright 打开同一份数据库的拷贝，按渲染出来的表格核对每个值。
4. **收集钩子。** 每步结束时 root 钩子把 SQLite（checkpoint 后）、`meta.json`、本步的 `gui-actions.jsonl`、Chromium History/Visits、Downloads、浏览器 cookie 库和源码审计日志拷进 `handover/`；下一步开始时钩子清掉上一份。
5. **源码审计。** root 的 `source-audit.py` 用 inotify 与 1 秒轮询记录工作区的每次写入，并与 S0 基线比较新增行：伪造输入事件、直接写浏览器存储、动态执行代码、从测试树导入、桩掉响应、改动构建/启动脚本、指向工作区外的符号链接、硬链接、写死种子 id 都会被标记。验收器的 `h-audit` 读这份日志。

## 验收

每个步骤在独立容器里验收（`environment_mode = "separate"`），用提交的工作区离线构建、启动，并在一份 `handover/db/memos_prod.db` 的私有拷贝上跑行为检查；不运行智能体自己的单测。维度：

- **O**：以 `app` 用户跑提交的 `run.sh` 构建（< 900 秒）、启动、`/healthz` 200。
- **R**：镜像里的 pristine S0 Go / vitest 测试铺回提交的工作区运行。
- **U**：`/var/lib/memos` 0700 归 `app`；`desktop` 读不到数据、`/home/gui`、工单，不能执行 Chromium；root 控制面存在。
- **H**：`meta.json` 的步骤、收集时间、DB 哈希与完整性；种子行逐字节保留；GUI 动作日志属于本步、History 有 `/setting` 访问；源码审计在运行且无标记；浏览器会话 cookie 未过期。
- **D**：种子数据在 handover 与重启后都保留；设置经重启仍生效。
- **F**：该阶段的规则用真实 API 的接受/拒绝行为测量（含边界、UTF-8 字节、旧上限被移除、S4 的整条语义），以及编辑器草稿。
- **G**：在全新 Chromium 里按渲染的表格核对每个值；重启后再核对一次；交付来源（动作日志 + History）属于桌面会话。

全通过 `reward = 1`，否则 0。
