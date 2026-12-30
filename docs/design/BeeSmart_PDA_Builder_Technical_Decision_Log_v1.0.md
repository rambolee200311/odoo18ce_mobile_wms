# BeeSmart PDA Builder Technical Decision Log v1.0

| 属性 | 内容 |
|---|---|
| 状态 | 草案，待评审 |
| 版本 | 1.0 |
| 日期 | 2026-12-30 |
| 约束基线 | 冻结 SRS v1.1、Decision Log v1.1 |
| 主设计 | [TDD v1.0](BeeSmart_PDA_Builder_TDD_v1.0.md) |

本文记录 TDD 采用的关键技术选择。状态“继承冻结”是 SRS/用户已经决定，TDD 不得推翻；“建议评审”是实现建议，不代表用户已批准。任何建议如果改变业务验收语义，须先走 SRS 变更。

## 1. 技术决策

| ID | 决策及状态 | 依据 | 选择理由与适用边界 | 替代方案 / 影响 |
|---|---|---|---|---|
| TD-001 | **继承冻结：继续 Odoo 18 CE + OWL。** | SRS GEN-001/002；TV-01/02/03；Decision Log D-001/D-012。 | 复用已验证 Runtime 和 Odoo 安全/业务环境。 | 不引入 AMIS、React 或 Vue Runtime；有意放弃直接拿现成框架替换 OWL。 |
| TD-002 | **继承冻结：Designer 与 Runtime 只使用一套 Page Definition JSON。** | SRS GEN-002、PAGE-001/009、RUN-010；D-003/D-011。 | 所有编辑入口操作同一对象；同一 validator 在前端与服务端复用。 | 不另建 Designer 私有 schema 或只用于预览的中间语言。 |
| TD-003 | **建议评审：协议显式版本化，组件节点稳定 ID，三块页面 region。** | SRS PAGE-003..010；TV JSON 页面；Research AMIS/Form Create/Epage。 | 给布局、渲染、迁移和引用检查一个可兼容边界；固定 Header/Content/ActionBar 直接映射 PDA 操作。 | 不把模板类型设成运行时分支；模板只生成普通 JSON。影响是新增 schema validator 与显式迁移工具。 |
| TD-004 | **建议评审：逻辑分成 Core、Web、WMS Components、Integration addon。** | SRS GEN-004；TV-02 独立扩展；TV-03 集成 addon。 | 让 Core 不依赖仓库业务；WMS 组件与 Adapter 可选择安装。物理 addon 数量留实施计划确定。 | 不拆成每个插件一个 addon，也不要求重构已有 WMS。 |
| TD-005 | **继承冻结：Runtime 不硬编码仓储对象、业务状态、托盘/非托盘模式。** | SRS GEN-001、WMS-001/002；Baseline §1–3；TV-01/02。 | 通用 Runtime 接收配置和注册动作结果。 | 不引入仓库模式字段或五套作业引擎。 |
| TD-006 | **建议评审：Registry 代码和数据库配置目录分层。** | TV-01 Component/Action Registry；TV-02 Plugin Registry；SRS COMP/PLUG。 | addon Registry 提供可执行 OWL class/plugin 和 metadata；服务端目录仅汇总/过滤，不从数据库构造 JS 类。 | 避免 DB 插入代码即动态执行；代价是前后端 metadata contract 及一致性检查。 |
| TD-007 | **继承冻结：标准组件/插件由独立 addon 扩展，不改 Designer/Runtime 核心。** | SRS GEN-004、COMP-001/002/003、PLUG-003；TV-02 supplement。 | Registry 的扩展机制已有原型证据。 | 特殊属性编辑器允许由扩展提供，但须编辑同一 JSON。 |
| TD-008 | **建议评审：组件/插件 metadata 是 Designer 表单生成契约。** | SRS COMP-002..004、PLUG-002、ORM-002；TV Registry metadata；AMIS/Epage研究。 | 用声明定义 default、属性类型/约束、事件、I/O、布局位置和参数；新项自动出现在目录。 | 不在 Designer core 为每个插件写专属表单；特殊 editor 通过注册 editor key 扩展。 |
| TD-009 | **继承冻结：配置布局为流式区域，不支持自由坐标。** | SRS PAGE-003..005；D-005；参考 PDA 图；Research Form Create。 | 适合连续扫码的窄屏操作；支持纵向、横向、卡片网格、必要嵌套。 | 不采用 eh_board 12 列自由网格或任意 x/y CSS。 |
| TD-010 | **建议评审：Application 版本是不可变配置快照。** | SRS APP-004..008/012、SEC-005；D-027。 | 原子切换 published pointer，易审计/复制/回滚；草稿不污染运行中版本。 | 不覆写已发布 Page；不引入 git 管理每个配置文件。 |
| TD-011 | **继承冻结：回滚只恢复 App 配置，不回滚 addon 代码。** | SRS APP-012；D-027。 | 配置生命周期与 Odoo 软件部署版本边界清晰。 | 不建设多版本 OWL/Plugin/Python Runtime。扩展不兼容需显式失败/迁移。 |
| TD-012 | **建议评审：作业会话固定 App 配置版本及依赖签名。** | SRS APP-011、WMS-018/019；D-027；TV-02/03。 | 发布新配置不能让正在作业的页面悄悄换交互；已确认 Fact 由 ORM 保留。 | 不要求活跃作业冻结代码版本；软件部署仍按 Odoo 常规升级，兼容性需做门禁。 |
| TD-013 | **继承冻结：ORM Action 以受授权 key 调用，不允许页面给任意 Model/Method。** | SRS GEN-005、ORM-001..008、SEC-003；TV-01 Executor。 | 服务端能复核权限、参数、目标环境；前端拿不到 ORM 直连权。 | 不让页面 JSON 写任意 RPC。 |
| TD-014 | **继承冻结：ORM Action Definition 可在后台增改，不要求每个 Action 写 Registry 源码。** | SRS ORM-008；D-023；TV-01 DB registry prototype。 | Action Registry 是受控 DB 配置目录；独立 Action 不需要 addon 发布周期。 | 新业务运行逻辑仍必须由已有 ORM Method 提供，Action 配置不是业务 Method 生成器。 |
| TD-015 | **建议评审：Action Definition 增加 revision 和调用契约检查。** | SRS ORM-002/003/005/008、APP-007/011；TV executor 参数 schema。 | 发布版本固定允许组、参数和结果契约，防止签名改变后页面静默失败。 | 不锁定业务代码版本；如果 Action Method 实现改变但签名没变，仍需集成测试和软件发布管控。 |
| TD-016 | **建议评审：Executor 默认当前用户 env、默认不 sudo。** | SRS ORM-005/006、SEC-002/003；TV-01 Executor。 | ACL、记录规则和业务 Method 内检查同时生效。敏感 Method 可用显式授权/自身校验。 | 不以 Action 管理权限绕过业务权限；Method-managed access 必须方法内校验。 |
| TD-017 | **继承冻结：Plan/Fact/Compare/Validate 配置独立，不建统一 WMS 持久化模型。** | SRS ORM-007、WMS-012/013/016/017；Plan/Fact Design；D-018/D-024。 | 各仓库模型和粒度差异保留；比较可通过配置/策略返回 UI 视图。 | 不强制统一 Adapter 签名或 ORM 表。 |
| TD-018 | **继承冻结：业务状态机与 ORM 业务 Method 负责最终决策。** | SRS GEN-005、ORM-006、RUN-008、WMS-014/017/020；D-020。 | 前端校验是反馈，不是业务权限/库存规则。 | 不由页面导航代替待确认业务节点。 |
| TD-019 | **继承冻结：新业务 Method 只在接口不适配时由独立 Integration addon 窄补。** | SRS ORM-004..007；TV-03 Method mapping；已有 WMS 源码。 | 先核查方法和依赖，直接绑定已兼容 Method；新增代码不改现有 WMS 模块。 | 不复制旧 PDA UI 的业务实现，不以模拟 Fact 冒充真实业务事实。 |
| TD-020 | **继承冻结：有未确认输入就阻止换作业对象。** | SRS RUN-006、WMS-002/006；D-026；Baseline §3/5。 | 确认保存或主动清除后才换对象；切换重置下级 transient state，已保存 Fact 不变。 | 不以 Runtime 自动丢弃 pending 值处理冲突。 |
| TD-021 | **建议评审：统一作业锁优先复用业务锁；无锁时才建通用锁索引。** | SRS WMS-018/019、SEC-006；Baseline §7；TV-02 实验锁及 TV-03 缺口。 | 每次写操作都由服务端验证 owner/token/epoch；后台解锁使旧 session 失效。 | 锁表不是业务 Fact 表；不得假设所有 Model 一律使用 Builder 锁。 |
| TD-022 | **继承冻结：DB Custom JS 仅限授权审核的可信脚本。** | SRS JS-002/006、SEC-004/008；D-008；TV-02 sandbox report。 | Worker/CSP/JSON/timeout 是有用限制，但不是恶意代码 OS 级隔离。 | 不宣称对抗恶意作者；更强威胁模型需独立隔离服务决策。 |
| TD-023 | **建议评审：Inline JS 与 JS Library 共用 revision/审核/测试/执行接口。** | SRS JS-001..008；D-008；Research JS机制。 | 小型逻辑可内嵌、可复用逻辑可提取，两者不出现双重安全策略。 | 不要求每个单行特殊逻辑预先建资产。 |
| TD-024 | **继承冻结：纯 UI、Mock、授权真实环境三种预览隔离。** | SRS RUN-009、AT-12；D-010。 | 服务端 profile 决定可执行 Action；纯预览无业务执行凭证。 | 不以隐藏按钮代替禁止真实写入。 |
| TD-025 | **继承冻结：新增模板复用 Application 复制，不造模板引擎。** | SRS APP-010；D-028。 | 复制 App 配置为独立草稿，源 App 和已发布版不变。 | 模板不是独立的版本发布产品。 |
| TD-026 | **继承冻结：语言文案走 Odoo 翻译能力/可翻译配置字段。** | SRS LOC-001；D-029。 | 用户语言决定显示文案，配置人员维护授权范围译文。 | 不把一次翻译结果固化成跨语言页面 JSON。 |
| TD-027 | **继承冻结：配置化声音、振动、视觉反馈并降级。** | SRS COMP-009；D-030。 | 扫码操作反馈一致；设备能力失败不更改业务结果。 | 不以硬件反馈决定 Action 成败。 |
| TD-028 | **继承冻结：Application 可选择，唯一授权 App 直达。** | SRS RUN-013；D-030。 | 降低多 App 用户混淆，且服务端仍过滤权限。 | 不用菜单隐藏作为应用授权。 |
| TD-029 | **建议评审：translation key 与源文案 fallback；调试数据按字段脱敏。** | SRS LOC-001、RUN-012、SEC-008；D-029。 | 页面/操作文案可翻译，诊断有用且不泄密。 | 不向普通操作者暴露事件/ORM debug 面板。 |
| TD-030 | **建议评审：安装扩展/Action 的兼容校验 fail closed。** | SRS PAGE-013、APP-007、COMP/PLUG、NFR-004；Research version analysis。 | 发布前发现缺失 key 与 API major 不兼容；迁移显式产生新草稿。 | 不运行未知组件占位替代真实组件。 |
| TD-031 | **继承冻结：不复制 eh_board 的 OPL-1 代码。** | SRS SEC-007；D-013；OSS Research。 | 借鉴架构，不引入未经许可的代码/样式资产。 | 获得许可前仅保留自实现。 |
| TD-032 | **待业务/设备输入（原 SRS TBD）：性能量化及目标设备。** | SRS NFR-009/010；TV 未测试实体 PDA。 | 设备和网络负载信息确认后，Implementation Plan/验收方案制定可测阈值。 | 不在 TDD 擅自设定响应毫秒、并发或硬件支持清单。 |

## 2. 未改变的冻结决策核对

| 决策 | 本 TDD 处理 |
|---|---|
| 托盘不是 Runtime 基础假设，两种模式共用 Runtime | 保持通用变量、动作和组件扩展，不新增模式字段/分支。 |
| Home/List/Operation/Form 是可编辑模板 | 只生成普通 Page JSON，不创建封闭页面类。 |
| 真实业务写入由 ORM Method | Action Executor 只做授权调用和参数边界，不复制库存事务。 |
| 多 SN 批次全成全败 | Parser 只标准化，业务 ORM Method 在同一事务校验和保存。 |
| 未确认输入切换保护 | 统一 dirty guard；确认或主动清除后才切换。 |
| Application 配置回滚不回滚代码 | 只切回历史 JSON 快照；addon 软件仍走 Odoo 部署生命周期。 |
| 参考开源项目不等于扩大 SRS | 仅采用满足冻结需求的轻量机制。 |

## 3. 与 SRS 和 TDD 的关系

- 本文件记录技术方案，不改写或替代 [SRS v1.1](BeeSmart_PDA_Builder_SRS_v1.1.md) 与 [Decision Log v1.1](BeeSmart_PDA_Builder_Decision_Log_v1.1.md)。
- 逐项技术承接及 AT 追溯见 [Design Traceability v1.0](BeeSmart_PDA_Builder_Design_Traceability_v1.0.md)。
- “建议评审”项若被拒绝，可在评审决议中替换为满足同一需求的技术实现；若无法满足冻结需求，则必须提交 SRS 变更。
- 本轮没有实施代码、数据库、模块、TV 或 Implementation Plan。
