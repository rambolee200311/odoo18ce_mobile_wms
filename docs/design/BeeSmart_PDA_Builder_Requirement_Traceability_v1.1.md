# BeeSmart PDA Builder 需求追溯矩阵 v1.1

| 属性 | 内容 |
|---|---|
| 状态 | 已冻结（SRS v1.1 配套追溯基线） |
| 日期 | 2026-12-30 |
| 主文档 | [BeeSmart PDA Builder SRS v1.1](BeeSmart_PDA_Builder_SRS_v1.1.md) |
| 决策记录 | [Decision Log v1.1](BeeSmart_PDA_Builder_Decision_Log_v1.1.md) |

本版本继承 v1.0 追溯关系，并为 v1.1 新增/修订需求更新来源、优先级、验收场景及 TV 状态。v1.0 文件保留作为已评审基线。

本矩阵与 SRS v1.1 同步冻结；后续需求变更应更新新的 SRS 与追溯矩阵版本。

## 1. 读法

- 下表逐项列出 SRS 的所有功能需求 ID。连续范围表示范围中每个 ID 均有独立的 SRS 验收条件和追溯，不表示这些需求可以合并实现。
- “既有证据”只描述当前基线/TV 已证明的范围；“正式验收”是产品完成所需证据。**部分验证**不等同正式验收通过。
- TV-01/02/03 是既有技术验证，不是产品验收；本矩阵不新增 TV。
- 代码/源码参考的详细类、函数、固定 commit 与许可证见 [开源源码研究报告](../BeeSmart_PDA_Builder_Open_Source_Research_v1.0.md)。业务和 Plan/Fact 决策以 [Design Baseline](../PDA_WMS_Builder_Design_Baseline_v1.0.md) 与 [Plan / Fact Design](../PDA_WMS_Builder_Plan_Fact_Design_v1.1.md) 为准。

## 2. SRS 功能需求追溯

### 2.1 平台、Application、Menu、Page

| 需求 ID | SRS 主题 | 来源依据 | 既有证据 / 状态 | 正式验收证据 |
|---|---|---|---|---|
| GEN-001 | Runtime 业务无关、支持托盘与非托盘 | Design Baseline §1–2；TV-01/02；本轮 D-002 | TV-01/02 同一 Runtime 运行不同 JSON；模拟场景通过。业务无关规则已定义。 | AT-03、AT-05、AT-06：两种管理模式和新增作业配置不引入 Runtime 业务分支。 |
| GEN-002 | Designer/Runtime 同一 JSON | 本轮 D-003、D-011；TV-01 JSON Runtime | Runtime 消费 JSON 已在 TV-01 冒烟；Designer 尚未交付。 | AT-02：视觉编辑、JSON 编辑、预览、校验和运行引用同一定义。 |
| GEN-003 | 配置引用完整性和可追踪 | Research §4；本轮 D-004/007 | TV 配置有 Registry key；完整 App 依赖闭包/发布校验未验证。 | AT-01..04：复制、导入、停用、发布时报告缺失/不兼容引用。 |
| GEN-004 | 独立扩展可发现且不改核心 | TV-02 Supplement §4；本轮 D-004 | 独立扩展 addon 已验证 Runtime Registry 插件加载、Runtime 核心冻结；Designer 自动发现未实现。 | AT-03：新增组件/插件后由元数据发现、配置并调用，Runtime/Designer 核心无场景专用改动。 |
| GEN-005 | 写入/确认通过受控 ORM | Design Baseline §10；TV-01/03；SRS ORM | TV-01 受控 ORM Action 冒烟、TV-03 入库/托盘真实方法验证。 | AT-04、08、09、12：未授权、非法参数和未授权预览写入均由服务端拒绝。 |
| APP-001 | 创建、编辑、复制、停用 Application | 本轮 D-007；原 SRS 指令 | TV 未验证正式 Application Builder。 | AT-01：操作不同 App，复制后配置独立，停用不影响其他 App。 |
| APP-002 | 货主级独立 App 与适用范围 | 本轮 D-007；Plan / Fact Design §5 | TV-03 双货主配置证明业务差异可配置，不等于 App 管理功能完成。 | AT-01：货主/项目/仓库用户只能加载授权 App，直接 URL/RPC 亦隔离。 |
| APP-003 | App 引用与依赖管理 | Research §4；SRS Input | 未验证正式引用治理。 | AT-01、03：名称、入口、菜单、页面、扩展、脚本及 Action 引用可检查。 |
| APP-004 | 草稿与发布隔离 | 本轮 D-007 | TV 未验证。 | AT-01：编辑草稿不改变 PDA 已发布运行版本。 |
| APP-005 | 版本化且 App 间独立发布 | 本轮 D-007 | TV 未验证。 | AT-01：发布 App A 不改变 App B 的配置或版本。 |
| APP-006 | 基础发布版本回滚 | 本轮 D-007；eh_board 版本历史仅为参考 | 参考源码有局部布局恢复；BeeSmart App 回滚未验证。 | AT-01：恢复完整指定 App 基础发布版本并保留审计。 |
| APP-007 | 发布前完整校验 | 本轮 D-004、D-007、D-011 | TV 无完整 App 依赖发布验证。 | AT-01..04：缺少页面/组件/脚本/Action 引用时拒绝发布且定位错误。 |
| APP-008 | 配置导入、导出、复制 | Research eh_board portable JSON；本轮 SRS scope | TV 未验证跨环境导入导出。 | AT-01：导入执行结构/引用校验，按逻辑 key 绑定且不误用源 ID。 |
| APP-009 | 范围权限及 App 生命周期审计 | 本轮 D-007；Baseline §7 | TV 验证部分作业用户权限，不含正式发布审计。 | AT-01、10：用授权/未授权账号验证并检查对象、版本、人员、时间及结果。 |
| APP-010 | 成熟 Application 作为新 App 模板 | 本轮 v1.1 D-028；已确认 App 复制机制 | TV 未验证正式 App 模板复制。 | AT-01：复制成熟 App 后新配置独立，源 App 发布版不变；复用既有复制机制。 |
| APP-011 | 发布/回滚保护进行中作业和已确认 Fact | 本轮 v1.1 D-027；数据库为 Fact 来源（Baseline §6） | TV 未验证 App 发布或回滚对活跃作业的影响。 | AT-01/10：发布/回滚期间活跃作业可继续或恢复，已确认 Fact 仍能从 ORM 核对。 |
| APP-012 | 配置版本回滚与 addon 代码版本分离 | 本轮 v1.1 D-027 | TV 未验证正式 App 回滚；现有 Runtime/插件代码部署不属于 App 回滚能力。 | AT-01：应用回滚只恢复配置快照，不切换或回滚 OWL/Plugin/Python addon 代码。 |
| MENU-001 | 可视化配置首页菜单 | 本轮 D-007；Mobile WMS 参考页面 | TV JSON 可渲染页面，未有正式 Menu Builder。 | AT-01：Home 根据发布菜单分组与排序显示入口。 |
| MENU-002 | 分组、排序、图标、标题、条件 | 本轮 D-007；Research 各 Designer | 未验证。 | AT-01/02：编辑、预览与运行一致，条件隐藏不破坏菜单。 |
| MENU-003 | 菜单目标页或授权导航动作 | 本轮 D-007；TV 页面导航能力 | TV 有配置导航基础，正式菜单引用关系未验证。 | AT-01/02：入口能导航，失效/缺失目标阻止发布。 |
| MENU-004 | 菜单不是权限边界 | Baseline §10；本轮 D-007 | TV Action Executor 有服务端授权机制，正式 App/Menu 权限未验证。 | AT-01、04：隐藏入口后直接访问仍由服务器拒绝。 |
| MENU-005 | 不固定仓库作业枚举 | Baseline §1；TV-02 Registry | 作业插件可扩展已验证，正式 Menu Builder 未验证。 | AT-03：新 Page/Action 可配置到菜单，无 Runtime 核心作业类型分支。 |
| PAGE-001 | 唯一 Page Definition JSON | 本轮 D-003、D-011 | Runtime JSON 已验证；Visual Designer 未验证。 | AT-02：可视、JSON、保存、预览、运行读写同一 JSON。 |
| PAGE-002 | 组件目录、手机画布、树、属性、事件区 | 本轮 D-004；Research AMIS/Form Create/Epage | 仅源码研究，没有 BeeSmart Designer。 | AT-02/03：选择节点后各面板定位同一节点，编辑即时反映。 |
| PAGE-003 | 固定头、滚动内容、固定操作栏 | 本轮 D-005；Mobile WMS 图片 | Runtime 有基础 PDA 组件但正式 Designer 未验证。 | AT-02：内容滚动时固定区正确且不遮挡交互。 |
| PAGE-004 | 纵向、横向、卡片网格、必要嵌套 | 本轮 D-005 覆盖 Research 的单一纵向建议 | 无正式 Designer 验证。 | AT-02：布局配置、预览、Runtime 一致；容器遵守声明的子节点规则。 |
| PAGE-005 | 不支持自由坐标画布 | 本轮 D-005；Research eh_board 网格分析 | 设计决策已明确，产品未实现。 | AT-02：配置仅表达流式布局，不依赖 x/y 位置并可响应式重排。 |
| PAGE-006 | 添加、插入、删除、复制、排序、树选择 | Research Form Create/Epage；原 SRS 指令 | 外部源码有类似能力，BeeSmart 未验证。 | AT-02：所有编辑操作更新唯一 JSON 且组件 ID/引用有效。 |
| PAGE-007 | Home/List/Operation/Form 可编辑模板 | 本轮 D-006 | 无正式模板交付验证。 | AT-02：模板可继续编辑，不需专用 Runtime 页面代码。 |
| PAGE-008 | 高级 JSON 编辑 | 本轮 D-011 | Runtime JSON 有配置；正式 Designer 的 JSON 编辑器未验证。 | AT-02：合法配置进入同一 Designer/Runtime；非法配置显示定位错误且不覆盖有效配置。 |
| PAGE-009 | 所有编辑入口执行相同校验 | 本轮 D-003/011 | 未验证 Designer 和 JSON 双入口一致性。 | AT-02：相同非法结构/引用无论入口均拒绝，合法项结果一致。 |
| PAGE-010 | JSON 节点标识、属性、绑定、事件、区域 | TV-01/02 JSON；Research Schema | Runtime 消费部分结构已验证；完整正式协议由 TDD 落地。 | AT-02/03：递归渲染；未知类型/非法属性在发布前定位。 |
| PAGE-011 | 撤销、重做、预览、草稿保存 | Research AMIS/Form Create；原 SRS 指令 | 开源源码有编辑历史机制；BeeSmart 未验证。 | AT-02：恢复编辑状态；预览不写发布版本。 |
| PAGE-012 | 页面复制及跨授权 App 复用 | 本轮 D-007；SRS Input 建议已确认 | 未验证。 | AT-01/02：复制后节点和依赖独立；目标缺插件阻止发布。 |
| PAGE-013 | 兼容性和迁移校验 | 本轮 D-004；Research Schema versions | 无正式 Page Schema 迁移能力验证。 | AT-02/03：运行时/扩展不兼容时阻止发布并给出页面路径。 |

### 2.2 组件、插件、JS、ORM Action 与 Runtime

| 需求 ID | SRS 主题 | 来源依据 | 既有证据 / 状态 | 正式验收证据 |
|---|---|---|---|---|
| COMP-001 | Component Registry 动态加载 | TV-01、TV-02 | JSON 驱动 OWL Component Registry 已通过冒烟/扩展测试。 | AT-03：独立 addon 新组件可由 Runtime 动态渲染；未知 key 明确失败。 |
| COMP-002 | 组件元数据驱动目录、默认值、属性 | 本轮 D-004；Research AMIS/Epage | TV Registry/插件元数据存在但不足以驱动 Designer；部分验证。 | AT-03：新增标准组件无需改 Designer 核心即可发现和自动生成编辑面板。 |
| COMP-003 | 属性 Schema、绑定、事件、I/O、区域元数据 | 本轮 D-004；Research §3 | 目前未形成统一 Designer 元数据契约。 | AT-03：由声明自动编辑属性、绑定、事件参数及容器限制。 |
| COMP-004 | 特殊组件自定义属性编辑器 | 本轮 D-004 | 未验证。 | AT-03：自定义编辑器仍更新唯一 JSON，无全局组件硬编码。 |
| COMP-005 | 基础 PDA 组件集 | TV-01/02、首轮用户 UI 参考 | 多数 Runtime 组件已在 TV 中实际使用；未作正式 Designer 元数据验收。 | AT-02/03：组合 Header、Scan/Input、List、Message、Action/Button/Bar、Container 形成页面。 |
| COMP-006 | WMS 复合展示/采集组件 | Baseline §4/9；TV-02/03 | ProductTracking、Fact、Plan/Fact 和相关复合交互在 TV 覆盖；正式 Designer 配置未验证。 | AT-03、05、06、08、09：用元数据组合产品追踪、作业明细与对象展示。 |
| COMP-007 | serial/lot/none 联动 | Baseline §4；TV-02 | 三种 tracking 组件联动在模拟/自动化验证。 | AT-05/06：真实业务场景分别验证显示、数量、焦点、产品切换清理。 |
| COMP-008 | 连续扫码和焦点恢复 | Baseline §3–4；TV-01/02 | 软件输入/回车及自动焦点部分验证；实体设备未验证。 | AT-05/06、NFR-010：浏览器及目标 PDA/扫码枪/摄像头验收。 |
| COMP-009 | 可配置声音、振动和视觉操作反馈 | 本轮 v1.1 D-030 | TV 未验证配置化反馈及设备能力降级。 | AT-14：成功/警告/错误按页面或操作配置反馈；不支持声音/振动时视觉反馈仍有效。 |
| PLUG-001 | Validator/Condition/Action/Parser/Merge/Compare 注册 | TV-02 supplement；Baseline §9 | TV-02 扩展插件注册与调用通过；产品正式注册契约未完成。 | AT-03/07：每类注册插件可配引用，缺插件校验失败。 |
| PLUG-002 | 插件元数据驱动 Designer | 本轮 D-004；Research AMIS Action Plugin | TV 插件有部分参数 metadata，但 Designer 未实现，部分验证。 | AT-03：自动发现、参数、默认值、限制和文档提示。 |
| PLUG-003 | 独立 addon 扩展不改核心 | TV-02 supplementary extension | Runtime 扩展已验证；Designer 侧自动发现未验证。 | AT-03：独立 addon 新增组件与插件，核心代码无需业务专用修改。 |
| PLUG-004 | 组合条件和响应式状态 | Baseline §9；TV-02 | Registry 条件及 UI 联动在 TV 中验证。 | AT-03/05：all/any/not 用于显示、禁用、必填、只读、分支；服务器仍重验。 |
| PLUG-005 | 通用校验器集合 | Baseline §9；TV-02 | 必填、数值、范围、重复等插件在 TV 覆盖。 | AT-03/05/06：合法放行、非法拦截；业务限制由 ORM 最终裁决。 |
| PLUG-006 | Parser/Merge/Compare 单一职责 | Baseline §8–9；TV-02/03 | TV-02 Parser/策略扩展与 TV-03 标签差异主流程有验证；Parser Hoot 验收结果缺失。 | AT-03/07：解析只标准化；批量 SN 全成全败由 ORM 保证并核对数据库。 |
| JS-001 | 内嵌 JS + JS Library | 本轮 D-008 | TV 测试 DB JS 能力验证部分脚本，不含正式 Library 资产管理。 | AT-11：两种脚本形态均可带参数、复用、绑定输出及审核。 |
| JS-002 | 两种脚本统一治理 | 本轮 D-008；TV-02 sandbox report | TV 只验证有限安全边界，正式权限/版本治理未验证。 | AT-11：任一入口均须授权、审核、测试并套用同一执行限制。 |
| JS-003 | 特殊逻辑/转换用途，不承载业务事务 | 本轮 D-008；Research §3.2/3.5 | TV 条码 Parser/自定义数据处理验证部分用途。 | AT-07/11：脚本处理受控数据，业务归属/持久化由 ORM 完成。 |
| JS-004 | 参数、上下文、结果、异常、超时 | TV-02 supplementary §6 | 正常、异常、超时等已做 TV 验证；需纳入正式脚本测试流程。 | AT-11：异常和超时后 Runtime 可继续，数据返回可绑定。 |
| JS-005 | 只能触发允许的已注册 Action | TV-01 Action Executor；TV-02 JS scope | TV 有受控 Action 机制；脚本发布策略未完成。 | AT-11：脚本不能任意选 ORM；未登记或未授权 Action 被拒。 |
| JS-006 | 限制 ORM/DOM/宿主/网络访问 | TV-02 supplementary §6 | TV 明确 Worker 非进程级沙箱，可信脚本边界已调查；不能称恶意代码强沙箱。 | AT-11：测试访问限制、超时、执行隔离和安全审查；发布只允许授权可信脚本。 |
| JS-007 | 脚本资产权限、版本、审核、停用与审计 | 本轮 D-008；Research 报告脚本治理缺口 | TV 未验证完整资产生命周期。 | AT-11、AT-01：引用追踪、未审不发布、停用/升级保护已发布引用。 |
| JS-008 | 脚本测试样例留存（Should） | 本轮 SRS 建议 | 尚无完整产品能力。 | AT-11：重复测试样例、不触发真实库存写入。 |
| ORM-001 | 可视化配置 ORM Action | 本轮 D-009 | TV-01 JSON 直接配置已注册 Action；可视化 Designer 未实现。 | AT-04：在 Designer 选择 Action，不允许输入任意 model.method。 |
| ORM-002 | Action 元数据发现及参数描述 | 本轮 D-004、D-009 | 服务端 Action Registry 已验证基础执行；Designer 元数据驱动未完成。 | AT-03/04：可见项受权限过滤，参数表单来自描述。 |
| ORM-003 | Record IDs/args/kwargs/输入和结果映射 | TV-01 result binding；本轮 D-009 | ORM 调用与返回绑定的基本链路通过；广泛参数结构/Designer 映射未完全验证。 | AT-04：核对输入映射、参数形状、返回变量更新和页面刷新。 |
| ORM-004 | Plan/Fact/CRUD/Validate/Cancel/Lock 等独立绑定 | Plan / Fact Design §6；TV-03 mapping | TV-03 入库、托盘绑定真实调用；所有作业方法/锁未验证。 | AT-04、08–10：分别绑定不同现有 ORM Method，无统一命名要求。 |
| ORM-005 | 服务端 Action/用户/记录/参数校验 | TV-01 registry/executor；TV-03 real ORM | 有受控执行证据；产品级越权矩阵不完整。 | AT-04、10：未注册、无权限、越权 record IDs/非法参数服务端拒绝。 |
| ORM-006 | ORM 事务和异常/幂等/库存规则 | Baseline §10；TV-03 | 入库与托盘绑定真实事务及库存核对通过；出库及锁场景缺失。 | AT-08..10：业务异常回滚、重复/并发不产生违规事实。 |
| ORM-007 | 不要求统一持久化表/Action 接口 | Plan / Fact Design §3、§7 | TV-03 使用真实业务模型及实验适配，符合无统一 Fact 模型原则。 | AT-08/09：异构来源真实模型映射到同一 Runtime，不新增平台统一事实表。 |
| ORM-008 | Odoo 后台 ORM Action Definition 管理 | 本轮 v1.1 D-023 | TV 验证受控 Action 调用，但未验证数据库配置的 CRUD/复制/停用/测试与引用查看。 | AT-04：授权管理员在后台管理完整 Action 定义；新增 Action 不修改 Registry 源码；执行仍经服务端授权及业务 Method。 |
| RUN-001 | 只加载授权范围已发布 App | 本轮 D-007；TV 未覆盖正式 App 发布 | 正式应用加载/版本权限未验证。 | AT-01、10：草稿不可被 PDA 加载；不匹配用户不能直接请求。 |
| RUN-002 | OWL 动态渲染组件和响应式刷新 | TV-01、TV-02 | JSON 渲染、Registry、返回刷新已通过冒烟/自动化。 | AT-02/03：Designer 输出的配置动态加载并更新绑定。 |
| RUN-003 | app/page/context/state/event/result 变量空间 | TV-01 Runtime；原 TV architecture | Runtime 六个变量空间已在 TV-01 基本验证。 | AT-02/04：变量选择器与数据更新在设计、运行一致。 |
| RUN-004 | Load/扫码/输入/点击事件路由 | TV-01/02 | 配置事件和扫码路由有 TV 验证。 | AT-02/04/07：声明事件经 Validator、Condition、Action、结果绑定执行。 |
| RUN-005 | 顺序异步动作、分支、错误、导航 | TV-02 Registry/event routing | 常见事件执行和错误路径部分验证；正式 Designer 尚未验证。 | AT-02/04：动作顺序、条件分支、错误提示/焦点/导航可复现。 |
| RUN-006 | 嵌套作用域/重置/焦点 | v1.1 D-026；Baseline §5；TV-02 | 多层作用域、重入、局部重置 TV 验证；统一“未确认即禁止切换”规则需产品验收。 | AT-05/06/10：未确认输入时阻止切换；确认/主动清除后切换并清下级临时上下文，保留 Fact。 |
| RUN-007 | 统一扫码路由，不硬编码 WMS 类型 | Baseline §3、§8；TV-02/03 | Parser、识别、事件分支和不同标签流程有验证；TV-03 Parser Hoot 用例缺记录。 | AT-03/07：通过配置/插件改变识别优先级，不改 Runtime。 |
| RUN-008 | UI 状态和业务状态机分离 | Baseline §1、§10；TV-03 ORM | 业务 Method 负责真实校验有入库/托盘绑定证据。 | AT-08/09：UI 导航不能完成业务动作，Method 决定事实和状态。 |
| RUN-009 | 纯 UI/模拟/授权真实测试三种预览 | 本轮 D-010 | TV 未验证 Builder 预览隔离。 | AT-02/12：纯 UI 禁止写/Validate；模拟只用样例；真实测试显式授权测试环境。 |
| RUN-010 | JSON/视觉编辑相同结构和引用校验 | 本轮 D-011 | Designer 尚未实现。 | AT-02：等价非法输入从两入口均拒绝；相同规则及定位结果。 |
| RUN-011 | 不承诺离线作业 | Baseline 数据库为事实来源 | TV 不验证离线功能。 | AT-12：断网不将未确认输入显示为持久化，服务器确认动作不可执行。 |
| RUN-012 | 授权页面调试视图 | 本轮 v1.1 D-029 | TV 未验证 Designer/Runtime 页面调试视图。 | AT-13：授权配置人员可查看变量、事件、Action 参数/结果和 JS 错误；敏感值、权限及预览隔离仍有效。 |
| RUN-013 | 用户选择授权 Application | 本轮 v1.1 D-030 | TV 未验证正式 Application 选择首页。 | AT-13：多 App 显示授权列表；唯一 App 直接进入；无授权 App 不泄露其他应用。 |

### 2.3 WMS 业务与安全/非功能需求

| 需求 ID | SRS 主题 | 来源依据 | 既有证据 / 状态 | 正式验收证据 |
|---|---|---|---|---|
| WMS-001 | 托盘/非托盘共用 Runtime，托盘可选 | Baseline §2；TV-02/03 | TV-02 两种模拟场景；TV-03 托盘绑定真实集成。 | AT-05/06：分别核对有/无托盘业务对象，使用同 Runtime。 |
| WMS-002 | 配置化多层对象及非线性切换 | v1.1 D-026；Baseline §2、§5；TV-02 | TV-02 多层模拟和对象重入验证；统一切换守卫需正式验收。 | AT-05/06：未确认输入时切换被阻止；确认/主动清除后切换并重置下级临时上下文，已保存 Fact 保持不变。 |
| WMS-003 | 重扫已有 location/pallet/product/LOT 恢复 | Baseline §5；TV-02 | 模拟作用域/对象重入通过；WorldDepot 所有层级真实验证有限。 | AT-05/06：ORM 回读对应对象及 Fact；重入本身无数量副作用。 |
| WMS-004 | LOT 累计 | Baseline §5；TV-02 | 模拟 LOT 累加已验证。 | AT-05/06：真实业务重复有效确认后总量准确，重扫不重复写。 |
| WMS-005 | SN=1、重复 SN 拒绝、条件性计划外 SN 拒绝 | v1.1 D-025；Baseline §5、§8；TV-02/03 | 模拟重复防护及真实入库 SN 业务部分验证；TV 未覆盖“没有 SN 清单时允许合法新 SN”的完整产品规则。 | AT-05/07：重复 SN 始终拒绝；仅计划明确提供 SN 清单且要求一致时，计划外 SN 才由 Method 拒绝。 |
| WMS-006 | 未确认输入禁止切对象 | v1.1 D-026；Baseline §3；TV-02 | 模拟规则有自动化验证；真实业务浏览器路径需正式验收。 | AT-05/06：未确认输入时禁止切换；确认或主动清除后可切换并清空下级临时上下文，Fact 不变。 |
| WMS-007 | tracking 联动及默认值 | Baseline §4；TV-02 | serial/lot/none 模拟组件联动已通过。 | AT-05/06：实体业务显示、焦点、数值默认、切换清除输入均验证。 |
| WMS-008 | 采集确认后实时保存 Fact | Baseline §6；TV-02/03 | 模拟 Fact 与真实 inbound 持久化已验证。 | AT-05/06/08/09：保存后 ORM 回读，刷新/重登录恢复。 |
| WMS-009 | 普通/GS1/复合/客户标签 | Baseline §8；TV-03 双货主标签 | 分离与复合标签在 TV-03 主流程验证；Parser Hoot 测试页无结果。 | AT-07：Parser 测试和浏览器扫描覆盖配置格式，不扩成固定枚举。 |
| WMS-010 | Unknown 码只在可追踪产品上下文接受 | Baseline §3；TV-02 | 规则在 TV 模拟流程覆盖。 | AT-05/06：无当前产品或 tracking none 时由服务端拒绝 LOT/SN 候选。 |
| WMS-011 | 多 SN 批次全成全败 | Baseline §8、v1.1 D-025；TV-02/03 | 后端原子性有 TV 自动化覆盖；TV-03 Parser Hoot 层未确认执行。 | AT-07：批次含重复或违反业务规则的 SN 时整批拒绝；计划外限制只在明确 SN 清单一致性规则下适用，ORM 查询证明无部分新增。 |
| WMS-012 | Plan/Fact/Compare/Validate 可分开绑定；入库典型模型 | Plan / Fact Design §3、§6；v1.1 D-024 | TV-03真实入库 Plan/Fact/Validate 部分链路验证；TV 具体 WorldDepot 模型映射记录见 E2E/Method 报告。 | AT-08：入库验收 Plan=inbound.order、Fact=stock.picking；由对应业务 Method 读取、保存和 Validate。 |
| WMS-013 | 异构 Plan/Fact 和聚合维度；托盘绑定典型模型 | Plan / Fact Design §7；TV-03；v1.1 D-024 | TV-03 有真实模型不同粒度映射、托盘明细核对；完整比较维度验收未覆盖。 | AT-05：托盘货物绑定 Plan=stock.picking、Fact=业务 Method 重写的 stock.move.line；多 Fact/多层级和差异由配置/Method 处理，不固定在 Runtime。 |
| WMS-014 | 差异显示及按业务规则阻断 Validate | Baseline §6；TV-02 simulated Plan/Fact | 模拟差异提示有验证；真实业务差异阻断应由相应 Method 实测。 | AT-05/08/09：阻断型业务服务端重查；盘点允许差异由自身 Method 定义。 |
| WMS-015 | Fact 查看、修改、删除、累加 | Baseline §6；TV-02/03 | TV-02 后端 CRUD 覆盖；TV-03 浏览器删除 Fact 未单独验证。 | AT-05/06/08：浏览器修改/删除并 ORM 回读一致，非法更新不改变事实。 |
| WMS-016 | 数据库/真实模型是已确认事实唯一来源 | Baseline §6；TV-03 | 真实 inbound/pallet ORM 核对通过；部分 WMS 场景未验。 | AT-08/09：刷新从业务 ORM 重建 Fact；前端 state 不可伪造确认事实。 |
| WMS-017 | 整票完成/取消，Validate 是最终确认 | Baseline §6；TV-03 inbound validate | 入库真实 Validate 有证据；出库、取消和所有流程节点未完成。 | AT-08/09：完整票级操作和取消；无统一部分完成状态；核对真实业务状态。 |
| WMS-018 | 独占锁、正常释放、主管解锁、恢复 | Baseline §7；TV-02 simulated lock | TV-02 实验模型双用户锁通过；TV-03 WorldDepot 单据锁未验证。 | AT-10：双用户真实业务锁、正常退出、后台解锁、恢复 ORM Fact。 |
| WMS-019 | 失效会话、并发、幂等和事务 | Baseline §7–8；TV-02 | 模拟旧 token/批量原子性验证；TV-03真实单据锁缺口。 | AT-07/10：失效 token 写入拒绝、Fact 不变；批量及并发核对事务一致。 |
| WMS-020 | 不可跳过的业务确认节点 | Baseline §6；Plan / Fact Design §2.1 | 入库确认有 TV-03 真实证据；真实多步出库未验证。 | AT-09：出库多步作业逐个由 ORM Method 确认，单纯页面跳转不能改变状态。 |
| SEC-001 | 配置、审核、发布、作业权限分离 | 原 SRS 指令；本轮 D-007/008 | TV 有实验用户和 Action 访问检查；正式角色矩阵/发布审计未验证。 | AT-01/04/10/11：真实角色账号分别测试允许与拒绝。 |
| SEC-002 | UI 条件不是授权边界 | Baseline §10；TV Action Executor | ORM 权限机制存在；跨货主/项目/单据完整产品攻击用例未通过验收。 | AT-01/04/10：直接 RPC/URL 越权请求被拒且无数据泄露。 |
| SEC-003 | ORM Action 白名单及服务端拒绝 | TV-01/02 Action Registry | 受控 key 执行在 TV 验证。 | AT-04：任意 Model/Method/Action key/超范围参数均被服务端拒绝。 |
| SEC-004 | JS 限制上下文、审查和安全边界 | TV-02 Supplement §6；Research §3.2/3.3/3.4 | 可信脚本的异常/超时/受限上下文已测试；不是进程级恶意代码隔离。 | AT-11：发布安全评审、可访问资源、超时、异常恢复的实际测试。 |
| SEC-005 | 发布配置及扩展依赖版本隔离 | 本轮 D-007；Research app lifecycle | TV 未验证正式 App 版本闭包。 | AT-01/03：修改/升级草稿依赖不改变已发布 App。 |
| SEC-006 | 发布/回滚/解锁/Validate 审计 | 原 SRS 指令、Baseline §7 | TV 记录有验证日志，正式审计模型及完整事件未验。 | AT-01/08/10：查询对象、版本、用户、时间、动作及结果审计数据。 |
| SEC-007 | 许可证合规，不复制未经核准 OPL-1 | Research §2、§3.1；本轮 D-013 | 研究源码有许可证索引；产品依赖清单/分发核验尚需正式验收。 | AT-03/产品发布检查：许可证清单经审查，eh_board OPL-1 未未经许可进入产品。 |
| SEC-008 | 未审核脚本不能发布，错误不泄密 | 本轮 D-008；TV-02 JS boundary | TV 验证异常捕获；正式脚本工作流和错误脱敏未验证。 | AT-11：未审脚本拒绝引用；业务错误安全显示且可关联追踪。 |
| NFR-001 | PDA 小屏、纵向为主、布局适配 | 本轮 D-005；Mobile WMS 截图 | 截图提供视觉参考，实体设备矩阵尚未定/验。 | AT-02、NFR-010：在已批准的目标屏幕测无溢出、固定区可触达。 |
| NFR-002 | 连续扫码和焦点可用性 | Baseline §3–4；TV-01/02 | 软件键盘 Enter/焦点有验证；实体设备未验证。 | AT-05/06、NFR-010：按目标扫码枪/设备连续输入、错误恢复焦点。 |
| NFR-003 | ORM 事务、原子性、幂等、恢复 | Baseline §6–8；TV-02/03 | 实验原子性和真实入库事务部分通过；出库/真实锁仍缺。 | AT-07..10：批量全成全败、失败回滚、幂等、真实业务状态与库存一致。 |
| NFR-004 | 版本/依赖更新不静默破坏配置 | 本轮 D-007；Research schema / version | TV 未验证正式应用依赖快照/升级。 | AT-01/03：不兼容依赖发布拒绝，基础版本可恢复。 |
| NFR-005 | 配置/发布/脚本/锁审计 | 原 SRS 指令；本轮 App/JS 决策 | 现有 TV 日志不能证明产品审计完整。 | AT-01/10/11：按操作类别抽查审计事件和角色。 |
| NFR-006 | 运行异常后恢复已保存 Fact | Baseline §6–7；TV-02 | 模拟作业重登恢复已验证；真实业务锁恢复待验证。 | AT-05/08/10：断开/刷新/重登后 ORM 恢复，失效会话不可写。 |
| NFR-007 | 不把未授权数据载入前端 | Baseline §10；TV Action permission | Action 侧授权已有基础；App/Page 数据范围未完整验证。 | AT-01/04：不同货主/项目用户不能读取其他范围应用、元数据或 Fact。 |
| NFR-008 | 模拟动作测试（Should） | 本轮 D-010；Research preview | TV 未验证 Designer 中完整模拟器。 | AT-02/12：预设输入和模拟返回可重复，不产生真实写入。 |
| NFR-009 | 性能及并发量化基线 | 原 SRS 指令；当前没有经确认指标 | TBD：尚无目标值，不对性能达标作结论。 | 产品提供设备/网络/数据量目标后，TDD/实施计划制定量测和门槛。 |
| NFR-010 | 支持设备/OS/浏览器/扫码方式 | 本轮用户参考图和 Baseline §3 | TBD：实际 PDA/OS/扫描设备矩阵未提供；TV 不是实体设备验收。 | 正式选定硬件后执行现场扫码枪/摄像头、焦点、滚动和固定操作栏验收。 |

### 2.4 多语言

| 需求 ID | SRS 主题 | 来源依据 | 既有证据 / 状态 | 正式验收证据 |
|---|---|---|---|---|
| LOC-001 | 菜单和 PDA 文案多语言 | 本轮 v1.1 D-029 | TV 未验证文案译文维护/语言切换。 | AT-14：授权配置人员维护译文；菜单、标签、按钮和提示按用户语言显示，缺译文使用默认语言。 |

## 3. 端到端验收场景追踪

| 验收场景 | 主要需求覆盖 | 证据要求 |
|---|---|---|
| AT-01 Application 独立性 | APP-001..010、APP-012、MENU-001..005、SEC-001/005/006、RUN-001 | 两个货主应用、成熟 App 模板复制、草稿隔离、分别发布、配置回滚不改 addon 版本、审计与直接访问权限测试。 |
| AT-02 同 JSON 编辑/预览 | PAGE-001..013、RUN-009/010、NFR-001 | Designer 和 JSON 编辑、模板、流式布局、预览、结构/引用校验一致；无写入。 |
| AT-03 扩展发现 | GEN-004、COMP-001..006/009、PLUG-001..006、SEC-007 | 独立扩展包新增组件/插件，元数据驱动 Designer 和 Runtime，操作反馈配置及许可证检查。 |
| AT-04 ORM Action | GEN-005、ORM-001..008、RUN-003..005、SEC-002/003 | 授权管理员后台创建/复制/编辑/测试/停用 Action、管理授权范围、查看引用；配置 Model.Method 参数/结果，验证权限拒绝。 |
| AT-05 托盘作业 | COMP-007/008、RUN-006、WMS-001..008、WMS-012/013、WMS-014..019、NFR-002/006 | Plan=stock.picking、Fact=业务 Method 重写的 stock.move.line；多层切换规则、重入、tracking、Fact 编辑删除、恢复、差异及真实 ORM 查询。 |
| AT-06 非托盘作业 | COMP-007/008、WMS-001..008、WMS-012..019、NFR-002/006 | 不依赖 package；真实业务数据和 Fact 经 ORM 核对。 |
| AT-07 复合标签与批量 SN | PLUG-006、WMS-009..011、WMS-019、NFR-003 | 分离/复合标签、Parser 自动化测试、多 SN 整批拒绝及数据库无部分写入。 |
| AT-08 真实入库 | ORM-004..007、WMS-012..017、WMS-019、NFR-003/006 | Plan=inbound.order、Fact=stock.picking；调用对应 Method 并检查单据状态、数量、tracking 和相关库存事实。 |
| AT-09 真实出库及多步节点 | ORM-004..007、WMS-012..017、WMS-020、NFR-003 | 真实 outbound Plan/Fact、各节点业务确认、库存及出库状态；不能以入库验证替代。 |
| AT-10 作业锁和恢复 | APP-009/011、WMS-018/019、SEC-001/002/006、NFR-003/005/006 | A/B/主管真实账号，单据锁、旧 token 拒绝、事实不变、重入恢复；发布/回滚期间活跃作业和已确认 Fact 不丢失。 |
| AT-11 JS 安全和恢复 | JS-001..008、SEC-004/008 | Inline/Library、复用、参数、校验/转换、异常/超时/访问限制、未授权/未审核拒绝。 |
| AT-12 预览与授权真实测试 | RUN-009/011、SEC-001..004、NFR-008 | UI-only 无业务调用；模拟只用模拟结果；授权非生产测试可执行真实 Method，环境提示明确。 |
| AT-13 应用选择与调试 | RUN-012/013、SEC-001..004 | 多个授权 App 时选择，唯一 App 时直达；授权配置人员检查变量、事件、Action 参数/结果和 JS 错误，不绕过权限与预览隔离。 |
| AT-14 多语言与设备反馈 | LOC-001、COMP-009、NFR-001/002/010 | 核对菜单/标签/按钮/提示译文，以及按配置的声音、振动、视觉反馈和设备能力降级。 |

## 4. 既有 TV 证据索引与边界

| 证据文件 | 本矩阵认可的事实 | 不可据此宣称 |
|---|---|---|
| [TV-01 报告](../../tv/docs/tv01_technical_validation_report.md) | 浏览器冒烟：JSON 渲染、动态 Component Registry、配置事件调用 ORM Method、返回结果绑定/刷新；后端最终 9 项通过。 | 不能宣称正式 Designer、真实库存作业或硬件 PDA 已验收。 |
| [TV-02 报告](../../tv/docs/tv02_technical_validation_report.md) | 同 Runtime 模拟托盘/非托盘、组件/插件、WMS 实验 Fact 和页面功能；最终后端 22 个实际测试方法 0 failure/0 error。 | 不能把模拟 Fact 当真实库存业务集成；不能把 Worker 叫做恶意 JS 进程级安全沙箱。 |
| [TV-02 补充报告](../../tv/docs/tv02_supplementary_validation_report.md) | 独立扩展、锁竞争/恢复和可信 JS 边界等报告所列验证。 | 不能覆盖 WorldDepot 真实单据锁或正式脚本治理生命周期。 |
| [TV-03 来源分析](../../tv/docs/tv03_source_analysis_report.md) / [Method 映射](../../tv/docs/tv03_business_method_mapping.md) | 真实 WorldDepot inbound 模型、picking/move line 关系及被核实的业务方法。 | 不能假定所有出库/客户业务方法均已存在或已验证。 |
| [TV-03 浏览器/ORM 记录](../../tv/docs/tv03_e2e_validation_record.md) | 报告中真实 inbound、托盘绑定、两个货主和标签差异操作及 ORM 核对。 | 不能替代出库 E2E、WorldDepot 锁、Fact 浏览器删除、实体 PDA 和 Parser Hoot 的缺失证据。 |
| [TV-03 最终报告](../../tv/docs/tv03_technical_validation_report.md) | 合并后端回归最终 27 个实际测试方法 0 failure/0 error；真实入库及托盘绑定核心流程通过。 | 不能把 27 项后端通过等同完整产品/Builder/出库验收。 |
| [开源研究报告](../BeeSmart_PDA_Builder_Open_Source_Research_v1.0.md) | 四套参考项目在固定版本的实际源码机制、许可证及适配边界。 | 开源项目存在的功能不自动变为 BeeSmart 需求；也不证明 BeeSmart 已有该能力。 |

## 5. SRS / Decision Log / Traceability 一致性检查

- 本矩阵包含 SRS 中 GEN、APP、MENU、PAGE、COMP、PLUG、JS、ORM、RUN、WMS、SEC、NFR、LOC 全部功能需求 ID（共 118 项）。
- APP 独立发布/草稿隔离/回滚及横向、网格、嵌套流式布局均作为 Must；不保留 SRS Input 的旧待确认口径。
- ORM Action 管理、入库/托盘绑定 Plan/Fact 示例、SN 计划一致性条件、未确认输入切换守卫、配置/代码版本边界和全部补充功能已在 SRS、Decision Log、验收场景中相互对应。
- 只有量化性能值、目标设备矩阵和实现层技术接口留待输入/TDD；Runtime、统一 JSON、Builder 核心范围、应用发布能力、JS 双形态、ORM Action 可视化及预览安全均已确定。
- 本轮仅新增 v1.1 三份文档，保留 v1.0；未更改 Runtime、业务模块、数据库、测试环境或 Odoo 安装状态。
