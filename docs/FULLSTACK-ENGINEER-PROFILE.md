全栈工程师招聘画像与 CUA Benchmark 的论文动机
================================================

相关论文分析、持续全栈任务的数据设计和评测路线见 [CUA + SWE 调研报告](CUA-SWE-RESEARCH-REPORT.md)。本文保留招聘样本及其对研究动机的支持边界。

检索日期：2026-11-09（Asia/Shanghai）。结论：本次岗位样本支持把全栈工程师定义为**跨界面、服务和数据实现产品能力，并对验证、交付与后续运行承担责任的工程角色**。[G]、[A]、[S]、[T2]、[L]

这是目的性定性采样：从 Google、AWS、Microsoft AI、Stripe、Atlassian、Linear 选取七份官方英文岗位，再补入腾讯、阿里巴巴、字节跳动的四份中国大陆中文岗位，共 **九家公司、十一份岗位**，兼顾不同资历与业务方向。不是随机抽样，也没有覆盖非科技行业；不能据此估计全市场比例，或声称每名全栈工程师都承担下列全部职责。国内样本中三份以 AI/Agent 为岗位方向，另一份聚焦验收自测平台；地域覆盖有所扩展，但不能据此比较中外岗位分布或推断 AI 技能的市场普及率。

十一份岗位均已获取官方正文并核对；国内动态网页通过各公司招聘站的公开详情接口核查。可复核资料包括 [来源与短引文记录](research/fullstack-profile-2026-11-09/sources.json)、[BibTeX](research/fullstack-profile-2026-11-09/sources.bib) 和[国内岗位核查说明](research/fullstack-profile-2026-11-09/china-jobs-notes.md)。记录保存岗位名称、URL、资历、访问日、官方日期字段、响应校验哈希及缓存路径。访问日不是发布日期，更新时间不改写为首次发布；正文可读取不保证后续仍接受申请。筛选之外的页面不计入正文样本。

**一、官方岗位具体要求**

| 来源 | 公司与岗位 | 招聘正文的直接证据（转述） |
| --- | --- | --- |
| [G] | Google — Software Engineer III, Full Stack；Mid | 最低要求包含 C++/Python/Java 与 JavaScript/TypeScript，以及前端框架、全栈或 API 开发经验。职责覆盖设计、开发、测试、部署、维护、代码评审和故障定位。系统健康、测试工程与可访问性属于首选资质。 |
| [A] | AWS — SDE II, Full stack, IVS Control Plane | 联合开发控制台 UI、后端和公共 API，维护 CDK 基础设施；承担测试、性能、可观测性、安全、代码与设计评审、值班、指标、告警和 runbook。 |
| [M] | Microsoft AI — Full Stack ML Efficiency & Observability | 将研究者和产品经理需求转换成容量管理及模型性能界面，对接调度器和训练框架 API。React/TypeScript、浏览器机制、性能、可访问性、跨浏览器兼容、Visual Studio/VS Code 调试属于首选资质，不能都写成最低门槛。 |
| [S] | Stripe — Full Stack Engineer, Builder Experience；最低五年后端和/或全栈经验 | 从问题识别、原型、用户测试、效果衡量到规模化交付；跨后端、数据源、内部平台和用户界面；处理模糊需求，兼顾可靠性、安全、隐私、权限与可维护性。 |
| [T1] | Atlassian — Full Stack Software Engineer；最低四年 JS/TS 经验 | REST API、React 组件、后端监控、CI/CD、CMS 集成和可靠性；Git 协作、跨浏览器开发与 UX 合作。 |
| [T2] | Atlassian — Senior Fullstack Software Engineer, DX | 后端/API、复杂 SQL 和 React；从不完整需求形成方案；责任覆盖架构、实现、自测、发布、监控和反馈迭代，并包含评审与工程质量。 |
| [L] | Linear — Senior / Staff Fullstack Engineer | 从数据库模型、GraphQL 到 UI 交付完整功能；性能分析、同步与实时协作、监控和事件响应；关注产品体验、自主决策与异步协作。 |
| [CN-T1] | 腾讯 — 智能体- Agent Harness 全栈工程师- WorkBuddy/CodeBuddy；深圳 | 职责覆盖前端、后端、数据存储与部署运维，以及开发者工具和用户反馈迭代；要求代码质量、自动化测试和文档。开源作品、自建 AI 产品与从零搭建平台经验属于加分项。 |
| [CN-T2] | 腾讯 — 微信支付-全栈开发工程师；深圳 | 负责验收自测平台、用例编排、执行调度、失败分析、断言检查和质量度量；改善交付质量、回归效率与平台稳定性。测试平台、执行引擎和研发效能工具经验属于优先项。 |
| [CN-A] | 阿里巴巴 — 千问办公-AI Agent 全栈开发工程师-企业级方向；杭州，三年以上研发经验 | 从桌面交互、接口到数据完成交付；承担权限审计、CI/CD、容器交付、灰度、日志与调用链排障，参与需求评审和验收。要求前后端工程与 AI 应用实践；桌面运行时、企业集成等经验属于优先项。 |
| [CN-B] | 字节跳动 — AI全栈开发工程师 - 抖音研发；北京，社招/正式 | 职责涉及安全平台与智能体开发；要求前后端、API、数据库等基础，业务抽象、系统设计与工程质量。独立完成页面、接口、数据至部署验证的完整交付明确属于加分项，不能改写为最低门槛。 |

国内岗位的时间与资历说明：

| 来源 | 官方时间字段（北京时间） | 需要保留的限定 |
| --- | --- | --- |
| [CN-T1] | 更新于 2026-09-19 | 工作年限字段为五年以上；这是 AI 基础设施方向，LLM/Agent 专业要求不推广为通用岗位要求。 |
| [CN-T2] | 更新于 2026-10-13 | 年限字段为三年以上，正文为一年及以上，官方数据不一致；不归纳成单一门槛。职责偏质量平台，不能单凭此岗证明全部 UI/API/数据库广度。 |
| [CN-A] | API 发布与修改字段均为 2026-11-03 16:05:15 | API 未提供可确认的投递状态；只确认官方正文可读取。Agent/MCP 等属于该业务方向要求。 |
| [CN-B] | API 发布字段为 2026-08-07 12:34:51 | 日期来自公开接口，非页面可见日期；没有推断最低工作年限。完整部署验证经验是加分项。 |

国内样本补充了三个具体观察：腾讯把回归效率写进质量平台职责；阿里把权限、灰度和运行诊断放进全栈交付；字节明确区分工程基础与完整交付的加分经验。[CN-T2]、[CN-A]、[CN-B] 这些证据加强了“实现之后还需验证与运行”的研究动机，但不构成所有国内岗位的共同要求。

**二、可用于论文的岗位画像**

以下是对样本的研究者归纳，不是统一职业标准，也不是每家公司的共同最低要求。

| 画像维度 | 可观察的工程行为 | 依据 |
| --- | --- | --- |
| 跨层实现 | 将一个用户功能落实为 UI、API、服务和数据模型的协调修改 | [A]、[T2]、[L]、[CN-T1]、[CN-A] |
| 需求与产品判断 | 澄清模糊需求、验证原型、根据反馈和效果迭代 | [S]、[T2]、[L] |
| 工程质量 | 编写和执行测试，诊断失败，兼顾性能、可靠性、安全和可维护性 | [G]、[A]、[S]、[T2]、[CN-T2]、[CN-B] |
| 交付与运行 | 部署、监控、定位运行故障，维护指标和操作说明 | [G]、[A]、[T1]、[T2]、[CN-T1]、[CN-A] |
| 协作与自主性 | 与产品、设计及其他工程团队对齐方案，进行评审、文档与交付说明 | [G]、[M]、[S]、[T2]、[L]、[CN-T1]、[CN-A] |

框架清单适合用于选择实现栈，但论文的构念应放在上述行为上。比如 Linear 明确不要求掌握其列出的所有技术，Stripe 将具体语言经验列为首选，更看重基础与学习能力。[L]、[S] 这支持以跨栈任务评估可迁移工程能力，而不是把某个框架的熟练程度等同于全栈能力。

**三、从岗位证据到 benchmark：哪些是我们的设计推论**

招聘要求能支持“跨层、跨生命周期的责任范围”；完整桌面、GUI/CLI/API 权限模式、干净副本验证和回归门槛，则是我们据此选择的评测机制。尤其不能从这些岗位推出“全栈工程师必须只使用 GUI”。Microsoft 明示 IDE 调试，但数据库知识和浏览器开发经验也不等于必须操作独立数据库 GUI。[M]、[T2]、[L]

建议把每条数据的单位定义为**持续的软件交付事件**，保留同一项目、数据库和运行服务，并将验收拆成以下维度：

| 招聘支持的职责 | 建议任务设计 | 可执行验收（研究设计） |
| --- | --- | --- |
| UI/API/数据联合实现 | 增加贯通数据库、接口和浏览器的业务功能 | 实际浏览器交互 + API 行为 + 持久化状态一致 |
| 测试和维护责任 | 对已有功能做变更并保留旧行为 | 新功能 fail-to-pass、旧功能 pass-to-pass 分开报告 |
| 运行诊断和可靠性 | 注入配置、超时或连接故障，让 agent 查日志、修复并验证恢复 | 健康探针、用户流程、数据不变量和恢复耗时 |
| 交付和监控 | 本地部署/重启、配置检查、失败回滚 | 重启后可用、状态保留、上一版本恢复成功 |
| 需求澄清和迭代 | 同一项目追加三至五次需求，后续需求依赖前序实现 | 每阶段验收 + 最终累计回归；报告早期失败如何影响后续阶段 |
| 评审和交接 | 提交变更、迁移说明、复现步骤和测试证据 | 说明与实际差异、日志及验证结果一致；主观质量单列人工评审 |

数据库迁移、精确的回归分组以及三至五阶段安排是我们的操作化选择，不是这十一份招聘材料共同逐字列出的要求。成功应按产品行为、状态与交付证据判断，不按打开窗口数量或应用切换次数判断。

建议实验条件：

- 仓库与终端工具条件：明确是否允许直接访问运行中服务，避免含糊使用“code-only”标签。
- CLI/API 条件：允许程序化操作代码、服务和数据，但不给截图及鼠标键盘工具。
- GUI+CLI/API 条件：保持相同任务、初态和预算，额外提供完整桌面交互。
- GUI-only 可作为补充消融条件，说明其 CLI 是通过屏幕中的终端输入，外部 agent 工具只能截图和键鼠。

DOM、CDP、Playwright 等浏览器自动化工具必须单独声明是否开放，否则会混淆视觉 GUI 带来的增益。建议同时报告功能、回归、运行恢复、权限合规、耗时和成本；“全部必要门槛满足”的联合成功率作为主指标，其余分项解释失败原因。

**四、论文的论证方式与可用表述**

建议采用“岗位证据 → 工程职责 → 可观察任务 → 评估指标”的论证链。招聘材料为任务覆盖范围提供现实动机；它们不能替代与已有 benchmark 的系统比较，也不能单独证明本 benchmark 具有首创性或能判定完整职业替代。

可使用的中文表述（研究者写作建议）：

> 我们对九家科技公司十一份官方全栈岗位进行目的性定性分析，其中包括腾讯、阿里巴巴和字节跳动的四份中国大陆岗位，提取跨层实现、需求迭代、工程质量、交付运行和协作责任。基于这一职责范围，我们评估 agent 能否在明确工具权限下，持续修改运行中的应用，验证新增行为并保持已有功能与数据状态。GUI 的作用通过能力条件对照进行检验。

对应英文草稿：

> We use a purposive qualitative sample of eleven official full-stack job postings from nine technology companies, including four mainland China roles at Tencent, Alibaba, and ByteDance, to motivate the scope of our evaluation. We operationalize cross-layer implementation, validation, delivery, and operational responsibility as observable tasks in persistent development environments. We evaluate GUI access as an experimental capability alongside explicit CLI and API permissions, rather than assuming that full-stack work requires GUI-only interaction.

两段是我们提出的论文表述，不是招聘原文。建议在论文中引用 [G]、[A]、[S]、[T2]、[L]、[CN-T1]、[CN-T2]、[CN-A]、[CN-B]，并将来源表放进附录。

对现有 Taskboard 样例的定位：它提供功能、API、CLI、SQLite 迁移和部分回归的基础任务。当前 HTML marker 检查还不能验证真实浏览器交互，也没有跨阶段需求、部署恢复或 agent 过程合规的完整验收。因此应将其描述为 benchmark seed，而不是已经覆盖全部岗位画像。

**五、研究边界与后续补证**

- 当前样本包括七份英文岗位和四份中国大陆中文岗位，均来自科技企业，且多个岗位偏高级；国内样本偏向 AI/Agent 与研发效能方向，论文应说明地域、行业、方向和资历限制。
- 必须区分职责、最低要求、首选资质；不要把高级岗位责任推广到所有级别。
- 招聘文案是雇主期望，不是实际工作时间分布；需要工程师访谈或真实 issue/PR/运维记录补充生态有效性。
- 扩充样本时预先制定行业、规模、资历和地域配额，固定纳入排除规则；采用双人职责编码并保留分歧处理记录。
- 不能依据单次截面声称岗位要求“越来越”怎样，也不能宣称某个技能在全市场占多少比例。

来源（官方页面；访问于 2026-11-09）
----------------------------------

[G]: https://www.google.com/about/careers/applications/jobs/results/117847898560832198-software-engineer-iii-full-stack
[A]: https://www.amazon.jobs/en/jobs/10579300/software-dev-engineer-ii-full-stack-amazon-interactive-video-service-ivs-control-plane
[M]: https://job-boards.greenhouse.io/microsoftcorporation/jobs/4402840009
[S]: https://stripe.com/careers/listing/full-stack-engineer-builder-experience/8206731
[T1]: https://www.atlassian.com/company/careers/details/25561
[T2]: https://www.atlassian.com/company/careers/details/26664
[L]: https://linear.app/careers/d3bc1ced-3ce4-4086-a050-555055dbb1ff
[CN-T1]: https://careers.tencent.com/jobdesc.html?postId=2098252336337170432
[CN-T2]: https://careers.tencent.com/jobdesc.html?postId=2102665620272361472
[CN-A]: https://talent-holding.alibaba.com/off-campus/position-detail?lang=zh&positionId=100053640015
[CN-B]: https://jobs.bytedance.com/experienced/position/7671143217518250293/detail

- [G] Google — Software Engineer III, Full Stack。
- [A] AWS — Software Dev Engineer II – Full stack, IVS Control Plane，Job ID 10579300。
- [M] Microsoft AI — Full Stack ML Efficiency & Observability，Job ID 4402840009。
- [S] Stripe — Full Stack Engineer, Builder Experience，Job ID 8206731。
- [T1] Atlassian — Full Stack Software Engineer，Job ID 25561。
- [T2] Atlassian — Senior Fullstack Software Engineer, DX，Job ID 26664。
- [L] Linear — Senior / Staff Fullstack Engineer。
- [CN-T1] 腾讯 — 智能体- Agent Harness 全栈工程师- WorkBuddy/CodeBuddy，Post ID 2098252336337170432。
- [CN-T2] 腾讯 — 微信支付-全栈开发工程师，Post ID 2102665620272361472；验收自测平台是正文方向说明。
- [CN-A] 阿里巴巴 — 千问办公-AI Agent 全栈开发工程师-企业级方向，Position ID 100053640015。
- [CN-B] 字节跳动 — AI全栈开发工程师 - 抖音研发，岗位代码 A165418A，Post ID 7671143217518250293。
