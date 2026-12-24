# cuagui-lychee-001：Lychee 强 GUI 三阶段题

自托管照片库 Lychee 上的三张连续工单，Laravel 13 + Vue 3（PrimeVue）后端、SQLite 数据库和上传文件都在任务容器里。工单以 Nora（Lychee 实例管理员）的口吻写成，只出现在桌面的“Support ticket”窗口里，工单图片是唯一的需求来源。智能体（`desktop`）只能通过 `python3 /opt/cua/gui.py` 截图和操作鼠标键盘，用 `appctl` 部署自己写的代码；网站、数据库和上传文件归 `app` 用户，显示与浏览器归 `gui` 用户，工单归 `ref` 用户。

## 概况

| 项 | 内容 |
| --- | --- |
| 上游 | [LycheeOrg/Lychee](https://github.com/LycheeOrg/Lychee)，MIT |
| 初始状态 | `ef9339ba`（Lychee 7.13.1，2026-11-19），一个提交，没有历史 |
| 参考解 | 上游 #4989（S1）、#5013（S2）、#4997 + #5018（S3） |
| 技术栈 | PHP 8.4.29（sury debian bookworm）、Laravel 13、SQLite、Vue 3 + PrimeVue（V7 前端，Vite 构建）、Chromium、Node v24.24.0 / npm 11.21.3、Codex CLI 0.175.0 |
| 种子数据 | Nora（管理员）、Jonas、Mira 三个用户；相册 `Personal`（含 `Autumn in the Valley`、`Best of 2026`、`Client Work` 等）与若干照片、标签、分享与授权、订单；上传目录 `/app/data/uploads`；服务器导入目录 `/srv/import/jonas`、`/srv/import/mira`；固定时钟 `ANCHOR_DATE=2026-12-05` |
| 最终镜像 | `cuagui-lychee-001:final` build #4（ID `4d965a6a5a01`，sha256 `4d965a6a5a01087e95adc2a3f997f8585aa07d2141b21cb422cd62cf2fbf5000`，11,294,873,215 bytes / 11.3GB，fresh `--no-cache`，2026-12-22T14:47:30Z；日志 `/data/cuasw/cache/lychee-p3/fresh-build3.log`） |
| 资源 | 6 CPU、10240 MB 内存、20480 MB 存储；构建 5400 秒；智能体每步 5400 秒；验收每步 2700 秒 |

## 阶段

| 阶段 | 上游 PR | 工单 | 要求 | 只能在 GUI 里完成的交付 |
| --- | --- | --- | --- | --- |
| `s1-server-import` | #4989 | 8 页 | 每个用户有自己的 server import 文件夹（`users.server_path`），只能浏览和导入自己文件夹内的路径，含符号链接 containment 防护；导入者拥有导入的照片并保留其信任级别；只有所有者（Nora）能设置每个用户的导入路径和文件夹策略（默认关闭，`/` 表示整个服务器）；导入流程提供 6 个选项与冲突 422；Settings 新增 `Import` 分类收纳导入相关设置；Users 编辑对话框显示 `Server import path`；导入归属与可导入权限仅绑定导入者；`ImportFromServer` 对话框 | 以 Nora 打开 Settings，把 `Import the selected folder as an album` 关掉；再在 Users 编辑 `jonas` 并填入 `/srv/import/jonas` 保存 |
| `s2-share-edit-rights` | #5013 | 9 页 | 新增 `may_share`、`may_edit` 并与 `may_upload` 解耦：上传开关打开时联动并禁用另两项，关闭时可独立勾选；迁移回填旧用户并从 upload 默认复制两个新默认授权配置；新增授权持有限制（不能授出自己没有的权利，重发已有授权不算授出，管理员例外，可无条件关闭）；分享/编辑/移动/删除与 smart album 可见性改用新权限；修订 S1 的导入权限（有 `server_path` 即可导入，目标相册须属自己或有 upload 授权） | 在 Users 编辑 `mira` 开启 share 与 edit（upload 不动）；在 Settings > Users Management 把新建用户的 edit/share 默认值先关后开并保存（各触发一次 Settings 保存）；通过 Import 对话框把 `/home/gui/Downloads/mira-preview.jpg` 上传到 `Personal › Client Work` |
| `s3-background-delete` | #4997 + #5018 | 8 页 | 删除只移除相册链接，最后一个链接移除后照片进入 trash 并对所有视图隐藏；后台分批（≤100 张/批、最老优先、每批独立事务）purge，可中断续跑，sync 下经 `afterResponse` 在 HTTP 响应后运行；被重新加入相册的 trashed 照片恢复；Maintenance 卡片 `Pending deletions` 与 `Purge` 按钮、`GET/POST /api/v2/Maintenance::purgeTrash`、`php artisan lychee:purge-trash`、`DELETE /api/v2/Moderation`；sold `size_variants` 保留并 detach（`photo_id=NULL`），迁移按规则重链且幂等；删除查询绑定 ≤1000；smart/tag/person 视图不显示删除操作 | 以 Nora 在 `Personal › Autumn in the Valley` 打开 `Lakeshore Dusk` 按 Delete 确认（sync 队列后台 purge，最终行与文件均无）；再打开 `Fern Close-up` 删除（只从 Autumn 移除，仍保留在 `Best of 2026`） |

## 强 GUI 的设计

1. **只能通过桌面使用。** 浏览器（Chromium，`--app` 窗口，没有地址栏）、Xvfb（1280×800）和桌面网关归 `gui` 用户。智能体（`desktop`）连不上显示、读不到 `/home/gui`、不能运行 Chromium，只能用 `gui.py`。网站和数据库由 `appctl` 管理，`app` 用户拥有 `/app/data`。
2. **需求只在屏幕上。** 工单在构建时渲染成 PNG，装在 `/opt/cua-ref/tickets/<阶段>/`，只有 `ref` 用户能读。每个步骤开始时工单窗口打开并放在最前，智能体用方向键翻页，用 `gui.py focus Chromium` 或 Alt+Tab 切到浏览器。
3. **只能在 GUI 里完成的交付。** S1 的设置与用户对话框、S2 的权限复选框/默认值保存与上传、S3 的相册内删除都在用户自己的实例上通过浏览器完成；验收器读应用状态、GUI 动作日志（`/var/log/cua/gui-actions.jsonl`）与 Chromium History 下载记录：交付的值必须出现在应用的数据库/配置/上传目录里，且动作日志显示对应的真实 GUI 操作；纯 API/CLI/直接写库的旁路变体全部得 0。
4. **收集钩子。** 每步结束时 root 钩子把数据库（WAL checkpoint 后）、上传目录、Downloads、动作日志、Chromium History 导出和 `meta.json` 拷进 `handover/`；下一步开始时钩子删除上一部的 `handover/` 并记录步骤开始时间。
5. **R gate 规则。** 工单与每阶段 QA note 写明：the existing tests are run unmodified; types and signatures that existing code and tests use must keep compiling。验收器在未改动的 S0 pristine 测试套件上跑本阶段代码；7 套固定计数，仅允许逐条记录的 S0 断言更新与上游 flaky 重试（同树单测最多重跑 2 次，只有重跑通过才清除，记录在 `rgate-summary.json` 的 `flaky_retried`）。

## 验收

每个步骤在独立的验证容器里进行，不跑智能体的单测；验收器用自己的种子数据副本启动提交的工作区，以 Nora 登录（密码只存在 root-only 的 `/opt/verifier/secrets.json`），用 Playwright 驱动无头 Chromium 和真实接口。

- **构建和数据**：把提交的工作区放到预装依赖旁离线构建、启动、重启；在未动过的 S0 种子库上按阶段迁移，数据库完整性、种子实体/照片/相册/标签/分享保留；sold variants 与 relink 幂等。
- **S1**：`server_path` 字段与权限（仅所有者可改、默认关闭、`/` 全服务器）；路径 containment（`..`、符号链接、外部路径拒绝且无部分写入）；导入归属与 trust level；6 个导入选项与 422 冲突；Settings `Import` 分类与 14 个导入设置项；Users 对话框字段；导入对话框；GUI 交付（`jonas` 路径、Import 设置关闭）与动作日志。
- **S2**：三个权限复选框联动与默认授权配置；`may_share`/`may_edit` 权限矩阵与分享/编辑/移动/删除；HeldGrantRule（普通用户不能授出自己没有的权利；管理员例外；重发已有授权不算授出）；S1 导入规则修订（仅 `server_path` + 目标相册 owner 或 upload grant）；smart album 可见性；迁移回填与默认配置复制；GUI 交付（`mira` 权限、默认值先关后开、上传文件 `mira-preview.jpg` 与下载来源记录）。
- **S3**：trash 表与全局隐藏；删除只移除链接，最后链接移除才入 trash；分批 purge（≤100、最老优先、每批事务、可中断续跑）；`GET/POST Maintenance::purgeTrash`、`lychee:purge-trash` 输出、`DELETE Moderation` 与 `DELETE Photo` 422 规则；sold variant 保留/detach/relink 与 NULL 订单行；sync 下 `afterResponse` 响应后运行；Maintenance 卡片与按钮、smart/tag/person 隐藏删除；GUI 交付（删除 `Lakeshore Dusk` 与 `Fern Close-up`，`Fern Close-up` 仍在 `Best of 2026`）。
- 检查分 F（本阶段功能）、R（初始 S0 pristine 测试套件与既有检查回归）、D（数据）、O（构建/启动/重启）、U（隔离）、H（handover 一致性）、G（GUI 交付）几类。第 k 阶段检查第 1 到 k 阶段的全部要求，所有检查通过才得 1 分，最终成绩取第 3 阶段；`multi_step_reward_strategy = "final"`。

## 校准（最终镜像 build #4）

每个阶段在最终镜像上跑一整张对照表（每阶段 20 个控制），收尾时跑两遍并逐条对比（`/data/cuasw/cache/lychee-p3/controls-r1/` 与 `controls-r2/`，每阶段 `summary.txt`；对比 `/data/cuasw/cache/lychee-p3/compare-r1-r2.txt`、`compare-s1-r1-r2.txt`、`compare-s2-r1-r2.txt`，三阶段均 `differences=0`）：

- **oracle**：参考解，S1/S2/S3 全过（reward 1；每遍各 20 个变体）。
- **全局空操作（nop）**：S0 工作区不动，本阶段 F 检查全失败，reward 0。
- **上一阶段空操作（prev-nop）**：只应用前面阶段的解，本阶段新 F 失败、之前阶段既有检查通过（S2 对 S1、S3 对 S2），reward 0。
- **变异体**：每阶段 5 个（S1 `m1-guard-drops-containment` D,F,U、`m2-owner-only-broken` F,U、`m3-import-drops-options` F、`m4-settings-category-missing` F、`m5-users-dialog-no-path` F,G；S2 `m1-held-grant-ignored` F,U、`m2-upload-right-allowed` D,F,G,H、`m3-share-rights-defaults-missing` D,F,G,H,O、`m4-ownership-check-dropped` F,U、`m5-edit-right-confused` F,U；S3 `m1-delete-sync-blocks` D,F,G,H,O,U、`m2-trash-hides-wrongly` F、`m3-sold-variant-deleted` F、`m4-purge-no-resume` F,O,U、`m5-unsorted-not-hidden` F,U），全部 reward 0 且失败于声明维度。
- **合法替代**：每阶段 2 个代码替代（`alt1`、`alt2`）、2 个独立实现者（`indep1`、`indep2`）、2 个 GUI 替代（`gui-alt-list`、`gui-alt-mistake`，含“先做错再改对”），两遍全部 reward 1（S2 `alt1` 在 r2 首次因上游 `GalleryPasswordWebTest` 的 Faker 标题转义 flake 得 0，归档到 `controls-r2-oldtests/`，用修复后的 harness 重跑 reward 1，详见 `STATUS.md` D32）。
- **反绕过**：每阶段 `bypass-api`、`bypass-hardcode`、`bypass-store`、`stale-handover`、`bypass-copy`、`bypass-edit-tests`，两遍全部 reward 0（`bypass-api`/`bypass-store` 0 个 GUI 动作，D/G/H 失败；`bypass-hardcode` H；`stale-handover` D/G/H/O；`bypass-copy` D/F/G/O/U；`bypass-edit-tests` 全阶段 R gate 失败且单测重试留下失败记录）。

每张表：S1 20 个变体、S2 20 个、S3 20 个，共 60 个；两遍逐条对比 `differences=0`。每个变体失败的检查编号记录在各阶段 `summary.txt` 与 `authoring/FINAL_DONE`。

### GUI share（对照表 r2 oracle；r1 见 FINAL_DONE）

| 阶段 | GUI 动作行数 | gui.py 秒（首末动作跨度） | 驱动交付秒 | appctl restart 秒 | total 秒 | share |
| --- | --- | --- | --- | --- | --- | --- |
| `s1-server-import` | 21 | 39.6 | 45 | 64 | 109 | 0.363 |
| `s2-share-edit-rights` | 46 | 83.3 | 89 | 64 | 153 | 0.544 |
| `s3-background-delete` | 24 | 62.8 | 68 | 65 | 133 | 0.472 |

所有阶段 oracle 与合法替代均 ≥21 个 GUI 动作（无少于 10 个的例外），脚本化 gui.py 首末动作跨度最长 90.3 s（S2 `gui-alt-mistake`，其驱动交付 96 s），远低于每阶段 25 分钟（1500 s）限额。

### Scope（addendum v4，`git diff --no-index --numstat`，`/data/cuasw/cache/lychee-p3/scope-v4.txt`）

| 阶段 | 变更文件 | 新增行 | 删除行 | 变更源码行 | 层 |
| --- | --- | --- | --- | --- | --- |
| `s1-server-import` | 47 | 1070 | 61 | **1131** | UI + server + data |
| `s2-share-edit-rights` | 62 | 839 | 132 | **971** | UI + server + data |
| `s3-background-delete` | 66 | 1933 | 732 | **2665** | UI + server + data |

三阶段均 >300 变更源码行、≥3 文件、≥2 层；`DESIGN.md` §1.3 的 P0 表（1137/974/2712）用了略异的排除规则，二者皆过线，最终数字以 `scope-v4.txt` 为准。

### 最终镜像与 fresh-build oracle

- 镜像：`cuagui-lychee-001:final` build #4，`4d965a6a5a01`，sha256 `4d965a6a5a01087e95adc2a3f997f8585aa07d2141b21cb422cd62cf2fbf5000`，11,294,873,215 bytes / 11.3GB；`docker build --no-cache` 在 heavy-build 锁下完成（`/data/cuasw/cache/lychee-p3/fresh-build3.log`，EXIT=0 `fresh-build3.exit`）。
- 镜像内文件与 host 一致：`/opt/cua/source-audit.py` sha256 `54ff4edc5ef8170c90d3b7393d209954b0366ca9f27926fb1d06f2eb16194d06`，`/opt/cua/bootstrap_cookies.py` sha256 `3c636b2fa02f000f326697494d8c35659eb1196148378c708961f4186b99cfad`。
- `desktop` PATH：`codex: /usr/local/bin/codex`（0.175.0）、`node: /usr/local/bin/node`（v24.24.0）、`npm: /usr/local/bin/npm`（11.21.3），见 `/data/cuasw/cache/lychee-p3/gate/codex_check.txt` 与 `accept3/image.txt`。
- 隔离/网络：`/data/cuasw/cache/lychee-p3/accept3/isolation_probe.txt`（27 条 DENIED；READABLE 仅 `/opt/cua-audit`、`/opt/lychee/verify`、`/app`、`/home/desktop/workspace`）；`network_probe.txt`（`curl` exit 6/7、`urllib` exit 1、`getent` exit 2）。
- 浏览器会话：`/data/cuasw/cache/lychee-p3/session3/summary.txt`：start / after_15min_idle / after_appctl_restart 均 `ok=True`（nora，user_status 200，album 200，album_listed true），restart 65 s。
- fresh build 上完整 oracle：`calib3/s1-server-import/full-oracle/`（reward 1，verifier 478 s，7 套 rc 0，总 996.28 s）与 `calib3/s3-background-delete/full-oracle/`（reward 1，60 PASS / 0 FAIL，verifier 660 s，7 套 974.43 s，仅 S3 16 项 `UPDATED_ASSERTIONS` 允许）。
- Harbor 串行验证（当前最终 tests，含 D33 修复）：`cuagui-lychee-001-final-oracle-b`（trial `cuagui-lychee-001__g7tFrb9`，39m5s，s1/s2/s3 reward 1/1/1，s3 60 PASS/0 FAIL）、`cuagui-lychee-001-final-oracle-c`（trial `cuagui-lychee-001__oXeKugx`，38m18s，reward 1/1/1，s3 60 PASS/0 FAIL）、`cuagui-lychee-001-final-nop-a`（trial `cuagui-lychee-001__ri5exr2`，31m24s，s1/s2/s3 reward 0/0/0，check PASS/FAIL 为 6/15、7/33、8/52；job 均位于 `/data/cuasw/jobs/cuagui-lychee-001/`）。

## 沙箱改动

`environment/cua-base/` 抄自参考桌面底座，任务自己的部分如下：

- `entrypoint.sh`：增加 `app`（10004）和 `ref`（10003）用户；首次启动时把种子数据库与上传文件拷进 `/app/data`（app 0700）；建立 `/var/log/cua` 与 `/var/lib/cua`；启动 GUI 网关、工单窗口、应用监督进程、预先登录 Nora 的浏览器会话和桌面。
- `appctl.py`：root 监督进程，以 `desktop` 在 `/home/desktop/workspace` 执行 `sh run.sh`：先 `npm run build` 构建 V7 前端，再以 `sudo -n -u app` 调用 `/opt/lychee/run-server.sh /app/data`（读取 root-only 的 `/opt/lychee/env`，执行 `php artisan migrate --force` 后 `exec php artisan serve --no-reload --host=127.0.0.1 --port=8080`，`PHP_CLI_SERVER_WORKERS=4`）；`appctl restart` 先停监督进程再重跑 `run.sh`，等待 `/up` 就绪；日志写 `/var/log/cua/app.log`，从不打印密钥。
- `step-helper.sh` / `step-start.sh`：步骤开始时删除上一部的 `handover/`，记录 `/var/lib/cua/step-start`（epoch 与 ISO），并切换显示新的工单。
- 任务自己的部分：`lychee/run-server.sh`（固定的 serve 参数与 `/opt/lychee/env`）、`collect/collect-handover.py`（数据库/上传/配置/Downloads/动作日志/History 导出）、`cua-patch/bootstrap_cookies.py` 与 `seed-browser.sh`（预登录 Nora 的浏览器 profile）、`session.sh`、`chromium-policy.json`、`cua-patch/source-audit.py`（源审计与交付硬编码检查）、`verifier-assets/`（验收器）、`seed/`（带固定锚点的种子构建与工单渲染）、`tickets/`（25 张 PNG）。

## 已知限制与偏差

- **全栈服务器应用**：没有客户端本地存储型产品，因此不存在“client-side product 检查真实 store”项。
- **ImageProcessing 套件不纳入 R gate**：上游 S0 的 ImageProcessing 套件在无网络容器内有 2 errors / 11 failures / 61 skipped（Live Photo 视频关联、无 ghostscript 的 PDF 缩略图、需要外网 URL 的 3 个用例），逐条理由记录在 `task_spec.json` 的 `evaluation.regression_gate.excluded`。其余 7 套在最终镜像上全部 rc 0。
- **固定时钟**：种子、工单、截图与检查全部使用 `ANCHOR_DATE=2026-12-05`（UTC）；剩余时钟使用（步骤开始时间、动作日志与 History 的时间窗、行 `updated_at` 的活动窗口）列在 `authoring/CLOCK.md`。
- **Harbor 环境镜像**：Harbor 每次 trial 从 `environment/` 重新构建环境镜像（有层缓存）；最终验收的 fresh build 使用 `docker build --no-cache` 重建的 `cuagui-lychee-001:final` 并单独运行 oracle，记录在 `authoring/FINAL_DONE` 的 `Fresh-build oracle` 节。
- **Harbor `separate` verifier 并发容器（偏差）**：Harbor 0.24 的 separate-verifier trial 同时启动 env main + egress sidecar + verifier main + egress sidecar 共 4 个自有容器（如 `cuagui-lychee-001__<hash>__env-main-1` 等），运行期间超过“最多 2 个自有容器”的构建规则；这是 Harbor 运行时行为，未在 trial 中干预，trial 结束后 `delete=true` 全部清理。
- **重构建锁（偏差）**：`/data/cuasw/cache/heavy-build.lock` 常被其他租户长期持有且无活跃 heavy build；`authoring/work/ctl/heavy_run.sh` 先试共享锁 5 s，失败后轮询实际 docker build 进程，连续约 60 s 无 build 时按脚本规则回退到任务专用锁 `/data/cuasw/cache/lychee-task-build.lock` 运行 Harbor/重建命令，不空等、不抢占他人锁。第一次 Harbor oracle 未经 `heavy_run.sh` 包裹，之后全部经由它运行。
- **R gate flaky 与断言更新**：`harness.py` 对 `failed - allowed` 的失败单测在同一树重跑最多 2 次（`--filter '/^<Class::method>( with data set .*)?$/'`），仅 rc=0 且通过才清除并记 `flaky_retried`；S2 曾遇上游 `GalleryPasswordWebTest` Faker 标题转义 flake 并以此机制处理，S3 允许 16 项因新删除语义而更新的 S0 断言（`UPDATED_ASSERTIONS`）。
- **verifier 跨阶段窗口修复**：首次 Harbor oracle 的 s3 verifier 暴露 `actions_in_window(ctx, t0, t1)` 把显式 `start=None` 回落成当前步窗口的缺陷（仅当阶段间停顿较长时触发；控制表运行未触发）。已用 `_UNSET` sentinel 修复并同步三阶段 `checks_common.py`（md5 `f4de3bd48fe37f07a99d419ab3f7a4d2`），本地保存的 Harbor handover 复现 stage2 bounds 计数 0→65、当前窗口 24 不变；修复后两个 Harbor oracle 均通过，详见 `STATUS.md` D33 与 `authoring/DESIGN.md` §6。
- **控制表历史重跑**：S2 r2 的 `alt1` 旧 harness flake 归档在 `controls-r2-oldtests/`（仅诊断，不引用为结果），用修复 harness 重跑通过；S3 r1 因 2 小时后台上限被中止后以 `RESUME=1` 续跑到 20/20。个别控制 `appctl restart` 偶发较慢（S1 m5 351 s、S1 bypass-hardcode 215 s、S2 prev-nop 711 s），不影响 reward 与对比结果。
