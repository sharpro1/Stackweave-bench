# CUA-stackweave 题目来源仓库候选（GitHub 调研）

调研日期 2026-11-18（数据截至当天，仓库状态以 GitHub 当时的 HEAD 为准）。目的：为提案中的“真实 issue/PR 需求链”找上游仓库，首批做 10 个题目。

## 结论

- 从 3978 个仓库出发，按维护度、新近度、PR/issue 可追溯性、全栈形态、仓库规模五个硬门槛筛到 453 个；去掉以 LLM/agent 为核心功能的项目和非自由许可证后剩 210 个（完整表见 `shortlist.csv`）。
- 人工看过约 60 个仓库的历史，给出 8 个 A 档（建议首批）、7 个 B 档（备选）、2 个 C 档（可用但有明显缺陷），每个都附了一条用真实合并 PR 组成的 3–4 阶段需求链，链的初态是第一阶段 PR 的父提交。
- 领域覆盖：A 档里 Web 3 个、Backend 1 个、Data 1 个、DevOps 2 个、Game 1 个。Game 最难找：带服务端和持久化、又活跃的开源浏览器游戏很少，OGameX 是最合适的一个，但其美术资源归原游戏公司，需要剥离。
- 首批 10 个的建议组合：A 档 8 个 + B 档里的 romm（第二个 Game）和 rauthy 或 arcane（补 Backend/DevOps）。

## 筛选方法

### 候选池来源

- awesome-selfhosted-data：1130 个带 GitHub 源码地址的自托管项目。
- GitHub 仓库搜索：约 250 个按领域设计的 topic/关键词查询，限定 2022 年后创建、2026-09 后有推送（4016 次命中，去重前）。
- 人工种子：263 个已知的近年全栈项目（含 Game 和 Data 方向的补充）。
- 合计去重 3978 个；元数据过滤（未归档、非 fork、近 3 个月有推送、≥100 star、语言可运行、不是列表/模板/SDK）后 3234 个。

### 硬门槛（git 历史计算，全部通过才进候选）

| 门槛 | 含义 | 判定 | 未通过数 |
|---|---|---|---|
| G1 维护 | 近期有人维护 | 最后提交 ≥ 2026-10-01，近 90 天 ≥15 个非机器人提交、≥3 名作者 | 1784 |
| G2 新近 | 仓库较新 | 首次提交和创建时间 ≥ 2022-01-01 | 736 |
| G3 可追溯 | 演进能从 PR 还原 | 近 2 年实质提交中 ≥40% 带 PR 编号（或 ≥25% 且 ≥120 个）；排除 chore/翻译/发版 | 1385 |
| G4 全栈 | 跨层改动常见 | 近 2 年 ≥15 个同时改前端和后端/迁移的提交，且前端、后端提交各 ≥20 | 1546 |
| G5 规模 | 环境成本可控 | HEAD 文件数 ≤ 20000 | 42 |
| G6 许可 | 可再分发 | SPDX 已识别（未识别的读 LICENSE 原文复核，不作淘汰） | 533 |

对 3190 个仓库做了无 blob 的裸克隆来算这些指标（不消耗 API 配额）。

### 打分与标记（用于排序，不作淘汰）

- 分数 = 活跃度 20 + 新近度 10 + 可追溯 20 + 全栈证据 30 + 可测试性 10（e2e、测试文件）+ 可运行性 10（compose、文件数、SQLite）。
- 适配度 `fit` 在分数上做扣减：LLM/agent 为核心功能 −12（模型调用难以在离线沙箱里确定性验收），依赖 ≥3 个重型服务（ClickHouse、Kafka 等）最多 −8，单人维护占比 ≥85% −4，超大仓库 −5，非自由许可证（BUSL、Commons Clause、PolyForm、O'Saasy、非商业 CC 等）−30，支持 SQLite +3。
- PR/issue 证据（GitHub Search API）：近 12 个月合并 PR 数、其中关联 issue 的比例、近 12 个月新开 issue 数、最近 100 个合并 PR 的正文长度、截图比例、机器人比例。
- 需求链挖掘：在近 18 个月的合并 PR 里，按共享源文件（IDF 加权）连成 3–4 个阶段的链，优先跨层、带迁移、带测试、阶段之间少有其他提交插入的链。自动结果再人工挑选，人工链用 `curated_chain.py` 重新核对合并提交、改动层、阶段间共享文件和干扰提交数，并抓取 PR 页面上的关联 issue。

## 推荐清单

“干扰”是第一阶段到最后阶段之间、改到链上源文件的其他提交数，越少越容易把上游修复拆成独立的阶段参考解。“作者 6m”是近 6 个月非机器人作者数，“头部占比”是第一作者的提交占比。

| 档 | 仓库 | 主领域 | 场景 | 许可证 | star | 首次提交 | 作者 6m | 头部占比 | 近 12 月合并 PR | 关联 issue 比例 | 链阶段 | 干扰 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | [pocket-id/pocket-id](https://github.com/pocket-id/pocket-id) | backend | 身份认证 / OIDC 提供方 | BSD-2-Clause | 10353 | 2024-08-12 | 27 | 0.47 | 309 | 0.20 | 3 | 9 |
| A | [spliit-app/spliit](https://github.com/spliit-app/spliit) | web | 多人记账分账 | MIT | 3073 | 2023-10-27 | 22 | 0.27 | 88 | 0.14 | 4 | 0 |
| A | [chrisvel/tududi](https://github.com/chrisvel/tududi) | web | 任务管理，角色与权限 | MIT | 3558 | 2023-11-13 | 30 | 0.81 | 800 | 0.51 | 4 | 0 |
| A | [karakeep-app/karakeep](https://github.com/karakeep-app/karakeep) | web | 书签 / 内容知识管理 | AGPL-3.0 | 30645 | 2024-02-04 | 41 | 0.89 | 394 | 0.25 | 4 | 1 |
| A | [johanohly/AirTrail](https://github.com/johanohly/AirTrail) | data | 航班记录：数据模型演进与引用迁移 | GPL-3.0 | 1718 | 2024-08-04 | 23 | 0.60 | 212 | 0.28 | 4 | 6 |
| A | [David-Crty/databasement](https://github.com/David-Crty/databasement) | devops | 数据库备份与恢复运维 | MIT | 2630 | 2025-10-29 | 13 | 0.89 | 442 | 0.21 | 4 | 5 |
| A | [henrygd/beszel](https://github.com/henrygd/beszel) | devops | 服务器监控与告警 | MIT | 27438 | 2024-07-07 | 90 | 0.43 | 350 | 0.43 | 4 | 43 |
| A | [lanedirt/OGameX](https://github.com/lanedirt/OGameX) | game | 浏览器策略游戏（服务端规则） | MIT | 337 | 2024-03-20 | 10 | 0.26 | 571 | 0.38 | 4 | 19 |
| B | [rommapp/romm](https://github.com/rommapp/romm) | game | 游戏库与存档同步 | AGPL-3.0 | 14401 | 2023-03-08 | 34 | 0.58 | 1575 | 0.32 | 3 | 61 |
| B | [sebadob/rauthy](https://github.com/sebadob/rauthy) | backend | OIDC 提供方（Rust） | Apache-2.0 | 1458 | 2023-07-01 | 38 | 0.42 | 406 | 0.31 | 3 | 13 |
| B | [getarcaneapp/arcane](https://github.com/getarcaneapp/arcane) | devops | Docker 管理与 GitOps | BSD-3-Clause | 9192 | 2025-04-18 | 48 | 0.91 | 2137 | 0.26 | 4 | 0 |
| B | [actualbudget/actual](https://github.com/actualbudget/actual) | web | 个人财务 | MIT | 30329 | 2022-04-28 | 208 | 0.16 | 1563 | 0.21 | 4 | 6 |
| B | [nicotsx/zerobyte](https://github.com/nicotsx/zerobyte) | devops | 备份自动化（restic） | AGPL-3.0 | 7381 | 2025-08-09 | 9 | 0.53 | 560 | 0.18 | 4 | 4 |
| B | [perber/leafwiki](https://github.com/perber/leafwiki) | web | Wiki 权限 | MIT | 1233 | 2025-03-25 | 31 | 0.82 | 1024 | 0.10 | 4 | 15 |
| B | [sysadminsmedia/homebox](https://github.com/sysadminsmedia/homebox) | web | 家庭物品库存 | AGPL-3.0 | 7905 | 2022-08-29 | 34 | 0.49 | 156 | 0.29 | 3 | 13 |
| C | [rajnandan1/kener](https://github.com/rajnandan1/kener) | devops | 状态页 | MIT | 5253 | 2023-12-01 | 13 | 0.89 | 165 | 0.32 | 3 | 10 |
| C | [openfrontio/OpenFrontIO](https://github.com/openfrontio/OpenFrontIO) | game | 多人在线浏览器 RTS | AGPL-3.0 | 2912 | 2024-08-04 | 92 | 0.41 | 2215 | 0.17 | 4 | 1 |

### 各推荐项的需求链

#### A · pocket-id/pocket-id（backend）

- 初态：`2d6d5df0e7f1`（2025-09-17，第一阶段 PR 的父提交）；第一到最后阶段之间共 29 个其他提交，其中 9 个改到链上的文件。
- 理由：Go（gin + gorm）+ SvelteKit，同时支持 SQLite 和 Postgres；三个阶段都改同一个用户模型，并且都同时动迁移、API、UI；PR 关联 issue（#814、#906/#909、#867）；近 90 天 15 名作者；BSD-2。
- 风险：只支持 passkey 登录，验收器要通过种子会话或后端自带的 e2e 测试接口登录。需要第四阶段时可用 OIDC 客户端链 #727 → #832 → #747 → #864。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#898](https://github.com/pocket-id/pocket-id/pull/898) | 2025-09-17 | be,fe,mig,test | 32 | 是 | 是 | [#814](https://github.com/pocket-id/pocket-id/issues/814) | feat: add user display name field (#898) |
| S2 | [#958](https://github.com/pocket-id/pocket-id/pull/958) | 2025-09-17 | be,fe,mig,test | 14 | 是 | 是 | [#906](https://github.com/pocket-id/pocket-id/issues/906) | feat: allow uppercase usernames (#958) |
| S3 | [#994](https://github.com/pocket-id/pocket-id/pull/994) | 2025-10-03 | be,fe,mig,test | 44 | 是 | 是 | [#867](https://github.com/pocket-id/pocket-id/issues/867) | feat: add the ability to make email optional (#994) |

#### A · spliit-app/spliit（web）

- 初态：`c3d8d3e50593`（2026-08-16，第一阶段 PR 的父提交）；第一到最后阶段之间共 0 个其他提交，其中 0 个改到链上的文件。
- 理由：Next.js + tRPC + Prisma/Postgres，仓库小（379 个文件）；四个 PR 都关联 issue #553；阶段之间没有其他提交插入；有 Playwright e2e；MIT。
- 风险：四个 PR 由同一作者同一天合并，是规划好的系列，阶段独立性要再核对；需要 Postgres（不支持 SQLite）。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#583](https://github.com/spliit-app/spliit/pull/583) | 2026-08-16 | be,fe,test | 6 | 否 | 是 | [#553](https://github.com/spliit-app/spliit/issues/553) | feat: global balance (#583) |
| S2 | [#584](https://github.com/spliit-app/spliit/pull/584) | 2026-08-16 | be,fe,js,test | 19 | 否 | 是 | [#553](https://github.com/spliit-app/spliit/issues/553), [#595](https://github.com/spliit-app/spliit/issues/595) | feat: expand group stats (#584) |
| S3 | [#586](https://github.com/spliit-app/spliit/pull/586) | 2026-08-16 | be,fe,js,test | 14 | 否 | 是 | [#553](https://github.com/spliit-app/spliit/issues/553) | feat: stats date range and expense drill-downs (#586) |
| S4 | [#588](https://github.com/spliit-app/spliit/pull/588) | 2026-08-16 | be,fe,js,test | 7 | 否 | 是 | [#553](https://github.com/spliit-app/spliit/issues/553) | feat: settle up in a currency other than the group's (#588) |

#### A · chrisvel/tududi（web）

- 初态：`56147587f7f4`（2026-09-20，第一阶段 PR 的父提交）；第一到最后阶段之间共 0 个其他提交，其中 0 个改到链上的文件。
- 理由：Express + Sequelize + React；链的初态同时支持 SQLite 和 Postgres；每个阶段都涉及权限、迁移和界面；阶段之间没有插入提交；MIT；近 6 个月 30 名作者。之后的工程事件可作附加的 DevOps/Data 阶段：#1993（2026-11-02）去掉 SQLite 只留 Postgres，附数据迁移指南；#2053 修复 SQLite JSON 列的导入。
- 风险：维护者一人占 81% 提交，需求是维护者自己开的 issue；PR 正文短，指令要从 diff 反推。当前 HEAD 只支持 Postgres。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#1571](https://github.com/chrisvel/tududi/pull/1571) | 2026-09-20 | be,fe,test | 10 | 否 | 是 | - | feat: per-user email verification switch and password generator in the Add user form (#157 |
| S2 | [#1576](https://github.com/chrisvel/tududi/pull/1576) | 2026-09-20 | be,fe,mig,test | 41 | 是 | 是 | - | feat: add admin, user and guest roles with capabilities (#1576) (#1577) |
| S3 | [#1578](https://github.com/chrisvel/tududi/pull/1578) | 2026-09-20 | be,fe,mig,test | 24 | 是 | 是 | - | feat: allow accounts without an email (#1578) (#1579) |
| S4 | [#1581](https://github.com/chrisvel/tududi/pull/1581) | 2026-09-20 | be,fe,mig,test | 37 | 是 | 是 | - | feat: add members from the People page and one People list (#1581) (#1582) |

#### A · karakeep-app/karakeep（web）

- 初态：`37c18b89ddcd`（2025-05-24，第一阶段 PR 的父提交）；第一到最后阶段之间共 11 个其他提交，其中 1 个改到链上的文件。
- 理由：Next.js + tRPC + Drizzle/SQLite；4 个阶段里 3 个带迁移；三名不同作者；只有 1 个干扰提交；3 万 star，活跃。
- 风险：AGPL-3.0；沙箱里要关掉爬虫和 LLM worker（Meilisearch、Chrome 容器可选）。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#1464](https://github.com/karakeep-app/karakeep/pull/1464) | 2025-05-24 | be,js,mig | 5 | 是 | 否 | [#1463](https://github.com/karakeep-app/karakeep/issues/1463) | feat: Add "deleted" webhook event (#1464) |
| S2 | [#1507](https://github.com/karakeep-app/karakeep/pull/1507) | 2025-05-31 | be,fe,js,mig,test | 26 | 是 | 是 | [#333](https://github.com/karakeep-app/karakeep/issues/333) | feat: Generate RSS feeds from lists (#1507) |
| S3 | [#1505](https://github.com/karakeep-app/karakeep/pull/1505) | 2025-06-01 | be,fe,js,mig,test | 19 | 是 | 是 | [#697](https://github.com/karakeep-app/karakeep/issues/697), [#1510](https://github.com/karakeep-app/karakeep/issues/1510) | feat: add user customisable default archive display behaviour (#1505) |
| S4 | [#1511](https://github.com/karakeep-app/karakeep/pull/1511) | 2025-06-01 | be,devops,fe,js,mig,test | 36 | 是 | 是 | [#126](https://github.com/karakeep-app/karakeep/issues/126) | feat: Add support for public lists (#1511) |

#### A · johanohly/AirTrail（data）

- 初态：`820a1b33b8d2`（2025-08-23，第一阶段 PR 的父提交）；第一到最后阶段之间共 6 个其他提交，其中 6 个改到链上的文件。
- 理由：四个阶段都带 Prisma 迁移：S1 自定义机型、S2 自定义航司、S3 把机场引用改成外键（已有数据要迁移）、S4 增加驾驶舱座位选项并改导入；对应提案 Data 领域的“数据模型演进与迁移、历史记录保持”；SvelteKit + Kysely/Postgres，有 Playwright；阶段间只有 6 个插入提交。导入清洗方向的备选链：#669 → #685 → #694 → #698（FR24、Miles & More 导入格式，四名不同作者，但后两个阶段不改数据库）。
- 风险：GPL-3.0；需要 Postgres；S1–S3 由维护者在一周内完成，阶段可能互相依赖实现细节；导入样例要自己合成。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#289](https://github.com/johanohly/AirTrail/pull/289) | 2025-08-23 | be,devops,fe,js,mig | 45 | 是 | 否 | - | feat: custom aircraft (#289) |
| S2 | [#290](https://github.com/johanohly/AirTrail/pull/290) | 2025-08-24 | be,fe,js,mig | 44 | 是 | 否 | - | feat: custom airlines (#290) |
| S3 | [#291](https://github.com/johanohly/AirTrail/pull/291) | 2025-08-26 | be,fe,js,mig | 27 | 是 | 否 | - | refactor: airport foreign keys (#291) |
| S4 | [#294](https://github.com/johanohly/AirTrail/pull/294) | 2025-08-29 | be,fe,js,mig | 7 | 是 | 否 | - | feat: add cockpit seats options (#294) |

#### A · David-Crty/databasement（devops）

- 初态：`6b3b4a97032b`（2026-09-29，第一阶段 PR 的父提交）；第一到最后阶段之间共 21 个其他提交，其中 5 个改到链上的文件。
- 理由：备份恢复、agent 失联检测、取消运行中的任务，直接对应提案 DevOps 的“重启与恢复”验收；Laravel + Livewire，应用库默认 SQLite；PR 正文详细（1.5k–6k 字符）并带截图；MIT。
- 风险：2025-10 才创建；一人占 89% 提交；需要额外的 Postgres/MySQL 容器作为被备份对象。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#642](https://github.com/David-Crty/databasement/pull/642) | 2026-09-29 | be,fe,test | 20 | 否 | 是 | [#635](https://github.com/David-Crty/databasement/issues/635) | fix: restore custom-format PostgreSQL snapshots serially, with parallel restore as an opti |
| S2 | [#671](https://github.com/David-Crty/databasement/pull/671) | 2026-10-06 | be,fe,mig,test | 34 | 是 | 是 | - | feat: detect lost agents while a backup command runs (#671) |
| S3 | [#674](https://github.com/David-Crty/databasement/pull/674) | 2026-10-06 | be,fe,mig,test | 44 | 是 | 是 | [#290](https://github.com/David-Crty/databasement/issues/290), [#539](https://github.com/David-Crty/databasement/issues/539) | feat: cancel a running backup or restore (#674) |
| S4 | [#686](https://github.com/David-Crty/databasement/pull/686) | 2026-10-10 | be,fe,mig,test | 20 | 是 | 是 | [#662](https://github.com/David-Crty/databasement/issues/662) | feat: bulk delete snapshots from the UI and API (#686) |

#### A · henrygd/beszel（devops）

- 初态：`087071605280`（2026-09-23，第一阶段 PR 的父提交）；第一到最后阶段之间共 172 个其他提交，其中 43 个改到链上的文件。
- 理由：PocketBase（Go + SQLite）中心服务 + agent + React 界面；仓库小（629 个文件）；近 6 个月 90 名作者；MIT；告警和 agent 行为可以通过 API 和界面验收。
- 风险：S1 到 S4 之间有 43 个干扰提交（这块改得频繁）；agent 需要在沙箱里有一个证书可控的本地 HTTPS 服务。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#2401](https://github.com/henrygd/beszel/pull/2401) | 2026-09-23 | be,fe,js,mig,test | 16 | 是 | 是 | [#391](https://github.com/henrygd/beszel/issues/391) | feat: add TLS certificate expiry check to HTTPS network monitors (#2401) |
| S2 | [#2389](https://github.com/henrygd/beszel/pull/2389) | 2026-09-24 | be,fe,js,mig,test | 10 | 是 | 是 | [#2381](https://github.com/henrygd/beszel/issues/2381) | feat: Add option to define which DNS server a DNS monitor queries (#2389) |
| S3 | [#2627](https://github.com/henrygd/beszel/pull/2627) | 2026-10-17 | be,fe,js,mig,test | 14 | 是 | 是 | [#391](https://github.com/henrygd/beszel/issues/391) | feat(alerts): add TLS certificate expiry alert for network monitors (#2627) |
| S4 | [#2673](https://github.com/henrygd/beszel/pull/2673) | 2026-10-21 | be,test | 3 | 否 | 是 | [#2660](https://github.com/henrygd/beszel/issues/2660) | fix(agent): re-check HTTPS monitor certificates hourly (#2673) |

#### A · lanedirt/OGameX（game）

- 初态：`f5aa7a52c0bb`（2026-03-18，第一阶段 PR 的父提交）；第一到最后阶段之间共 102 个其他提交，其中 19 个改到链上的文件。
- 理由：Laravel + MySQL 的浏览器游戏，规则在服务端，有舰队任务和管理员设置；战斗逻辑有确定性的 PHPUnit/Pest 测试；四个阶段围绕同一种任务类型逐步加规则；代码 MIT。
- 风险：README 声明美术和前端设计归 GameForge（同人项目），图片资源放进 benchmark 有版权风险，要替换或剥离；19 个干扰提交；需要 MySQL。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#1287](https://github.com/lanedirt/OGameX/pull/1287) | 2026-03-18 | be,fe,js,mig,test | 34 | 是 | 是 | - | feat: Add ACS Attack mission (mission type 2) (#1287) |
| S2 | [#1305](https://github.com/lanedirt/OGameX/pull/1305) | 2026-03-26 | be,test | 4 | 否 | 是 | [#1299](https://github.com/lanedirt/OGameX/issues/1299) | feat: enforce alliance_combat_system_on setting for ACS missions (#1305) |
| S3 | [#1370](https://github.com/lanedirt/OGameX/pull/1370) | 2026-04-11 | be,test | 5 | 否 | 是 | - | feat: Add acs attack loot distribution (#1370) |
| S4 | [#1427](https://github.com/lanedirt/OGameX/pull/1427) | 2026-05-26 | be,fe,test | 15 | 否 | 是 | - | feat: Add server-wide attack block (#1427) |

#### B · rommapp/romm（game）

- 初态：`7a6cecbbea7b`（2026-09-25，第一阶段 PR 的父提交）；第一到最后阶段之间共 299 个其他提交，其中 61 个改到链上的文件。
- 理由：FastAPI + SQLAlchemy/Alembic + Vue；存档、设备和同步可以做“存档与服务一致性”验收；近 6 个月 34 名作者；有 Playwright。
- 风险：AGPL-3.0；需要 MariaDB/Postgres + Redis；这块改得很快，有 61 个干扰提交；ROM 文件要用合成的。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#4674](https://github.com/rommapp/romm/pull/4674) | 2026-09-25 | be,fe,mig,test | 16 | 是 | 是 | [#4785](https://github.com/rommapp/romm/issues/4785), [#4786](https://github.com/rommapp/romm/issues/4786), [#4787](https://github.com/rommapp/romm/issues/4787) | feat(sync): tell a device when the save it holds was deleted here (#4674) |
| S2 | [#4768](https://github.com/rommapp/romm/pull/4768) | 2026-09-26 | be,mig,test | 24 | 是 | 是 | - | feat(sync): record a per-device save baseline to prove what did not change (#4768) |
| S3 | [#5170](https://github.com/rommapp/romm/pull/5170) | 2026-10-07 | be,mig,test | 17 | 是 | 是 | - | feat(sync): sync RetroArch Cloud Sync saves through save slots (#5170) |

#### B · sebadob/rauthy（backend）

- 初态：`2d47d6782913`（2026-06-06，第一阶段 PR 的父提交）；第一到最后阶段之间共 27 个其他提交，其中 13 个改到链上的文件。
- 理由：Rust（actix）+ SvelteKit，默认内嵌 Hiqlite（基于 SQLite），也可用 Postgres；token 里的 claim 可以直接用 API 验收；99% 提交带 PR 编号；Apache-2.0。
- 风险：Rust 编译慢；S3 是较大的协议功能（39 个文件）。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#1595](https://github.com/sebadob/rauthy/pull/1595) | 2026-06-06 | be,fe,mig,test | 19 | 是 | 是 | - | feat(scopes): emit custom attributes at token root per-scope (#1595) (#1597) |
| S2 | [#1604](https://github.com/sebadob/rauthy/pull/1604) | 2026-06-16 | be,fe,mig,test | 28 | 是 | 是 | [#1513](https://github.com/sebadob/rauthy/issues/1513), [#1601](https://github.com/sebadob/rauthy/issues/1601) | feat(clients): custom claims on `client_credentials` tokens (#1604) |
| S3 | [#1652](https://github.com/sebadob/rauthy/pull/1652) | 2026-07-23 | be,fe,mig,test | 39 | 是 | 是 | [#1639](https://github.com/sebadob/rauthy/issues/1639) | feat(oidc): RFC 8693 token exchange (#1652) |

#### B · getarcaneapp/arcane（devops）

- 初态：`eb0e5c3fbfd2`（2026-09-13，第一阶段 PR 的父提交）；第一到最后阶段之间共 0 个其他提交，其中 0 个改到链上的文件。
- 理由：Go（echo + gorm，SQLite）+ SvelteKit；链很紧凑（2 天，无干扰提交）；BSD-3；9k star。
- 风险：需要 Docker socket（Docker-in-Docker）和本地 git 远端；一人占 91% 提交。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#3932](https://github.com/getarcaneapp/arcane/pull/3932) | 2026-09-13 | be,fe,mig,test | 34 | 是 | 是 | [#1234](https://github.com/getarcaneapp/arcane/issues/1234), [#1434](https://github.com/getarcaneapp/arcane/issues/1434), [#1514](https://github.com/getarcaneapp/arcane/issues/1514) | feat: add Back up to Git sync mode and link existing projects to syncs (#3932) |
| S2 | [#3935](https://github.com/getarcaneapp/arcane/pull/3935) | 2026-09-13 | be,fe,mig,test | 23 | 是 | 是 | [#1234](https://github.com/getarcaneapp/arcane/issues/1234) | fix: allow defining git identity for pushes (#3935) |
| S3 | [#3937](https://github.com/getarcaneapp/arcane/pull/3937) | 2026-09-14 | be,fe,test | 10 | 否 | 是 | [#1234](https://github.com/getarcaneapp/arcane/issues/1234) | fix: add explicit env backup switch with warning for project backup (#3937) |
| S4 | [#3952](https://github.com/getarcaneapp/arcane/pull/3952) | 2026-09-14 | be,fe,test | 9 | 否 | 是 | [#1234](https://github.com/getarcaneapp/arcane/issues/1234), [#3929](https://github.com/getarcaneapp/arcane/issues/3929) | feat: carry pre-deploy hook and deploy options through gitops sync import (#3952) |

#### B · actualbudget/actual（web）

- 初态：`fee8fbccd128`（2026-05-17，第一阶段 PR 的父提交）；第一到最后阶段之间共 84 个其他提交，其中 6 个改到链上的文件。
- 理由：本地优先的 React 应用 + 同步服务，SQLite；近 6 个月 208 名作者；590 个 e2e 文件；MIT；维护状况最好的 Web 候选。
- 风险：单仓 4.6k 文件；近期很多 PR 由 AI 编写（标题带 [AI]，33% 提交带 AI 共同作者）；本地优先/CRDT 状态让持久化验收更复杂。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#7654](https://github.com/actualbudget/actual/pull/7654) | 2026-05-17 | be,fe,js,test | 13 | 否 | 是 | [#7900](https://github.com/actualbudget/actual/issues/7900) | Tag autocomplete v2 (#7654) |
| S2 | [#7882](https://github.com/actualbudget/actual/pull/7882) | 2026-05-19 | be,fe,test | 11 | 否 | 是 | - | Add ability to create tags on the fly in tag autocomplete (#7882) |
| S3 | [#7848](https://github.com/actualbudget/actual/pull/7848) | 2026-05-29 | be,fe,js,test | 17 | 否 | 是 | [#7797](https://github.com/actualbudget/actual/issues/7797), [#7798](https://github.com/actualbudget/actual/issues/7798) | Improve Tag Filter UX (#7848) |
| S4 | [#7919](https://github.com/actualbudget/actual/pull/7919) | 2026-06-04 | be,fe,js,mig | 17 | 是 | 否 | - | Hiding tags and tag table bulk actions (#7919) |

#### B · nicotsx/zerobyte（devops）

- 初态：`ca8248b2a062`（2026-02-18，第一阶段 PR 的父提交）；第一到最后阶段之间共 6 个其他提交，其中 4 个改到链上的文件。
- 理由：Bun + Hono + Drizzle/SQLite + React；恢复和进度对应 DevOps 恢复验收；7k star；PR 正文详细。
- 风险：AGPL-3.0；镜像里要带 restic/rclone；这条链只有一名作者。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#542](https://github.com/nicotsx/zerobyte/pull/542) | 2026-02-18 | be,fe,js,test | 18 | 否 | 是 | - | refactor: snapshot strip out base path (#542) |
| S2 | [#550](https://github.com/nicotsx/zerobyte/pull/550) | 2026-02-21 | be,devops,fe,js,test | 33 | 否 | 是 | [#91](https://github.com/nicotsx/zerobyte/issues/91), [#241](https://github.com/nicotsx/zerobyte/issues/241) | feat: restore snapshot as tar (#550) |
| S3 | [#551](https://github.com/nicotsx/zerobyte/pull/551) | 2026-02-21 | be,fe,js,test | 16 | 否 | 是 | - | feat: repository used space (#551) |
| S4 | [#571](https://github.com/nicotsx/zerobyte/pull/571) | 2026-02-25 | be,fe | 9 | 否 | 否 | [#412](https://github.com/nicotsx/zerobyte/issues/412) | feat: cache backup progress (#571) |

#### B · perber/leafwiki（web）

- 初态：`913d2dadb08f`（2026-01-04，第一阶段 PR 的父提交）；第一到最后阶段之间共 30 个其他提交，其中 15 个改到链上的文件。
- 理由：单个 Go 二进制 + SQLite + 磁盘上的 Markdown；73 个 e2e 文件；MIT。
- 风险：没有 SQL 迁移文件（schema 写在代码里）；15 个干扰提交；维护者主导。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#524](https://github.com/perber/leafwiki/pull/524) | 2026-01-04 | be,fe,test | 11 | 否 | 是 | - | feat: add viewer role (#524) |
| S2 | [#527](https://github.com/perber/leafwiki/pull/527) | 2026-01-04 | be,fe,test | 34 | 否 | 是 | [#474](https://github.com/perber/leafwiki/issues/474) | feature: add metadata to pages (#527) |
| S3 | [#528](https://github.com/perber/leafwiki/pull/528) | 2026-01-04 | be,fe,test | 32 | 否 | 是 | - | feat: allow edit without login (#528) |
| S4 | [#595](https://github.com/perber/leafwiki/pull/595) | 2026-01-14 | be,fe,test | 31 | 否 | 是 | [#551](https://github.com/perber/leafwiki/issues/551), [#552](https://github.com/perber/leafwiki/issues/552) | feat: branding settings page (#595) |

#### B · sysadminsmedia/homebox（web）

- 初态：`9e32c7cd7b24`（2026-03-19，第一阶段 PR 的父提交）；第一到最后阶段之间共 34 个其他提交，其中 13 个改到链上的文件。
- 理由：Go（chi + ent，SQLite）+ Nuxt；库存场景；有迁移；AGPL-3.0。
- 风险：只有 3 个阶段；13 个干扰提交。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#1327](https://github.com/sysadminsmedia/homebox/pull/1327) | 2026-03-19 | be,fe,mig,test | 42 | 是 | 是 | [#112](https://github.com/sysadminsmedia/homebox/issues/112), [#1501](https://github.com/sysadminsmedia/homebox/issues/1501) | Merge pull request #1327 from sysadminsmedia/mk/better-tags |
| S2 | [#1372](https://github.com/sysadminsmedia/homebox/pull/1372) | 2026-03-24 | be,fe,mig,test | 37 | 是 | 是 | - | Merge pull request #1372 from sysadminsmedia/mk/fractional-quantity |
| S3 | [#1481](https://github.com/sysadminsmedia/homebox/pull/1481) | 2026-05-10 | be,fe,test | 21 | 否 | 是 | - | feat: add support for external URL attachments (#1481) |

#### C · rajnandan1/kener（devops）

- 初态：`97b123a40b3f`（2026-10-08，第一阶段 PR 的父提交）；第一到最后阶段之间共 42 个其他提交，其中 10 个改到链上的文件。
- 理由：SvelteKit + Knex（默认 SQLite）；PR 正文详细并带截图；MIT。
- 风险：一人占 89% 提交；阶段之间的依赖较弱。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#869](https://github.com/rajnandan1/kener/pull/869) | 2026-10-08 | be,fe,js,test | 25 | 否 | 是 | [#862](https://github.com/rajnandan1/kener/issues/862) | Merge pull request #869 from rajnandan1/rajnandan1/fix-kener-issue-862 |
| S2 | [#878](https://github.com/rajnandan1/kener/pull/878) | 2026-10-19 | be,fe,js,test | 23 | 否 | 是 | [#932](https://github.com/rajnandan1/kener/issues/932) | feat(ssl): show certificate expiry, issuer and trust on SSL monitors (#878) |
| S3 | [#926](https://github.com/rajnandan1/kener/pull/926) | 2026-11-07 | be,fe,js,test | 17 | 否 | 是 | [#708](https://github.com/rajnandan1/kener/issues/708) | feat(monitors): add an inline member display for group monitors (#926) |

#### C · openfrontio/OpenFrontIO（game）

- 初态：`0ce00b16512f`（2026-11-03，第一阶段 PR 的父提交）；第一到最后阶段之间共 6 个其他提交，其中 1 个改到链上的文件。
- 理由：真正的多人游戏（TypeScript 客户端 + Node 游戏服务器）；近 6 个月 92 名作者；游戏核心是确定性的并有测试。
- 风险：开源仓库里没有数据库（对局记录归档到外部存储）；proprietary/ 目录是保留所有权利的资源，要排除；AGPL-3.0；52% 提交带 AI 共同作者。
- 构建时更正（2026-11-18）：#6091 比 #6080 先合并，已包含在下表的初态 `0ce00b1` 里。实际构建的题目 `cua-evo-openfrontio-001` 以 #6091 的父提交 `f4c878b` 为初态，阶段顺序为 #6091 → #6080 → #6212 → #6261，四个阶段都干净应用。下表保留调研时的原始顺序。

| 阶段 | PR | 合并日期 | 改动层 | 文件数 | 迁移 | 测试 | 关联 issue | 标题 |
|---|---|---|---|---|---|---|---|---|
| S1 | [#6080](https://github.com/openfrontio/OpenFrontIO/pull/6080) | 2026-11-03 | js,test | 7 | 否 | 是 | - | Record each player's team in team game records (#6080) |
| S2 | [#6091](https://github.com/openfrontio/OpenFrontIO/pull/6091) | 2026-11-03 | js,test | 2 | 否 | 是 | - | Keep friends on the same team in public Duos, Trios and Quads (#6091) |
| S3 | [#6212](https://github.com/openfrontio/OpenFrontIO/pull/6212) | 2026-11-04 | fe,test | 9 | 否 | 是 | - | Add keybinds to donate troops and gold to the player under the cursor 🤝 (#6212) |
| S4 | [#6261](https://github.com/openfrontio/OpenFrontIO/pull/6261) | 2026-11-04 | fe,test | 2 | 否 | 是 | - | fix(client): show clan tags as team names on team leaderboard (#6261) |

## 其他候选（按领域，已过全部硬门槛，未人工逐条审链）

下表取每个领域 `fit` 最高的项目；领域是按 topic/描述自动猜的，Game 和 Data 的猜测误差较大。完整列表和全部指标见 `shortlist.csv`。

### web（112 个）

| 仓库 | fit | 许可证 | star | 首次提交 | 作者 6m | 全栈提交 2y | 标记 | 简介 |
|---|---|---|---|---|---|---|---|---|
| [emdash-cms/emdash](https://github.com/emdash-cms/emdash) | 99.0 | MIT | 14471 | 2026-04-01 | 161 | 279 | - | EmDash is a full-stack TypeScript CMS based on Astro; the spiritual su |
| [autobrr/qui](https://github.com/autobrr/qui) | 89.3 | GPL-2.0 | 4804 | 2025-08-02 | 48 | 387 | - | A fast, single-binary qBittorrent web UI: manage multiple instances, a |
| [lklynet/aurral](https://github.com/lklynet/aurral) | 85.6 | MIT | 1970 | 2026-01-15 | 26 | 504 | solo-maintainer:0.94 | Find new music, get it, and play it, all on your own server. |
| [the-momentum/open-wearables](https://github.com/the-momentum/open-wearables) | 84.4 | MIT | 2802 | 2025-10-30 | 45 | 115 | - | Self-hosted platform to unify wearable health data through one AI-read |
| [immich-app/immich](https://github.com/immich-app/immich) | 84.0 | AGPL-3.0 | 119455 | 2022-02-03 | 181 | 399 | - | High performance self-hosted photo and video management solution. |
| [ulsklyc/yuvomi](https://github.com/ulsklyc/yuvomi) | 81.9 | MIT | 2369 | 2026-03-24 | 58 | 517 | - | One home instead of many subscriptions. Yuvomi is a self-hosted family |
| [CodeWithCJ/SparkyFitness](https://github.com/CodeWithCJ/SparkyFitness) | 81.1 | NOASSERTION | 6814 | 2025-06-21 | 39 | 672 | license-osi-text | SparkyFitness: Built for Families. Powered by AI. Track food, fitness, |
| [wealthfolio/wealthfolio](https://github.com/wealthfolio/wealthfolio) | 81.1 | AGPL-3.0 | 9469 | 2024-05-27 | 50 | 364 | large-tree | A beautiful, private, local-first personal finance tracker. Investment |
| [Stirling-Tools/Stirling-PDF](https://github.com/Stirling-Tools/Stirling-PDF) | 81.0 | NOASSERTION | 96846 | 2023-01-27 | 42 | 388 | large-tree,license-open-core | #1 PDF Application on GitHub that lets you edit PDFs on any device any |
| [lerd-env/lerd](https://github.com/lerd-env/lerd) | 80.8 | MIT | 1532 | 2026-03-17 | 18 | 354 | solo-maintainer:0.93 | Open-source local PHP development environment for Linux, macOS and Win |
| [ente/ente](https://github.com/ente/ente) | 79.8 | AGPL-3.0 | 30234 | 2022-11-01 | 80 | 406 | large-tree | 💚 End-to-end encrypted cloud for everything. |
| [toeverything/AFFiNE](https://github.com/toeverything/AFFiNE) | 79.6 | NOASSERTION | 74610 | 2022-07-18 | 44 | 438 | large-tree,license-open-core | There can be more than Notion and Miro. AFFiNE(pronounced [ə‘fain]) is |
| [HeyPuter/puter](https://github.com/HeyPuter/puter) | 79.5 | AGPL-3.0 | 44196 | 2024-03-02 | 63 | 159 | heavy-services:mariadb,minio,mysql,ollama | 🌐 The Internet Computer! Free, Open-Source, and Self-Hostable. |
| [we-promise/sure](https://github.com/we-promise/sure) | 79.3 | AGPL-3.0 | 16222 | 2024-02-02 | 236 | 770 | large-tree | The personal finance app for everyone (by everyone) |
| [grimmory-tools/grimmory](https://github.com/grimmory-tools/grimmory) | 78.9 | AGPL-3.0 | 4726 | 2024-12-13 | 42 | 270 | - | A self-hosted library for your ebooks, comics, and audiobooks |

### backend（25 个）

| 仓库 | fit | 许可证 | star | 首次提交 | 作者 6m | 全栈提交 2y | 标记 | 简介 |
|---|---|---|---|---|---|---|---|---|
| [better-auth/better-auth](https://github.com/better-auth/better-auth) | 85.9 | MIT | 30767 | 2024-08-10 | 180 | 109 | - | The most comprehensive authentication framework |
| [ferriskey/ferriskey](https://github.com/ferriskey/ferriskey) | 83.0 | Apache-2.0 | 764 | 2025-03-19 | 20 | 202 | - | FerrisKey is an open-source IAM solution designed for modern cloud-nat |
| [snapotter-hq/SnapOtter](https://github.com/snapotter-hq/SnapOtter) | 79.8 | AGPL-3.0 | 2987 | 2026-03-22 | 26 | 271 | large-tree,solo-maintainer:0.96,open-core:packages/enterprise | Open-source, self-hosted file-processing tool. Convert, compress, OCR, |
| [bucketeer-io/bucketeer](https://github.com/bucketeer-io/bucketeer) | 77.8 | Apache-2.0 | 486 | 2022-09-28 | 15 | 130 | - | Feature Flag Management and A/B Testing platform |
| [instantdb/instant](https://github.com/instantdb/instant) | 77.7 | Apache-2.0 | 10579 | 2024-08-22 | 11 | 265 | - | Instant is the best backend for AI-coded apps.  You get auth, permissi |
| [rmyndharis/OpenWA](https://github.com/rmyndharis/OpenWA) | 74.8 | MIT | 16965 | 2026-02-05 | 50 | 73 | solo-maintainer:0.95 | Free, Open Source, Self-Hosted WhatsApp API Gateway |
| [hexclave/hexclave](https://github.com/hexclave/hexclave) | 71.8 | NOASSERTION | 6893 | 2024-02-28 | 13 | 307 | license-osi-text | The user infrastructure platform. You choose the frontend, backend, an |
| [polarsource/polar](https://github.com/polarsource/polar) | 71.6 | Apache-2.0 | 10492 | 2023-01-26 | 17 | 904 | high-velocity:169/author/90d | Polar — A billing platform for the intelligence era |
| [DefGuard/defguard](https://github.com/DefGuard/defguard) | 70.8 | NOASSERTION | 2916 | 2022-10-21 | 9 | 201 | license-open-core | Zero-Trust access management with true WireGuard® 2FA/MFA |
| [juspay/hyperswitch](https://github.com/juspay/hyperswitch) | 70.2 | Apache-2.0 | 45792 | 2022-11-16 | 73 | 66 | heavy-services:clickhouse,kafka,opensearch | Open source, composable payments platform / PCI compliant / SaaS and S |
| [juspay/hyperswitch-prism](https://github.com/juspay/hyperswitch-prism) | 69.7 | Apache-2.0 | 1399 | 2025-04-30 | 50 | 15 | - | One library / Many payment processors / Scale to multiple processors w |
| [fosrl/pangolin](https://github.com/fosrl/pangolin) | 69.1 | NOASSERTION | 23830 | 2024-09-27 | 4 | 304 | license-open-core | Modern networking and security platform providing secure access and co |
| [sunchayn/nimbus](https://github.com/sunchayn/nimbus) | 65.7 | MIT | 347 | 2025-10-23 | 4 | 37 | solo-maintainer:0.97 | An API client that already knows your Laravel routes. Builds request f |
| [mlflow-oidc/mlflow-oidc-auth](https://github.com/mlflow-oidc/mlflow-oidc-auth) | 64.0 | Apache-2.0 | 134 | 2024-03-31 | 18 | 25 | solo-maintainer:0.86,ai-coauthored:0.93 | MLflow Access Control: authentication and access control for MLflow —  |
| [tinyauthapp/tinyauth](https://github.com/tinyauthapp/tinyauth) | 62.2 | AGPL-3.0 | 8512 | 2025-01-19 | 12 | 57 | solo-maintainer:0.87 | The tiniest OpenID Certified™ authorization and authentication server  |

### data（22 个）

| 仓库 | fit | 许可证 | star | 首次提交 | 作者 6m | 全栈提交 2y | 标记 | 简介 |
|---|---|---|---|---|---|---|---|---|
| [libredb/libredb-studio](https://github.com/libredb/libredb-studio) | 89.0 | MIT | 1339 | 2025-12-24 | 153 | 177 | heavy-services:keycloak,ollama,vault,large-tree | One browser tab for PostgreSQL, MySQL, Oracle, SQL Server, MongoDB, Re |
| [Priyanshu-byte-coder/devtrack](https://github.com/Priyanshu-byte-coder/devtrack) | 84.5 | MIT | 312 | 2026-05-10 | 230 | 193 | - | Open-source developer productivity dashboard - GitHub stats, PR metric |
| [ClickHouse/ClickStack](https://github.com/ClickHouse/ClickStack) | 84.4 | MIT | 10049 | 2023-09-12 | 70 | 226 | - | Resolve production issues, fast. An open source observability platform |
| [galaxy-io/filament](https://github.com/galaxy-io/filament) | 83.7 | Apache-2.0 | 329 | 2026-06-30 | 25 | 59 | - | Pluggable data replication with checkpointing, batching, and integrity |
| [OWOX/owox-data-marts](https://github.com/OWOX/owox-data-marts) | 83.7 | NOASSERTION | 237 | 2024-12-05 | 16 | 225 | license-open-core | Open-Source Self-Service Analytics Platform |
| [opengeos/GeoLibre](https://github.com/opengeos/GeoLibre) | 83.3 | MIT | 8699 | 2026-05-27 | 93 | 373 | solo-maintainer:0.87 | A lightweight, cloud-native GIS platform for visualizing, exploring, a |
| [geolens-io/geolens](https://github.com/geolens-io/geolens) | 82.3 | Apache-2.0 | 303 | 2026-06-03 | 11 | 418 | high-velocity:140/author/90d,solo-maintainer:0.99 | Self-hosted geospatial data catalog with semantic search (pgvector), O |
| [Edwardvaneechoud/Flowfile](https://github.com/Edwardvaneechoud/Flowfile) | 79.0 | MIT | 414 | 2024-11-09 | 4 | 216 | solo-maintainer:0.93 | Flowfile is a visual ETL tool and Python library combining drag-and-dr |
| [jorgepb96/nodus](https://github.com/jorgepb96/nodus) | 77.3 | AGPL-3.0 | 304 | 2026-06-14 | 4 | 286 | high-velocity:141/author/90d | Open-source research workspace for connecting sources, evidence, notes |
| [lancedb/lancedb](https://github.com/lancedb/lancedb) | 70.8 | Apache-2.0 | 11914 | 2023-03-17 | 136 | 24 | - | Developer-friendly OSS embedded retrieval library for multimodal AI. S |
| [PeerDB-io/peerdb](https://github.com/PeerDB-io/peerdb) | 69.4 | AGPL-3.0 | 3324 | 2023-06-07 | 33 | 88 | heavy-services:kafka,minio,mysql,temporal | Fast, Simple and a cost effective tool to replicate data from Postgres |
| [frappe/insights](https://github.com/frappe/insights) | 69.0 | AGPL-3.0 | 1045 | 2022-01-22 | 21 | 118 | - | Open Source Business Intelligence Tool |
| [sqlpage/SQLPage](https://github.com/sqlpage/SQLPage) | 68.5 | MIT | 2585 | 2022-08-01 | 7 | 71 | heavy-services:mariadb,mysql,postgis | Fast SQL-only data application builder. Automatically build a UI on to |
| [fredrikburmester/streamystats](https://github.com/fredrikburmester/streamystats) | 65.1 | None | 849 | 2024-10-11 | 14 | 117 | license-unclear | Streamystats is a statistics service for Jellyfin, providing analytics |
| [reflex-dev/reflex](https://github.com/reflex-dev/reflex) | 64.9 | Apache-2.0 | 29032 | 2022-11-18 | 72 | 104 | open-core:docs/enterprise | 🕸️ Web apps in pure Python 🐍 |

### devops（40 个）

| 仓库 | fit | 许可证 | star | 首次提交 | 作者 6m | 全栈提交 2y | 标记 | 简介 |
|---|---|---|---|---|---|---|---|---|
| [vavallee/bindery](https://github.com/vavallee/bindery) | 94.2 | MIT | 578 | 2026-04-11 | 54 | 347 | ai-coauthored:0.74 | Self-hosted ebook and audiobook manager: follows authors, searches Use |
| [PicPeak/picpeak](https://github.com/PicPeak/picpeak) | 91.4 | MIT | 370 | 2025-07-24 | 14 | 370 | solo-maintainer:0.9 | Open-source, self-hosted photo and video galleries for photographers a |
| [measure-sh/measure](https://github.com/measure-sh/measure) | 83.3 | Apache-2.0 | 1446 | 2023-08-11 | 14 | 154 | - | Measure helps mobile teams monitor and fix crashes, ANRs, bugs, and pe |
| [Community-VyProjects/VyManager](https://github.com/Community-VyProjects/VyManager) | 82.3 | GPL-3.0 | 498 | 2025-03-19 | 8 | 299 | - | Multi-tenant network management platform to configure, deploy, and mon |
| [GeiserX/Telegram-Archive](https://github.com/GeiserX/Telegram-Archive) | 80.2 | GPL-3.0 | 256 | 2025-11-25 | 11 | 140 | solo-maintainer:0.93 | Own your Telegram history. Automated, incremental backups with a local |
| [VoltiusApp/voltius](https://github.com/VoltiusApp/voltius) | 79.3 | AGPL-3.0 | 828 | 2026-04-29 | 9 | 274 | - | A lightning-fast, modern, local-first SSH/SFTP/Serial client. Real-tim |
| [artifact-keeper/artifact-keeper](https://github.com/artifact-keeper/artifact-keeper) | 75.7 | MIT | 1296 | 2026-01-14 | 89 | 32 | - | Open-source universal artifact registry. Drop-in Artifactory/Nexus alt |
| [ancsemi/Haven](https://github.com/ancsemi/Haven) | 75.3 | AGPL-3.0 | 1129 | 2026-02-11 | 25 | 274 | - | Self-hosted private chat: no cloud, no telemetry, no Big Tech. Discord |
| [vitodeploy/vito](https://github.com/vitodeploy/vito) | 73.5 | AGPL-3.0 | 3278 | 2023-07-02 | 13 | 203 | - | Free and Self-Hosted  Server Management Tool |
| [OpsiMate/OpsiMate](https://github.com/OpsiMate/OpsiMate) | 72.4 | AGPL-3.0 | 295 | 2025-06-20 | 99 | 148 | ai-coauthored:0.56 | Open-source alert management for NOC/DevOps teams: one queue for Grafa |
| [RackulaLives/Rackula](https://github.com/RackulaLives/Rackula) | 71.8 | MIT | 1793 | 2025-12-25 | 6 | 58 | solo-maintainer:0.91,ai-coauthored:0.86 | rack layout designer |
| [gnacho/netpulse](https://github.com/gnacho/netpulse) | 71.5 | AGPL-3.0 | 368 | 2026-07-31 | 8 | 280 | high-velocity:146/author/90d | PWA dashboard for monitoring OpenWrt/GL.iNet home networks: fleet stat |
| [cloud-in-a-bottle/cloud-in-a-bottle](https://github.com/cloud-in-a-bottle/cloud-in-a-bottle) | 70.8 | AGPL-3.0 | 1249 | 2026-04-17 | 5 | 90 | - | Deploy, use, and share web apps on a server you control. Your apps, da |
| [0xfurai/peekaping](https://github.com/0xfurai/peekaping) | 69.2 | MIT | 1225 | 2025-06-22 | 9 | 65 | heavy-services:kafka,mongo,mysql,rabbitmq,zookeeper,solo-maintainer:0.97,ai-coauthored:0.52 | Best Uptime Kuma Alternative |
| [TheDuffman85/crowdsec-web-ui](https://github.com/TheDuffman85/crowdsec-web-ui) | 69.0 | AGPL-3.0 | 1119 | 2025-03-19 | 4 | 60 | - | A self-hosted dashboard for CrowdSec: investigate alerts, manage decis |

### game（11 个）

| 仓库 | fit | 许可证 | star | 首次提交 | 作者 6m | 全栈提交 2y | 标记 | 简介 |
|---|---|---|---|---|---|---|---|---|
| [phase-rs/phase](https://github.com/phase-rs/phase) | 80.3 | Apache-2.0 | 331 | 2026-03-23 | 156 | 719 | - | A rules engine and game client — Rust + WASM + React |
| [reviactyl/panel](https://github.com/reviactyl/panel) | 73.8 | MIT | 170 | 2025-06-12 | 5 | 201 | - | Reviactyl is a modern and open-source game server management panel bui |
| [opensro-dev/opensro](https://github.com/opensro-dev/opensro) | 68.9 | AGPL-3.0 | 104 | 2026-09-27 | 21 | 216 | high-velocity:128/author/90d,solo-maintainer:0.91,ai-coauthored:0.77 | 🏯 Silkroad Online v1.150 rebuilt end to end: a WebGPU browser client 🎮 |
| [OpenMouse-Project/openmouse](https://github.com/OpenMouse-Project/openmouse) | 61.8 | AGPL-3.0 | 2966 | 2026-07-27 | 27 | 94 | - | Browser-based control panel for supported gaming mice — change DPI, po |
| [Chnapy/PKVault](https://github.com/Chnapy/PKVault) | 61.1 | NOASSERTION | 366 | 2025-09-30 | 7 | 142 | solo-maintainer:0.93,license-osi-text | Centralized Pokemon storage management & Pokedex app |
| [mholzi/beatify](https://github.com/mholzi/beatify) | 60.2 | MIT | 239 | 2025-12-18 | 9 | 236 | high-velocity:160/author/90d,solo-maintainer:0.97,ai-coauthored:0.91 | 🎵 Music quiz party game for Home Assistant with two modes, guess the r |
| [SihanXU/openworld](https://github.com/SihanXU/openworld) | 59.6 | NOASSERTION | 131 | 2026-09-30 | 5 | 26 | large-tree,license-osi-text | OpenWorld RPG: a pixel-art open-world RPG in the browser, with the eng |
| [Open-Historia/open-historia](https://github.com/Open-Historia/open-historia) | 49.8 | AGPL-3.0 | 179 | 2026-03-01 | 7 | 47 | solo-maintainer:0.88 | An open source alternative to Pax Historia |
| [franciscoBSalgueiro/en-croissant](https://github.com/franciscoBSalgueiro/en-croissant) | 45.1 | GPL-3.0 | 2046 | 2022-09-19 | 33 | 36 | - | The Ultimate Chess Toolkit |

## 未通过新近门槛但仍值得参考的老项目

这些项目 2022 年前就已存在（不满足 G2），但维护、可追溯和全栈门槛都满足。如果放宽“仓库较新”的要求，可以从这里补充：

| 仓库 | fit | 许可证 | 首次提交 | 作者 6m | 简介 |
|---|---|---|---|---|---|
| [go-gitea/gitea](https://github.com/go-gitea/gitea) | 89.0 | MIT | 2014-02-11 | 188 | Git with a cup of tea! Painless self-hosted all-in-one software develo |
| [seerr-team/seerr](https://github.com/seerr-team/seerr) | 82.6 | MIT | 2020-08-15 | 40 | Open-source media request and discovery manager for Jellyfin, Plex, an |
| [strapi/strapi](https://github.com/strapi/strapi) | 82.4 | NOASSERTION | 2015-10-01 | 153 | 🚀 Strapi is the leading open-source headless CMS. It’s 100% JavaScript |
| [mealie-recipes/mealie](https://github.com/mealie-recipes/mealie) | 82.3 | AGPL-3.0 | 2020-12-24 | 114 | Mealie is a self hosted recipe manager and meal planner with a RestAPI |
| [payloadcms/payload](https://github.com/payloadcms/payload) | 81.2 | MIT | 2018-04-13 | 71 | Payload is the open-source, fullstack Next.js framework, giving you in |
| [LibrePhotos/librephotos](https://github.com/LibrePhotos/librephotos) | 81.0 | MIT | 2017-06-15 | 17 | A self-hosted open source photo management service.  |
| [GladysAssistant/Gladys](https://github.com/GladysAssistant/Gladys) | 80.6 | Apache-2.0 | 2015-06-05 | 15 | A privacy-first, open-source home assistant |
| [supabase/supabase](https://github.com/supabase/supabase) | 80.4 | Apache-2.0 | 2019-10-12 | 354 | The Postgres development platform. Supabase gives you a dedicated Post |
| [inventree/InvenTree](https://github.com/inventree/InvenTree) | 80.2 | MIT | 2017-03-23 | 62 | Open Source Inventory Management System |
| [blakeblackshear/frigate](https://github.com/blakeblackshear/frigate) | 79.5 | MIT | 2019-01-26 | 50 | NVR with realtime local object detection for IP cameras |
| [usememos/memos](https://github.com/usememos/memos) | 78.9 | MIT | 2021-12-08 | 70 | Memos is an open-source, self-hosted note-taking app that brings your  |
| [apache/airflow](https://github.com/apache/airflow) | 78.6 | Apache-2.0 | 2014-10-06 | 620 | Apache Airflow - A platform to programmatically author, schedule, and  |
| [FOSSBilling/FOSSBilling](https://github.com/FOSSBilling/FOSSBilling) | 78.6 | Apache-2.0 | 2012-01-23 | 18 | Empower your hosting business with FOSSBilling, the free and open-sour |
| [elabftw/elabftw](https://github.com/elabftw/elabftw) | 78.5 | AGPL-3.0 | 2012-03-03 | 29 | :notebook: eLabFTW is the most popular open source electronic lab note |
| [navidrome/navidrome](https://github.com/navidrome/navidrome) | 77.6 | GPL-3.0 | 2016-02-23 | 59 | 🎧 Your Personal Streaming Service  |
| [apache/superset](https://github.com/apache/superset) | 77.4 | Apache-2.0 | 2015-07-02 | 398 | Apache Superset is a Data Visualization and Data Exploration Platform |
| [super-productivity/super-productivity](https://github.com/super-productivity/super-productivity) | 76.4 | MIT | 2016-12-30 | 173 | Super Productivity is an advanced todo list app with integrated Timebo |
| [TryGhost/Ghost](https://github.com/TryGhost/Ghost) | 76.3 | MIT | 2013-05-04 | 149 | Independent technology for modern publishing, memberships, subscriptio |
| [pretix/pretix](https://github.com/pretix/pretix) | 76.0 | NOASSERTION | 2014-09-08 | 70 | Ticket shop application for conferences, festivals, concerts, tech eve |
| [woocommerce/woocommerce](https://github.com/woocommerce/woocommerce) | 75.7 | GPL-2.0 | 2011-08-09 | 217 | A customizable, open-source ecommerce platform built on WordPress. Bui |

## 被排除的常见类型

- LLM/agent 为核心功能的应用（如 dify、LibreChat、open-webui、paperclip）：在当前候选池中占比很高，但核心行为依赖模型调用，离线沙箱里难以确定性验收。打了 `llm-core` 标记，没删，可在 CSV 里查到。
- 非自由许可证：outline（BUSL）、fizzy 和 sessy（O'Saasy）、job-ops（Commons Clause）、whisper-money（CC BY-NC）等。
- open-core 项目（ee/ 或 proprietary/ 目录另有商业许可，如 formbricks、documenso、chatwoot、Dokploy）：开源部分可用，但构建题目时要避开商业目录，标记为 `license-open-core`。
- 历史不可追溯：直推主干、PR 引用比例低（如 solidtime 0.4%、whodb 4%、coolify 22%）。
- 浏览器游戏大多只有前端（pokerogue、keybr）或只有服务端协议实现（Minecraft 服务器类），不满足跨层要求。

## 已知局限

- 领域是自动猜的，推荐清单里的领域是人工定的。
- “跨层提交”按文件路径和扩展名分类（前端/后端/迁移/测试/运维），对单体框架（Rails、Laravel、Django 模板）可能偏高，对纯 TypeScript 单仓可能偏低。
- PR/issue 证据只对 190 个排名靠前的仓库采集（未登录的 Search API 每分钟 10 次）。推荐链里的关联 issue 合并了 PR 正文里的 closes/fixes 引用和 PR 页面上的 issue 链接，后者可能包含正文顺带提到的 issue。
- 匿名 git 克隆在约 1200 个仓库后被 GitHub 限流约 30 分钟，之后自动重试补齐；少数仓库克隆失败（见 `candidates.csv` 中缺失的行）。
- 推荐链里有几条是同一作者在一两天内连续合并的（spliit、tududi、arcane），是作者规划好的系列改动，阶段之间的独立性要在构建题目时再核对。
- star 数没有作为门槛。2026 年创建的高 star 仓库里有一部分增长异常（例如短期内数万 star、主要由一名作者加大量 AI 提交构成），排序时用单人占比和提交速度做了扣分，但没有逐个核实。

## 复现

脚本在 `.local/repo-scout/scripts/`（未纳入 git），顺序：`build_pool.py` → `filter_pool.py` → `git_metrics.py` → `trace2.py` / `authors6m.py` → `env_probe.py` → `score.py` → `chain_miner.py` → `pr_evidence.py` → `curated_chain.py` / `pr_pages.py` → `report.py` → `make_report.py`。需要代理 `http://127.0.0.1:7896`；没有 GitHub token 时 Search API 每分钟 10 次。

数据文件在 `docs/research/repo-scout-2026-11-18/`（`docs/research/` 在 .gitignore 里，只存本地）：

- `candidates.csv`：所有算过 git 指标的仓库（含未通过门槛的），每行一个仓库。
- `shortlist.csv`：通过全部硬门槛、去掉 LLM 核心和非自由许可证后的仓库。
- `curated_chains.json`：人工挑选的需求链，含每阶段的合并提交、父提交、改动文件、层、共享文件和干扰提交数。
- `recommendations.json`：推荐清单的结构化版本。
