# BeeSmart PDA Builder Technical Decision Log v1.1

| 属性 | 内容 |
|---|---|
| 状态 | 已批准技术基线；TD-039 为后续批准补充决策 |
| 版本 | 1.1 |
| 日期 | 2026-12-30 |
| 约束基线 | 冻结 SRS v1.1、Decision Log v1.1 |
| 主设计 | [TDD v1.1](BeeSmart_PDA_Builder_TDD_v1.1.md) |

本文在 v1.0 基础上落实评审意见；原有 v1.1 决策已评审通过。TD-039 是后续批准的 Builder 权限简化补充决策，优先于早期角色拆分描述，不增加业务需求或验收范围。v1.0 保留。

## 1. 技术决策

| ID | 决策及状态 | 依据 | 选择理由与适用边界 | 替代方案 / 影响 |
|---|---|---|---|---|
| TD-001 | **继承冻结：继续 Odoo 18 CE + OWL。** | SRS GEN-001/002；TV-01/02/03；Decision Log D-001/D-012。 | 复用已验证 Runtime 和 Odoo 安全/业务环境。 | 不引入 AMIS、React 或 Vue Runtime；有意放弃直接拿现成框架替换 OWL。 |
| TD-002 | **继承冻结：Designer 与 Runtime 只使用一套 Page Definition JSON。** | SRS GEN-002、PAGE-001/009、RUN-010；D-003/D-011。 | 所有编辑入口操作同一对象；同一 validator 在前端与服务端复用。 | 不另建 Designer 私有 schema 或只用于预览的中间语言。 |
| TD-003 | **已批准：协议显式版本化，组件节点稳定 ID，三块页面 region。** | SRS PAGE-003..010；TV JSON 页面；Research AMIS/Form Create/Epage。 | 给布局、渲染、迁移和引用检查一个可兼容边界；固定 Header/Content/ActionBar 直接映射 PDA 操作。 | 不把模板类型设成运行时分支；模板只生成普通 JSON。影响是新增 schema validator 与显式迁移工具。 |
| TD-004 | **已批准：逻辑分成 Core、Web、WMS Components、Integration addon。** | SRS GEN-004；TV-02 独立扩展；TV-03 集成 addon。 | 让 Core 不依赖仓库业务；WMS 组件与 Adapter 可选择安装。物理 addon 数量由 Implementation Plan 决定。 | 不拆成每个插件一个 addon，也不要求重构已有 WMS。 |
| TD-005 | **继承冻结：Runtime 不硬编码仓储对象、业务状态、托盘/非托盘模式。** | SRS GEN-001、WMS-001/002；Baseline §1–3；TV-01/02。 | 通用 Runtime 接收配置和注册动作结果。 | 不引入仓库模式字段或五套作业引擎。 |
| TD-006 | **已批准：Registry 代码和数据库配置目录分层。** | TV-01 Component/Action Registry；TV-02 Plugin Registry；SRS COMP/PLUG。 | addon Registry 提供可执行 OWL class/plugin 和 metadata；服务端目录仅汇总/过滤，不从数据库构造 JS 类。 | 避免 DB 插入代码即动态执行；代价是前后端 metadata contract 及一致性检查。 |
| TD-007 | **继承冻结：标准组件/插件由独立 addon 扩展，不改 Designer/Runtime 核心。** | SRS GEN-004、COMP-001/002/003、PLUG-003；TV-02 supplement。 | Registry 的扩展机制已有原型证据。 | 特殊属性编辑器允许由扩展提供，但须编辑同一 JSON。 |
| TD-008 | **已批准：组件/插件 metadata 是 Designer 表单生成契约。** | SRS COMP-002..004、PLUG-002、ORM-002；TV Registry metadata；AMIS/Epage研究。 | 用声明定义 default、属性类型/约束、事件、I/O、布局位置和参数；新项自动出现在目录。 | 不在 Designer core 为每个插件写专属表单；特殊 editor 通过注册 editor key 扩展。 |
| TD-009 | **继承冻结：配置布局为流式区域，不支持自由坐标。** | SRS PAGE-003..005；D-005；参考 PDA 图；Research Form Create。 | 适合连续扫码的窄屏操作；支持纵向、横向、卡片网格、必要嵌套。 | 不采用 eh_board 12 列自由网格或任意 x/y CSS。 |
| TD-010 | **已批准：Application 版本是不可变配置快照，草稿以单一 JSON 为规范来源。** | SRS APP-004..008/012、SEC-005；D-027。 | Application 仅持有一个可变 draft JSON；发布时复制为不可变整应用快照并原子切换指针。菜单/页面不另建重复的版本子表。 | 不同时维护多份可独立编辑副本；配置历史由发布快照承担。 |
| TD-011 | **继承冻结：回滚只恢复 App 配置，不回滚 addon 代码。** | SRS APP-012；D-027。 | 配置生命周期与 Odoo 软件部署版本边界清晰。 | 不建设多版本 OWL/Plugin/Python Runtime。扩展不兼容需显式失败/迁移。 |
| TD-012 | **已批准：作业会话固定 App 配置版本，但不固定用户或业务授权。** | SRS APP-011、SEC-002/005、WMS-018/019；D-027；TV-02/03。 | 发布新配置不悄悄改当前交互；每次请求仍检查当前 App/业务权限和安全策略。 | 权限撤销/安全停用立即生效；不要求活跃作业冻结代码版本。 |
| TD-013 | **继承冻结：ORM Action 以受授权 key 调用，不允许页面给任意 Model/Method。** | SRS GEN-005、ORM-001..008、SEC-003；TV-01 Executor。 | 服务端能复核权限、参数、目标环境；前端拿不到 ORM 直连权。 | 不让页面 JSON 写任意 RPC。 |
| TD-014 | **继承冻结：ORM Action Definition 可在后台增改，不要求每个 Action 写 Registry 源码。** | SRS ORM-008；D-023；TV-01 DB registry prototype。 | Action Registry 是受控 DB 配置目录；独立 Action 不需要 addon 发布周期。 | 新业务运行逻辑仍必须由已有 ORM Method 提供，Action 配置不是业务 Method 生成器。 |
| TD-015 | **已批准：Action Definition 调用契约可版本化，安全授权保持实时。** | SRS ORM-002/003/005/008、APP-007/011、SEC-002/003；TV Executor 参数 schema。 | App 快照可固定 key 与调用契约 revision；每次执行仍读取当前 active、可用权限策略及 Odoo/业务 ACL。 | 撤销、停用或权限收紧不能被旧 App/Action revision 绕过；Method 代码仍由 addon 发布治理。 |
| TD-016 | **已批准：Executor 默认当前用户 env、默认不 sudo。** | SRS ORM-005/006、SEC-002/003；TV-01 Executor；TD-039。 | Runtime 先验证 Application 使用权及当前 Page 的 Action 引用；业务记录访问由 Odoo ACL、Record Rules 和业务 Method 决定。 | 不增加 Action 级用户组/公司权限引擎；Builder 管理权不绕过业务权限。 |
| TD-017 | **继承冻结：Plan/Fact/Compare/Validate 配置独立，不建统一 WMS 持久化模型。** | SRS ORM-007、WMS-012/013/016/017；Plan/Fact Design；D-018/D-024。 | 各仓库模型和粒度差异保留；比较可通过配置/策略返回 UI 视图。 | 不强制统一 Adapter 签名或 ORM 表。 |
| TD-018 | **继承冻结：业务状态机与 ORM 业务 Method 负责最终决策。** | SRS GEN-005、ORM-006、RUN-008、WMS-014/017/020；D-020。 | 前端校验是反馈，不是业务权限/库存规则。 | 不由页面导航代替待确认业务节点。 |
| TD-019 | **修正：正式开发可复用、完善或新增现有业务模块的 ORM Method，也可使用独立 Integration addon。** | SRS ORM-004..007；TV-03 Method mapping；WorldDepot/库存源码；本轮评审决定。 | 先核实调用链和业务规则；选择最贴近真实业务所有权的模块实现窄业务 Method。Runtime 核心保持通用，不限制对现有业务模块代码的必要修改。 | 不复制旧 PDA 页面；不以模拟 Fact 冒充真实业务事实；修改既有方法须有针对性回归及业务事务验收。 |
| TD-020 | **继承冻结并明确产品切换：任何对象切换（含产品）受统一未确认输入 guard 保护。** | SRS RUN-006、COMP-007、WMS-002/006/007；D-026；Baseline §3–5。 | 有 pending 输入则阻止并保留；确认保存成功或用户显式清除后才可切换。切换产品后重置旧 tracking 暂存状态，已保存 Fact 不变。 | 不因扫描新产品隐式丢弃旧值；不把“产品切换清空临时输入”解释为允许绕过 guard。 |
| TD-021 | **修正：锁覆盖获取、写入、恢复、退出、Validate/Cancel 和管理员解锁全生命周期。** | SRS WMS-018/019、NFR-003/006、SEC-006；Baseline §7；TV-02/03。 | 异常断开不自动转交；同一用户恢复时重认证并轮换 generation/token；Validate/Cancel 成功才与业务结果同事务释放；主管解锁递增 generation 使旧会话失效。 | 不以浏览器 unload 作为锁正确性保障；不设未经产品输入确认的自动过期时长。 |
| TD-022 | **继承冻结：DB Custom JS 仅限授权审核的可信脚本。** | SRS JS-002/006、SEC-004/008；D-008；TV-02 sandbox report。 | Worker/CSP/JSON/timeout 是有用限制，但不是恶意代码 OS 级隔离。 | 不宣称对抗恶意作者；更强威胁模型需独立隔离服务决策。 |
| TD-023 | **已批准：Inline JS 与 JS Library 共用 revision/审核/测试/执行接口。** | SRS JS-001..008；D-008；Research JS机制。 | 小型逻辑可内嵌、可复用逻辑可提取，两者不出现双重安全策略。 | 不要求每个单行特殊逻辑预先建资产。 |
| TD-024 | **继承冻结：纯 UI、Mock、授权真实环境三种预览隔离。** | SRS RUN-009、AT-12；D-010。 | 服务端 profile 决定可执行 Action；纯预览无业务执行凭证。 | 不以隐藏按钮代替禁止真实写入。 |
| TD-025 | **继承冻结：新增模板复用 Application 复制，不造模板引擎。** | SRS APP-010；D-028。 | 复制 App 配置为独立草稿，源 App 和已发布版不变。 | 模板不是独立的版本发布产品。 |
| TD-026 | **继承冻结：语言文案走 Odoo 翻译能力/可翻译配置字段。** | SRS LOC-001；D-029。 | 用户语言决定显示文案，配置人员维护授权范围译文。 | 不把一次翻译结果固化成跨语言页面 JSON。 |
| TD-027 | **继承冻结：配置化声音、振动、视觉反馈并降级。** | SRS COMP-009；D-030。 | 扫码操作反馈一致；设备能力失败不更改业务结果。 | 不以硬件反馈决定 Action 成败。 |
| TD-028 | **继承冻结：Application 可选择，唯一授权 App 直达。** | SRS RUN-013；D-030。 | 降低多 App 用户混淆，且服务端仍过滤权限。 | 不用菜单隐藏作为应用授权。 |
| TD-029 | **已批准：translation key 与源文案 fallback；调试数据按字段脱敏。** | SRS LOC-001、RUN-012、SEC-008；D-029。 | 页面/操作文案可翻译，诊断有用且不泄密。 | 不向普通操作者暴露事件/ORM debug 面板。 |
| TD-030 | **已批准：安装扩展/Action 的兼容校验 fail closed。** | SRS PAGE-013、APP-007、COMP/PLUG、NFR-004；Research version analysis。 | 发布前发现缺失 key 与 API major 不兼容；迁移显式产生新草稿。 | 不运行未知组件占位替代真实组件。 |
| TD-031 | **继承冻结：不复制 eh_board 的 OPL-1 代码。** | SRS SEC-007；D-013；OSS Research。 | 借鉴架构，不引入未经许可的代码/样式资产。 | 获得许可前仅保留自实现。 |
| TD-032 | **待业务/设备输入（继承冻结）：性能量化、目标设备及审计保留期。** | SRS NFR-009/010、SRS §11.1；TV 未测试实体 PDA。 | 页面/扫码/写入性能目标、设备矩阵、审计保留与导出要求仍待确认；可信管理员人员按 Odoo 标准组配置。 | 不在 TDD 捏造 SLA、设备承诺或审计保留周期。 |
| TD-033 | **已批准：草稿配置、发布快照、派生引用索引三者采用单向关系。** | SRS APP-004..008、PAGE-001/009、GEN-003；v1.0 TDD 评审意见。 | App draft JSON 是唯一可变来源；发布时生成一份 immutable snapshot；引用索引由 JSON 派生、可重建且非授权真相。 | 不另存 Menu/Page 版本子表，不做双向同步；发布时直接校验源 JSON。 |
| TD-034 | **继承安全原则并明确优先级：配置版本绝不固定安全授权。** | SRS SEC-001..003、APP-011、ORM-005/006；v1.0 TDD 评审意见。 | 每次请求重新检查当前用户、App 范围、业务访问、Odoo ACL/record rules、Action active 和安全策略；停用/撤权立即拒绝。 | 旧 App/Action 引用不能续用已撤销权限；运行配置可固定结构和调用契约，不固定授权结果。 |
| TD-035 | **已批准：按同一资源事务串行化锁管理与业务写入。** | SRS WMS-018/019、NFR-003；TV-02 锁经验及真实业务缺口。 | 每次写、Validate、Cancel 与强制解锁都在事务内重验 resource lock generation；SN/累加操作以幂等、唯一性和事务保证。 | 不以客户端串行队列代替数据库并发保护；不同业务模型由各自 Method/锁适配处理。 |
| TD-036 | **继承设计基线：五类作业模式只指导组件复用，不是固定分类/引擎。** | Plan / Fact Design §2.1/8；SRS §7.10.1；v1.1 TDD 修订。 | 数据采集、货物绑定、空间转移、货物提取、交接确认映射到可组合组件和 JSON 模板。 | 不增加作业模式字段、五套状态机或运行时分支。 |
| TD-037 | **已批准：中间 CC 自动化/组件集成，完整人工业务验证集中在最终集成 CC。** | 本轮 v1.1 评审要求；SRS AT-01..14 与 TV 遗留项。 | 中间迭代跑相关自动化和组件集成；最终集成 CC 执行完整真实业务浏览器旅程、ORM 核对和完整回归。 | 不在每个中间 CC 重复全流程人工验收；不新增 TV 阶段。 |
| TD-038 | **核对冻结优先级与追溯统计：NFR-008 为 Should。** | SRS NFR-008、§14；Requirement Traceability v1.1。 | SRS 共 118 项：114 Must、2 Should（JS-008、NFR-008）、2 TBD（NFR-009/010）。 | 不把模拟动作测试从 Should 升为 Must，不把 TBD 伪装成明确指标。 |
| TD-039 | **已批准：Builder 管理统一为单一可信管理员组；Runtime 和业务权限保持在各自既有边界。** | 管理员使用体验决策；SRS v1.1 §5、ORM-002/005/008、SEC-001/002；CC-04 评审补充。 | 一个 `PDA Builder Administrator` 组统一管理 Application/Menu/Page、组件/插件配置元数据、ORM Action、JS Library、审核与发布。Runtime 仍校验 Application 使用授权和当前 Page 的真实 Action 引用；业务数据由当前 ORM 用户、ACL、Record Rules 和 Method 管理。 | 不按 Builder 子功能拆角色；不加 Action 级用户组/公司授权矩阵；保留已登记 Action/可信 Method、参数契约、事务、结果校验、异常脱敏及审计。Builder 权限不自动授予 PDA Application 使用权。 |

## 2. 未改变的冻结决策核对

| 决策 | 本 TDD 处理 |
|---|---|
| 托盘不是 Runtime 基础假设，两种模式共用 Runtime | 保持通用变量、动作和组件扩展，不新增模式字段/分支。 |
| Home/List/Operation/Form 是可编辑模板 | 只生成普通 Page JSON，不创建封闭页面类。 |
| 真实业务写入由 ORM Method | Action Executor 只做授权调用和参数边界，不复制库存事务。 |
| 多 SN 批次全成全败 | Parser 只标准化，业务 ORM Method 在同一事务校验和保存。 |
| 未确认输入及产品切换 | dirty guard 覆盖所有作业对象变化，包括产品；确认成功或显式清除后才允许切换，切换产品后清理旧 tracking 暂存值，Fact 不变。 |
| Application 配置回滚不回滚代码 | 只切回历史 JSON 快照；addon 软件仍走 Odoo 部署生命周期。 |
| 参考开源项目不等于扩大 SRS | 仅采用满足冻结需求的轻量机制。 |

## 3. 冻结需求与一致性核对

| 项目 | 核对结果 |
|---|---|
| NFR-008 | SRS v1.1 明确为 Should；保持 Should，不提升优先级。 |
| 需求数量 | 118 项：114 Must、2 Should（JS-008 和 NFR-008）、2 TBD（NFR-009 和 NFR-010）。分类明细见 Design Traceability v1.1。 |
| 作业对象切换 | RUN-006、WMS-002/006、COMP-007 统一解释：未确认输入时任何作业对象变化（包括产品）都阻止；确认成功或用户显式清除后才可切换。成功切换后清理旧产品暂存输入，保留所有已保存 Fact。 |
| 未确认输入 | 仅性能/设备与审计保留等 SRS 明确留待输入事项仍未定；Builder 采用单一管理组，业务切换规则和业务访问边界不是待确认事项。 |

## 4. 与 SRS 和 TDD 的关系

- 本文件记录技术方案，不改写或替代 [SRS v1.1](BeeSmart_PDA_Builder_SRS_v1.1.md) 与 [Decision Log v1.1](BeeSmart_PDA_Builder_Decision_Log_v1.1.md)。
- 逐项技术承接及 AT 追溯见 [Design Traceability v1.1](BeeSmart_PDA_Builder_Design_Traceability_v1.1.md)。
- 本版决策已冻结；任何后续技术设计变化均须说明对冻结 SRS 的影响，并按版本变更流程评审。
- TD-019 已更正：业务模块的必要 Method 改善/新增属于允许的正式实现范围；保持 Runtime 核心不变不构成业务模块不可修改的限制。
- TD-039 已批准：单一 Builder 管理组替代细分管理角色；Application 使用权与 Odoo 业务访问控制继续独立校验。
- v1.1 修订轮只修订了技术设计文档，没有实施代码、数据库、模块或新增 TV；Implementation Plan 独立管理正式 CC 实施顺序。
