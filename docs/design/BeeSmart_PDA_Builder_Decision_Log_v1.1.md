# BeeSmart PDA Builder 决策记录 v1.1

| 属性 | 内容 |
|---|---|
| 状态 | 已冻结（SRS v1.1 配套决策基线） |
| 日期 | 2026-12-30 |
| 关联文档 | [SRS v1.1](BeeSmart_PDA_Builder_SRS_v1.1.md)、[需求追溯矩阵 v1.1](BeeSmart_PDA_Builder_Requirement_Traceability_v1.1.md) |
| 用途 | 继承 v1.0 决策，并记录本次局部修订的补充决策及待 TDD 项 |

v1.1 保留 v1.0 已确认决策，仅补充下列项目并修正相关规则；不重新设计产品或扩大已批准范围。本记录与 SRS v1.1 同步冻结；后续决策变更记入新版本。

## 1. 状态定义

- **Confirmed**：用户已明确决定，或此前业务基线已经明确；SRS 按 Must 写入，不重新列为待确认。
- **Adopted**：来自源码研究的产品建议，经本轮评审决策纳入 SRS。
- **Deferred to TDD**：产品行为/验收目标已确定，具体技术实现留给 TDD / Implementation Plan。
- **Open input**：确实缺少量化或设备输入；不影响已确认产品范围。
- **Rejected / Out of scope**：明确不采用或不属于本期。

## 2. 已确认及继承的产品决策

| ID | 状态 | 决策 | 来源 / 影响 |
|---|---|---|---|
| D-001 | Confirmed | 产品采用 Odoo 18 CE + OWL；保留已验证的共享 OWL Runtime。 | 原 SRS 指令、TV-01/02/03；不引入其他框架 Runtime。 |
| D-002 | Confirmed | Runtime 保持业务无关，不内置 WMS、货主、托盘、产品、LOT/SN、货位、作业类型或状态机分支。托盘与非托盘模式共用 Runtime、组件、配置和动作机制。 | Design Baseline §1–2；TV-01/02；SRS GEN-001、WMS-001。 |
| D-003 | Confirmed | 唯一 Page Definition JSON 同时用于 Designer 编辑、校验、预览、保存和 Runtime 渲染；不建立 Designer 专用配置语言。 | 本轮补充决策；SRS GEN-002、PAGE-001、PAGE-009、RUN-010。 |
| D-004 | Confirmed | Component、Plugin、ORM Action 元数据须驱动 Designer 自动发现、属性编辑、参数配置、事件配置和变量绑定；标准扩展不要求修改 Runtime 或 Designer 核心。特殊组件可提供自定义属性编辑器，但仍写入同一 JSON。 | 本轮补充决策；SRS COMP-002..004、PLUG-002/003、ORM-002。 |
| D-005 | Confirmed | PDA 页面采用流式布局：固定头部、滚动内容区、固定操作栏；内容支持纵向、横向、卡片网格及必要嵌套容器，不建设自由坐标画布。 | 本轮补充决策覆盖研究报告中“纵向流式”单一建议；SRS PAGE-003..005。 |
| D-006 | Confirmed | Home、List、Operation、Form 是首批可编辑模板，不是封闭页面类型，不得对应 Runtime 固定业务分支。 | 本轮补充决策；SRS PAGE-007。 |
| D-007 | Confirmed | Application Builder、Menu Builder、Page Builder 均为正式产品核心。货主级独立 Application、复制、独立发布、草稿/发布隔离和基础版本回滚必须实现。 | 本轮补充决策覆盖 SRS Input 的旧待确认建议；SRS APP-001..009、MENU-001..005。 |
| D-008 | Confirmed | 支持页面/事件内嵌 JS 和独立 JS Library 引用；可复用逻辑可抽取为 Library。两者使用统一权限、审核、测试、版本及安全边界。 | 本轮补充决策；SRS JS-001..007。 |
| D-009 | Confirmed | ORM Action 的可视化发现/配置、参数绑定、Record IDs/args/kwargs 和返回结果绑定是 Must。页面不能任意调用未授权 model.method。 | 本轮补充决策及 TV Action Registry 基线；SRS ORM-001..008。 |
| D-010 | Confirmed | Designer 预览分为纯 UI 预览、模拟动作测试、授权环境真实业务测试。纯 UI 预览不得执行真实库存写入或 Validate；授权真实业务测试须明确环境和权限。 | 本轮补充决策；SRS RUN-009、AT-12。 |
| D-011 | Confirmed | 保留高级 JSON 编辑；可视编辑与 JSON 编辑必须编辑同一配置并执行相同结构/引用校验。 | 本轮补充决策；SRS PAGE-001、PAGE-008/009、RUN-010。 |
| D-012 | Confirmed | 不引入 AMIS、Vue 或 React Runtime；只借鉴其已研究的 Schema、元数据、Designer、事件和插件机制，产品继续采用 OWL。 | 本轮补充决策；Open Source Research §1–6。 |
| D-013 | Confirmed | 遵守第三方许可证。未经许可审查不复制 eh_board 的 OPL-1 代码；研究报告只作为架构参考。 | 本轮补充决策；Research §2、SRS SEC-007。 |
| D-014 | Confirmed | 继承已定业务规则，不把既有决策重新列为待确认，也不因参考项目功能而自动扩大产品范围。 | 本轮补充决策；SRS 的 TBD 仅保留缺少的指标/设备输入和技术选择。 |
| D-015 | Confirmed | 本次只起草需求文档；TV 遗留项纳入正式开发和产品验收，不再开 TV、不创建数据库、不安装模块、不改代码。 | 本轮补充决策；TV 遗留转为 SRS AT / requirement evidence。 |
| D-016 | Confirmed | SRS 定义完整产品需求；执行顺序、物理 addon 拆分、元数据物理字段、接口签名及实现方案由 TDD / Implementation Plan 确定。 | 本轮补充决策；SRS §11.2。 |
| D-017 | Confirmed | 采用原则“能抽象的组件化，能配置的配置化，难以抽象的 JS 化，业务事务 ORM 化”；成功标准是 Runtime 不因新增业务页面而增加专用分支，扩展可复用、可独立发布。 | 原 SRS 指令与设计基线；SRS §2、§4。 |
| D-018 | Confirmed | 已确认作业事实以数据库/真实业务模型为可信来源；Plan、Fact、Compare、Validate 可独立配置，不建立统一 Plan/Fact 持久化模型。 | Plan / Fact Design §3–7；SRS WMS-012..017、ORM-007。 |
| D-019 | Confirmed | WMS 作业支持托盘和非托盘；产品追踪分 serial、lot、none；重入不自动累加；重复 SN 拒绝；多 SN 批次整批全成全败；当前未确认输入禁止切换对象。 | Design Baseline §3–8；SRS COMP-007、WMS-001..011。 |
| D-020 | Confirmed | Validate 是整票最终业务检查/确认，不是首次保存；需要独立业务确认的仓储节点不得因 UI 跳转被跳过；业务方法执行权限、状态、库存事务和最终规则。 | Design Baseline §6–10；SRS ORM-005/006、WMS-014/017/020。 |
| D-021 | Confirmed | 单票作业采用独占锁；正常退出释放，授权主管可后台解锁；旧会话在解锁/失效后不得写入；恢复从 ORM 读取已保存 Fact。 | Design Baseline §7；TV-02 补充报告；SRS WMS-018/019。 |
| D-022 | Confirmed | 本期明确排除通用 BPM/BPMN、离线写入/冲突合并、多人同票并发作业、100% 无代码、任意不可信 JS、全作业/全标签穷举及统一业务持久化表。 | 原 SRS 指令、基线、TV 边界；SRS §1.2、§10。 |

## 3. v1.1 局部修订决策

| ID | 状态 | 决策 | 来源 / 影响 |
|---|---|---|---|
| D-023 | Confirmed | ORM Action 是可由授权管理员在 Odoo 后台维护的数据库配置项：可创建、编辑、复制、停用、测试，并设置 Model、Method、调用方式、参数、返回描述和授权范围、查看引用。每新增 Action 不要求修改 Registry 源码；运行时仍只调用已启用的授权 Action key。 | v1.1 修订任务；SRS ORM-008、AT-04。 |
| D-024 | Confirmed | 明确两种典型 Plan/Fact 验收映射：入库验收 Plan=inbound.order、Fact=stock.picking；托盘货物绑定 Plan=stock.picking、Fact=业务 Method 重写的 stock.move.line。它们是业务适配实例，不是 Runtime 固定结构。 | v1.1 修订任务；SRS WMS-012/013、AT-05/08。 |
| D-025 | Confirmed | 重复 SN 始终拒绝。仅当业务计划明确提供 SN 清单并要求一致性时，才拒绝计划外 SN；否则合法的新 SN 不因未列入计划而拒绝。批量保存整批全成全败规则继续生效。 | v1.1 修订任务，修正原 WMS-005 的过宽表述；SRS WMS-005/011。 |
| D-026 | Confirmed | RUN-006、WMS-002、WMS-006 使用统一切换规则：有未确认输入就禁止切换作业对象；完成确认或主动清除后才可切换，并重置下级临时上下文；已保存 Fact 不受影响。 | v1.1 修订任务；SRS RUN-006、WMS-002/006。 |
| D-027 | Confirmed | Application 回滚只回滚配置版本，不回滚 addon 的 OWL、Plugin、Python 代码；不建设多版本代码 Runtime。应用发布/回滚也不能破坏进行中的作业和已确认 Fact。 | v1.1 修订任务；SRS APP-011/012、AT-01/10。 |
| D-028 | Confirmed | 成熟 Application 可通过已有复制能力作为新 Application 模板；不另建模板系统。 | v1.1 修订任务；SRS APP-010、AT-01。 |
| D-029 | Confirmed | 菜单、标签、按钮和提示支持多语言；授权配置人员可使用页面调试视图查看变量、事件、Action 参数和结果及 JS 错误；均受现有访问和安全边界限制。 | v1.1 修订任务；SRS LOC-001、RUN-012、AT-13/14。 |
| D-030 | Confirmed | PDA 操作反馈可配置声音、振动、视觉样式；用户可选择其获授权的 Application，只有一个授权 App 时直接进入。 | v1.1 修订任务；SRS COMP-009、RUN-013、AT-13/14。 |

以上均为本轮明确确认事项，不列为待业务确认。具体 ORM Action 数据模型、应用活跃会话配置固定策略、语言资源保存方式和设备能力探测由 TDD 决定。

## 4. 源码研究采纳与不采纳

| ID | 状态 | 研究结论 / 决策 | 理由与 SRS 体现 |
|---|---|---|---|
| R-001 | Adopted | 借鉴 AMIS 的插件声明、组件属性/事件/动作元数据和有序动作配置概念。 | 以同一 OWL Component/Plugin/Action Registry 元数据驱动 Designer；不引入 AMIS Schema Runtime。COMP/PLUG/ORM/RUN。 |
| R-002 | Adopted | 借鉴 Form Create 的组件面板、画布、结构树、复制/删除、配置面板和移动预览的交互组织。 | 作为轻量流式 Page Designer 验收能力；不移入 Vue Rule Runtime。PAGE-002、006、011。 |
| R-003 | Adopted | 借鉴 Epage 的 Designer/Schema/Renderer 概念分离、组件递归嵌套和属性设置元数据。 | 用 OWL 实现并消费同一 Page JSON；不引入 Vue 2/Core。PAGE-004、COMP-003。 |
| R-004 | Adopted with restriction | 借鉴 eh_board 的 Odoo/OWL Registry 分发、权限检查、JSON 规范化、布局历史/恢复和导入导出思路。 | 不复制 OPL-1 代码；采用流式布局，不采用其 12 列自由网格画布。PAGE-003..005、APP-006/008、SEC-007。 |
| R-005 | Adopted | 变量路径绑定、事件作用域、有序异步动作、局部条件路由和返回值映射作为 Designer/Runtime 的可配置能力。 | 同一 Page JSON 和既有 Registry；不建设 BPM 工作流。RUN-003..005、ORM-003。 |
| R-006 | Adopted | 脚本区分受限表达式/路径绑定与 JS；JS 仅承担难以抽象的纯转换/局部特殊逻辑，业务写入继续走受控 ORM Action。 | 避免所有逻辑都写 JS；JS 权限、安全、审核同一策略。JS-003..006、SEC-004。 |
| R-007 | Rejected | 不照搬任一开源项目的完整 Runtime、框架、自由坐标画布、全部组件目录或工作流功能。 | 不符合已验证 OWL 技术路线及 PDA 专注范围。 |
| R-008 | Rejected pending clearance | 不直接复用 eh_board OPL-1 实现、模板或样式。 | 许可审核前只借鉴机制；SEC-007。 |
| R-009 | Rejected | 不将 SRS Input 中“Application/发布是否纳入本期”及“仅纵向布局”继续作为待确认项。 | 已由本轮用户决策明确覆盖。APP/PAGE Must。 |

## 5. TV 状态及正式验收决策

| ID | 状态 | 事实和后续处理 |
|---|---|---|
| TV-001 | Confirmed evidence | TV-01 浏览器冒烟证明 JSON 渲染、Component Registry、配置事件调用 ORM Method、结果绑定和界面刷新；最终后端 9 项通过。正式产品尚无 Visual Designer。 |
| TV-002 | Confirmed evidence | TV-02/补充验证覆盖托盘/非托盘模拟、插件扩展、作业 Fact、锁/恢复和受限脚本；最终后端 22 个实际测试方法 0 failure/0 error，Hoot 7/7。JS Worker 不是进程级恶意代码沙箱，只支持管理员审核的可信脚本。 |
| TV-003 | Confirmed evidence with gaps | TV-03 报告证明 WorldDepot 真实入库、stock.picking / stock.move.line 事实、标准确认、托盘绑定和 ORM 库存核对，双货主及不同标签配置；最终合并后端 27 个实际测试方法 0 failure/0 error。 |
| TV-GAP-001 | Open acceptance gap | 真实出库及多步出库节点尚未完成业务浏览器验证。进入 AT-09，不能用入库/模拟 Fact 代替。 |
| TV-GAP-002 | Open acceptance gap | WorldDepot 真实单据级锁/失效会话/后台解锁/恢复未验证。进入 AT-10。 |
| TV-GAP-003 | Open acceptance gap | TV-03 浏览器删除 Fact 流程未单独验证。进入 AT-05/AT-06 对应明细删除验收。 |
| TV-GAP-004 | Open acceptance gap | TV-03 Parser Hoot 测试页未提供执行列表/结果；产品级自动化测试需补齐。进入 AT-07/AT-11。 |
| TV-GAP-005 | Open acceptance gap | 指定实体 PDA、扫码枪、摄像头和现场焦点/连续扫描兼容尚未验证。设备确定后验收 NFR-001/002/010。 |
| TV-GAP-006 | Open acceptance gap | Application/Menu/Page Builder、元数据驱动可视化 Designer、草稿发布隔离/复制/回滚未实现/验证。由 APP/MENU/PAGE/COMP/PLUG/ORM 和 AT-01..04 正式验收。 |
| TV-GAP-007 | Open acceptance gap | 纯 UI、模拟动作和授权真实测试三类预览隔离未形成正式 Designer 能力。由 RUN-009、AT-02、AT-12 验收。 |

上述为已有 TV 最终报告明确的能力范围。SRS 不据此声称全部产品需求已经实现；不增加 TV 阶段，也不以本次文档编写作为代码验收。

## 6. 明确留给 TDD / Implementation Plan 的事项

这些问题不构成待业务确认或缩减已确认需求的理由：

1. Application/Menu/Page/Version/Script/Action 的 Odoo 数据模型及物理 addon 划分。
2. Page Definition JSON Schema、稳定 ID、元数据字段、版本兼容和迁移策略。
3. 如何合并 addon 组件注册、服务端 Registry 目录、权限过滤和自定义属性编辑器 API。
4. 发布事务、快照、导入导出、依赖锁定、回滚实现及配置并发编辑策略。
5. 三种预览模式的执行隔离、模拟返回、测试环境识别和写 Action 屏蔽策略。
6. JS 执行机制、超时/CSP、独立 Library 打包、版本引用和安全审核工具；不得将 TV-02 的 Worker 夸大为强隔离沙箱。
7. ORM Action 参数/返回 schema、record ID 语义、RPC 参数映射、错误归一化及服务端审计上下文。
8. ORM Action Definition 的持久化和发布版本引用方式，以及操作中 Action 定义变更的安全处理；不得要求每个 Action 改 Registry 源码。
9. Application 配置发布/回滚期间保留活跃会话和已确认 Fact 的具体兼容策略；不得采用多版本代码 Runtime。
10. 多语言文案资源的存储/回退方式、调试视图数据过滤，以及目标设备反馈能力检测方式。
11. 不同现有 WMS Model.Method 的正式映射和需要的窄适配方法；遵守授权与业务事务边界。
12. 目标 PDA 型号、扫描设备、响应时间和审计保留期的量化基线。

## 7. 决策变更

若后续评审要变更 Confirmed 项，应新增决策记录并更新 SRS 与追溯矩阵。实现层选择不能静默改变同一 JSON 协议、应用发布隔离、预览安全或 WMS 业务边界。
