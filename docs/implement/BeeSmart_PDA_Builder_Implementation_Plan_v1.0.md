# BeeSmart PDA Builder Implementation Plan v1.0

**批准补充：** Builder 管理权限按 TD-039 收敛至单一 PDA Builder Administrator 组；Runtime 保留 Application 使用授权，业务数据访问交由当前用户 ORM ACL、Record Rules 和 Method。后续 CC 不增加细粒度 Builder/Action 权限矩阵。

| 属性 | 内容 |
|---|---|
| 状态 | Approved / Baseline（已批准，实施基线） |
| 版本 | 1.0 |
| 日期 | 2026-12-30 |
| 产品需求基线 | [冻结 SRS v1.1](../design/BeeSmart_PDA_Builder_SRS_v1.1.md) |
| 技术设计基线 | [冻结 TDD v1.1](../design/BeeSmart_PDA_Builder_TDD_v1.1.md) |
| 决策与追溯 | [Technical Decision Log v1.1](../design/BeeSmart_PDA_Builder_Technical_Decision_Log_v1.1.md)、[Design Traceability v1.1](../design/BeeSmart_PDA_Builder_Design_Traceability_v1.1.md) |
| 实施边界 | 冻结实施顺序与边界；CC 按独立工作包授权执行 |

## 1. 实施目标和约束

本计划把冻结的 SRS v1.1 和 TDD v1.1 分解为九个连续 CC。实现目标是交付统一的 Odoo 18 CE + OWL PDA Builder、共享 Runtime、元数据驱动 Designer、受控 ORM Action 和真实 WMS 业务适配。TV-01/02/03 已验证的行为和测试作为复用基线；实验 addon、JSON、业务适配和测试数据都先审查后移植或重写，不把实验模块直接作为生产 addon 安装。

始终遵循“能抽象的组件化，能配置的配置化，难以抽象的 JS 化，业务事务 ORM 化”。Runtime 不依赖 WMS 对象，Designer 与 Runtime 只使用同一 Page Definition JSON，仓储事务由真实业务 ORM Method 负责。五类作业模式只是可复用组件和配置的组织参考，不新增模式字段或作业引擎。

实施不修改已冻结的业务范围，不建设 BPM、离线作业、统一 Plan/Fact 表、自由坐标画布或多版本软件 Runtime。JS 只面向授权并经审核的可信脚本；TV-02 的 Worker/CSP 结果不宣称为进程级恶意代码沙箱。

## 2. 基线证据与实施前置

### 2.1 已验证、应复用的资产

| 资产 | 已有证据和复用方式 | 正式产品中的边界 |
|---|---|---|
| TV-01 OWL Runtime | [`runtime.js`](../../tv/pda_wms_builder_tv01/static/src/js/runtime.js)、[`components.js`](../../tv/pda_wms_builder_tv01/static/src/js/components.js)、[`actions.js`](../../tv/pda_wms_builder_tv01/static/src/js/actions.js)、[`barcode_runtime_base.js`](../../tv/pda_wms_builder_tv01/static/src/js/barcode_runtime_base.js) 及 9 个后端测试证明 JSON 渲染、通用变量、事件和动态组件更新可运行。 | 作为可移植代码和回归基线；移植到正式 addon 后按 TDD 合同整理、测试，不依赖 TV addon。 |
| TV-01 ORM Action Executor | [`action_registry.py`](../../tv/pda_wms_builder_tv01/models/action_registry.py) 和测试证明受控 `model.method`、参数校验、权限拒绝及返回绑定。 | 复用安全调用链思路；正式产品增加后台 Action Definition 管理、引用查看、版本契约及实时权限校验。 |
| TV-02 Components / Plugins | [`wms_components.js`](../../tv/pda_wms_builder_tv02/static/src/js/wms_components.js)、[`wms_plugins.js`](../../tv/pda_wms_builder_tv02/static/src/js/wms_plugins.js) 及独立 extension 证明组件、复合组件、Validator、Condition、Local Action、Merge、Parser 可插件化。 | 选择成熟组件行为并纳入正式 Registry；不将盘点实验模型作为生产业务模型。 |
| TV-02 Script 执行原型 | [`custom_js_sandbox.js`](../../tv/pda_wms_builder_tv02/static/src/js/custom_js_sandbox.js) 与补充测试覆盖输入输出、异常、超时和访问限制。 | 仅采用受审可信脚本边界；复核安全策略，禁止把它描述成操作系统级或浏览器进程级沙箱。 |
| TV-03 真实入库适配 | [`wms_integration.py`](../../tv/pda_wms_builder_tv03_extension/models/wms_integration.py)、业务映射及真实浏览器/ORM 记录证明 WorldDepot 入库、`stock.picking`、`stock.move.line`、Validate、托盘绑定可集成。 | 逐个 Method 复核真实业务模型、ACL、事务、状态和返回结构；实验适配仅作证据和测试样例。 |
| 自动化回归资产 | TV 报告记录 TV-01 9、TV-02 合计 22、TV-03 合并后端 27 个实际测试方法，以及 TV-02 Hoot 7/7。 | 迁移通用测试断言或以等价正式测试覆盖；不能把 TV 测试数字当作正式 CC 已通过。TV-03 Parser Hoot 仍需正式验证。 |

详细证据见 [TV-01 报告](../../tv/docs/tv01_technical_validation_report.md)、[TV-02 报告](../../tv/docs/tv02_technical_validation_report.md)、[TV-02 补充报告](../../tv/docs/tv02_supplementary_validation_report.md)、[TV-03 报告](../../tv/docs/tv03_technical_validation_report.md)、[TV-03 Method 映射](../../tv/docs/tv03_business_method_mapping.md) 与 [SRS 遗留项](../design/BeeSmart_PDA_Builder_SRS_v1.1.md#9-tv-成果限制及遗留验收项)。

### 2.2 环境和主数据

- 复用已迁移的非生产环境：PostgreSQL `127.0.0.1:5555`（角色 `odoo`）、数据库 `pda_tv01`、Odoo HTTP `http://127.0.0.1:8071`，以及 TV-01/02/03 已有主数据。执行前通过 `/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf`、服务进程和 ORM 核验目标。历史 TV 报告中的 `55432` 是迁移前源环境证据，不能用于当前 CC 连接。
- 不为 CC 新建数据库；不得擅自删除任何已有数据库，不得连接或改动生产数据库。所有数据查询、检查、准备、修改和清理仅通过 Odoo ORM（命令行使用 `odoo-bin shell -c "$HOME/Library/Application Support/Odoo/pda_tv01_5555.conf"`，目标库由受限配置明确指定）；禁止 `psql`、`psycopg2`、直接 PostgreSQL、`env.cr.execute()` 和只读 SQL。迁移期间经授权执行的官方备份/恢复流程及证据见迁移报告。
- 复用现有业务模块与主数据；未经针对具体数据和操作的授权，不新增、删除或修改主数据、测试用户权限及基础配置。若确需补充主数据，先写明对象、原因和影响并取得授权，再用幂等 ORM 流程执行；保留已有单据、Fact、用户和测试证据。
- 只更新当前已授权 CC 所需的正式 addon 及真实依赖；依据业务 addon manifest 和实际调用链确认依赖。不安装旧 PDA 应用或无关模块，不因 Builder Runtime 自身增加 `stock_barcode` 依赖。业务 addon 自身需要的依赖单独核实。
- Runtime/Core manifest 不依赖 `stock_barcode`。如果被选定的现有 WMS 业务 addon 自身声明该依赖，则按其业务依赖处理，不把它变成 Builder Runtime 的架构依赖。`wd_barcode_lite_core` 也不是 Builder 核心的强制依赖；仅在经核实的现有业务 Method/扫码服务调用链确实需要时由业务集成依赖。
- 使用现有测试账号和权限配置；测试凭证不提交到仓库、脚本或正式交付文档。新增/修改用户或权限须有具体授权。未经明确授权，不改 Docker/Compose、启动/数据库连接配置、端口，不重建或替换容器，不访问生产环境。涉及 Docker 时先遵守 `AGENTS.md` 和 `odoo-docker-dev` Skill。
- Codex 优先自主完成已授权的浏览器模拟和证据归档；实体 PDA、扫码枪、摄像头验证受 NFR-010 的设备输入约束。

## 3. 正式 Odoo addon 划分

采用三个产品 addon 边界。Runtime、Designer 和平台数据管理放在同一个核心产品 addon，避免为了逻辑分层再拆出多个必装 addon；通用 WMS 组件和具体业务集成保持可选依赖。

| 建议 addon | 职责 | 直接依赖建议 | 是否必装 |
|---|---|---|---|
| `pda_wms_builder` | Application/Menu/Page 配置、草稿与发布快照、引用校验、权限和审计；ORM Action/脚本资产目录及受控服务端 Executor；统一 JSON Schema；OWL Runtime、Designer、共享基础组件和通用 Registry 客户端。 | `base`, `web`；不得依赖 `stock`、`stock_barcode`、`wd_barcode_lite_core` 或客户业务模块。 | Builder 主 addon，必须。 |
| `pda_wms_builder_wms` | 可选 WMS 复合组件/插件，如 ProductTrackingInput、作业摘要、明细编辑、Plan/Fact 展示、来源/目标选择、托盘内容、WMS 标签 Parser；不实现库存 CRUD 或业务状态机。 | `pda_wms_builder`, `stock`。 | 仅在部署 WMS Application 时安装。 |
| `pda_wms_builder_worlddepot`（条件性） | 仅在现有 WorldDepot addon 无合适 Method 持有本次适配逻辑时，承载窄的 Builder/WMS 集成 Adapter 和注册定义。 | `pda_wms_builder_wms`、实际目标业务 addon（例如 `worlddepot`），以及由目标 manifest 明确要求的依赖。 | 条件性；若 Method 适合归属 WorldDepot，则直接在其业务模块扩展，避免重复 Adapter。 |

```mermaid
flowchart TD
  WEB[Odoo web / base] --> CORE[pda_wms_builder<br/>平台配置 + OWL Runtime + Designer]
  CORE --> WMS[pda_wms_builder_wms<br/>可选 WMS 组件]
  STOCK[stock] --> WMS
  WMS --> INT[pda_wms_builder_worlddepot<br/>按需适配]
  BIZ[WorldDepot 或其他真实业务 addon] --> INT
  WMS -.必要时由既有业务 Method 承接.-> BIZ
```

以上是物理发布建议，不要求把 Registry 中的每一种插件拆成独立 addon。若后续真实业务项目的依赖关系不同，可按业务模块责任增加集成 addon；不能为了“统一”复制业务逻辑或建立每个货主一个代码包。对现有业务 addon 的 ORM Method 可直接复用、完善或新增；Runtime 核心不变不限制对真实业务模块作必要修改。所有此类修改须通过目标业务模块的定向回归及事务验收。

TV-01/02/03 addon 用作源码与验证证据，正式运行时不依赖它们，不把 `pda_tv02.operation` / `pda_tv03.integration` 实验模型当作业务事实来源。扫描服务只有在模型、方法、返回契约、权限和业务语义均核实后才配置为 Action。

## 4. CC 顺序与完成规则

CC 顺序为：平台配置基础 → JSON/Runtime → Registry/组件 → ORM Action → Designer → JS/预览和调试 → PDA 入口与反馈 → 真实业务适配 → 最终集成 HVR。每个中间 CC 在自己的范围内运行自动化测试和 OWL/组件集成测试；中间 CC 不重复执行全套人工仓储 E2E。完整业务人工 HVR、跨模块回归及最终数据库核验集中在 CC-09。

每个 CC 都必须建立独立工作包，并形成独立 ATR 和 IHR；这些是 CC 关闭的必备交付物，不能以总计划或其他 CC 的报告替代。统一命名为：

- `BeeSmart_PDA_Builder_CC-NN_Work_Package_v1.0.md`
- `BeeSmart_PDA_Builder_CC-NN_ATR_v1.0.md`
- `BeeSmart_PDA_Builder_CC-NN_IHR_v1.0.md`

工作包先于实施建立。ATR 和 IHR 记录实际执行结果；未启动的 CC 不预填 PASS，也不伪造测试记录。每个 CC 的最低完成条件：

1. 该 CC 代码和配置具有针对性的自动化测试及与其改动相符的组件/服务集成测试；后端路径用 Odoo 测试，OWL/Registry/组件路径用 Hoot 或 OWL 集成测试。
2. 涉及 addon manifest、权限、数据迁移、JSON schema、发布/Action/Script 边界时，覆盖允许和拒绝路径，并在同一 `pda_tv01` 数据库完成目标 addon 安装/升级验证。
3. 不以源码检查、UI 单次显示或手工点击代替服务器事务及权限断言。未触及的整票真实业务流程留到 CC-09。
4. 回归结果、测试日志位置、相关截图（若有）和遗留项记录在 CC 交付记录；未通过项不得标记为完成。
5. 对已有 TV 功能，正式实现必须保留或替换为等价自动化覆盖；不因代码搬迁导致已验证的 Runtime 能力回退。

## 5. CC 实施计划

### CC-01 — 平台数据、安全和 Application 生命周期

| 项目 | 内容 |
|---|---|
| 目标 | 创建核心 addon `pda_wms_builder` 的模型、权限、服务端接口和管理基础；建立唯一草稿 JSON、不可变发布快照、实时授权和审计边界。 |
| 前置 | SRS/TDD/Technical Decision Log/Design Traceability 和本 Implementation Plan 均已冻结；检查现有 ACL、用户组及实验模型的可复用依据；通过现有 Odoo 服务和 ORM 核验 `pda_tv01`，不得直连 PostgreSQL。 |
| 范围 | Application/Version/Script/ORM Action 配置与审核元数据、Audit 模型；owner/project/warehouse/user 适用范围；草稿保存、复制、导入导出生命周期、发布/回滚原子切换；发布和引用解析的服务接口契约；引用索引存储/查询作为可重建缓存；App/Action 安全停用实时生效；单一 Builder Administrator 组及 Odoo 后台管理基础视图/API。Runtime Application 使用授权和业务 ORM 权限分开保留。草稿 JSON 在本 CC 作为不透明配置载荷持久化；CC-01 只校验 JSON 可序列化和 Application 级信封/版本约束，不定义 Page Definition 节点结构、组件 schema、绑定/事件语法，也不编写递归 JSON schema 校验器。 |
| 复用 | TV-01 Action Registry 的受控调用与权限测试思路；TV 数据结构仅用作迁移参考，不迁移实验作业模型。 |
| 交付物 | 核心 addon 初版；ACL/record rule；草稿/发布版本服务接口；发布验证委托接口（由 CC-02 的共享 JSON Validator 实现，不在此重复实现）；引用抽取委托接口（由 CC-02 协议解析器实现，CC-01 仅保存/查询派生索引）；模型和服务测试；升级脚本及权限矩阵；发布/回滚/索引重建测试记录；CC-01 独立 Work Package、ATR、IHR。 |
| 需求 | GEN-003；APP-001..012；SEC-001、SEC-005..007；NFR-004、NFR-005。 |
| 验收 | 草稿与已发布配置隔离；发布写入一个完整快照并原子更新当前版本指针；索引可从 JSON 重建且不决定权限；回滚只切换配置版本；当前用户授权或 active 状态撤销后旧会话也被拒；多 Application 配置互不覆盖；审计包含 actor、配置版本、动作和结果。 |
| 测试 | ORM model/service、ACL/record-rule、发布事务回滚、重复发布/复制、Application 级引用索引接口、草稿并发修订、旧版本权限撤销；发布校验使用可替换的 Validator contract stub 验证委托，不复制 CC-02 的 JSON 语法/语义测试；升级既有数据不删除或改写 TV 主数据。 |

### CC-02 — 统一 Page Definition 与通用 OWL Runtime

| 项目 | 内容 |
|---|---|
| 目标 | 将 TV-01 已验证 Runtime 移植到正式 core addon，并由本 CC 独占定义唯一 Page Definition JSON 协议、schema/引用语义和共享 Validator。 |
| 前置 | CC-01 的草稿/快照持久化、授权读取、发布事务及 Validator/Reference Extractor 委托接口可用；锁定兼容的 TV Runtime 基线文件和测试。 |
| 范围 | 定义 Page Definition 根结构、协议版本、节点/区域/组件实例、属性、绑定、事件、导航和引用语法；通用 `app/page/context/state/event/result` 变量域；动态组件解析、条件、顺序异步动作、错误和导航；页面加载/输入/点击/扫码/焦点事件；唯一 JSON Schema 与服务端权威 Validator/Reference Extractor，并供 CC-01 发布校验、CC-05 可视化/高级 JSON/导入、CC-06 预览及 Runtime 共用。CC-02 不重复建立 Application/Version/发布指针/审计/权限模型或引用索引存储。Runtime 保持业务无关。 |
| 复用 | TV-01 `runtime.js`、`components.js`、`actions.js`、`barcode_runtime_base.js`、服务端测试；TV-01 首次刷新缺陷的通用更新机制与对应回归。 |
| 交付物 | 唯一正式 JSON Schema/样例/兼容验证器；Runtime；组件/变量 binding API；发布验证与引用抽取实现；错误归一化；后端和 Hoot 测试；CC-02 独立 Work Package、ATR、IHR。 |
| 需求 | GEN-001、GEN-002、GEN-005；PAGE-001、PAGE-009、PAGE-010；RUN-001..008、RUN-010、RUN-011；NFR-003、NFR-006、NFR-007。 |
| 验收 | 相同 Page Definition 在存储、预览和运行中含义相同；未授权 App 或草稿不加载；属性变化可刷新 OWL 子组件；所有 ORM/导航入口由配置的已登记 Action 发起；Runtime 无 WMS/托盘/产品/库位硬编码；不提供离线写入。 |
| 测试 | 从 TV-01 冒烟用例迁移 JSON 渲染、动态 Registry、ORM 事件结果绑定、响应刷新、异常和访问拒绝测试；覆盖 schema/引用错误只实现一套测试源；CC-01 发布流程通过同一 Validator 集成调用；不同页面只替换 JSON 的组件集成测试。 |

### CC-03 — Component/Plugin Registry 与可复用 PDA/WMS 组件

| 项目 | 内容 |
|---|---|
| 目标 | 建立正式前后端 Registry 元数据契约，让标准扩展由独立 addon 注册并供 Runtime/Designer 读取；完善已验证基础组件与可复用 WMS 复合组件。 |
| 前置 | CC-02 的 JSON 节点、区域、绑定、事件 API 稳定。 |
| 范围 | Component/Plugin metadata：key、version、兼容性、属性 schema/default、约束、绑定、事件输入输出、区域/容器能力、文档；Page Header、Scan Input、Text/Number/Selection Input、Record Card List、Status Message、Action Button/Bar、Container/Section；Validator、Condition、Local Action、Barcode Parser、Merge/Compare Strategy；WMS 复合组件含 tracking、作业摘要、明细编辑、Plan/Fact、来源/目标、托盘内容。Registry 插件发现不更改 Runtime/Designer 核心。 |
| 复用 | TV-01 通用组件；TV-02 `wms_components.js`、`wms_plugins.js`、独立 extension 注册链与 Hoot 测试；TV-03 Parser 注册样例。 |
| 交付物 | 正式 Component/Plugin Registry；WMS 可选 addon 初版；元数据 schema 与扩展示例 addon；基础/复合组件和自动发现测试；CC-03 独立 Work Package、ATR、IHR。 |
| 需求 | GEN-004；COMP-001..008；PLUG-001..006。 |
| 验收 | 新增合法 addon 组件/插件能被发现、呈现元数据、校验及动态调用；缺失/不兼容插件发布 fail closed；新增插件无需修改 Runtime/Designer 核心；组件只处理呈现/交互，不接管业务库存事务。 |
| 测试 | 扩展 addon 注册/卸载和版本不兼容；属性/默认值/schema、Condition 组合和 Validator 行为；插件事件输出与 Runtime 联动；使用两个不同 JSON 页面调用同一复合组件。 |

### CC-04 — ORM Action 管理、参数编辑与受控 Executor

| 项目 | 内容 |
|---|---|
| 目标 | 完成管理员可维护的 ORM Action Definition 后台管理，并把 Designer 可选 Action 与通用服务端 Executor 连通。 |
| 前置 | CC-01 安全用户组/审计；CC-02 JSON Action 引用/结果绑定；CC-03 Plugin metadata 中 Action 契约。 |
| 范围 | Model、Method、调用方式、record IDs、args/kwargs、参数/返回 schema、Trusted Method 登记、active 状态、Action 测试、复制/停用、引用查询；Executor 校验当前 Application/Page 授权及引用、当前 ORM 用户和业务记录权限、参数/返回、事务及业务异常；不配置 Action 级用户组/公司权限。配置快照可固定 key/call contract，但每次请求重读 Application 使用权、业务 ORM 权限和 Action 安全停用状态。 |
| 复用 | TV-01 `action_registry.py` 与 executor 自动化测试；TV-03 `model.method` 真实入库 Action 映射作为 contract fixture。 |
| 交付物 | ORM Action 后台菜单/视图；受控执行 API；Designer metadata endpoint；错误/审计模型；权限、参数、结果和引用测试；CC-04 独立 Work Package、ATR、IHR。 |
| 需求 | ORM-001..008；SEC-002、SEC-003、SEC-008；NFR-007。 |
| 验收 | 配置新增 Action 不修改 Registry 源码；未注册、停用、越权、参数错误、无效 Record IDs 均由服务端拒绝；用户权限变化立即生效；页面 JSON 不得指定任意 Model/Method 或任意 RPC；继承 ORM ACL、record rule、业务约束和事务。 |
| 测试 | 只读/受控写入、未授权 Application 与业务 ACL/Record Rules 拒绝、Action 停用与旧 App snapshot、返回值映射、业务异常、事务回滚、无 sudo 默认、实际 Page 引用和日志脱敏。 |

### CC-05 — Application/Menu/Page Designer

| 项目 | 内容 |
|---|---|
| 目标 | 交付可视化 Builder，编辑与 Runtime 相同的 Page Definition JSON；提供 Application/Menu/Page 可视编辑和高级 JSON 模式。 |
| 前置 | CC-01 配置 CRUD/发布模型；CC-02 JSON contract 与 validator；CC-03 元数据目录；CC-04 Action schema 描述可用。 |
| 范围 | Application 配置界面、菜单分组排序和条件、页面列表、初始 Home/List/Operation/Form 模板；纵向 PDA 编辑画布、Header/滚动 Content/固定 Action Bar、结构树、组件插入/排序/复制/删除、元数据属性/事件面板、绑定选择；高级 JSON 编辑、导入导出；撤销/重做、草稿保存；提供预览启动器、模式入口和画布/样例数据展示。CC-05 不执行 UI-only/Mock/真实 Action，不实现运行期 JS 执行、脚本资产管理/审核或调试追踪；这些由 CC-06 实现。CC-05 只消费 CC-02 的同一 JSON/Validator 和 CC-03/04 的 metadata，不另建编辑 schema。 |
| 复用 | eh_board 仅参考 OWL Registry/属性编辑和 JSON 持久化思路，不复制 OPL-1 代码；Form Create/Epage/AMIS 仅参考交互和 schema 模式，不引入其 Runtime。 |
| 交付物 | Application/Menu/Page Builder 视图；组件库、树、属性/事件面板、流式画布；同协议 JSON 编辑器和校验结果；预览启动器/容器；Designer Hoot 集成测试；CC-05 独立 Work Package、ATR、IHR。 |
| 需求 | MENU-001..005；PAGE-002..008、PAGE-011..013；PAGE-001/009/010 与 CC-02 的协议共同验收。 |
| 验收 | 视觉编辑、JSON 编辑、导入、预览和发布均操作同一个定义并执行同一结构/引用校验；组件自动从 metadata 发现；无自由坐标；固定区域及横向/纵向/网格/必要嵌套配置可预览；版本操作不写入运行中的发布快照。 |
| 测试 | Designer 到 Runtime JSON contract test；插入排序复制撤销重做；必填/条件/绑定/Action 参数面板编辑；非法 JSON/引用拒绝；模板与页面跨 App 复制权限；预览入口与 CC-06 的三种执行模式集成。CC-05 单独不复刻预览执行器或 JS 测试台。 |

### CC-06 — JS Library、预览隔离、脚本调试和安全边界

| 项目 | 内容 |
|---|---|
| 目标 | 交付 Inline/Library JS 的管理与受控执行，并实现 CC-05 提供入口所调用的三种隔离预览和调试运行服务。 |
| 前置 | CC-01 Script Asset、审核与审计模型；CC-02 Runtime 事件/变量域；CC-04 Action 执行授权；CC-05 高级编辑器和调试 UI。 |
| 范围 | Script Library 资产管理、审核/发布/停用/版本、测试样例与结果；Inline JS 的专用编辑控件由本 CC 作为 CC-05 的 metadata editor extension 提供，保存仍写入同一 Page Definition JSON；有限 JSON 上下文、worker/CSP/超时/异常，不访问 ORM/DOM/宿主对象/未授权网络；变量/事件/Action 脱敏诊断与 JS 错误调试；UI-only/Mock/授权真实测试的执行隔离、标记及服务端门禁。CC-06 不实现画布、结构树、一般组件属性面板或第二种页面配置语言。 |
| 复用 | TV-02 `custom_js_sandbox.js`、自定义脚本和 Hoot 7 项安全边界/恢复测试；按 TDD 记录的受审可信脚本威胁模型实施，不扩大为不可信脚本托管。 |
| 交付物 | Script Library 管理、Inline 编辑器 extension、统一调用封装、预览模式执行端、调试面板、安全测试报告；CC-06 独立 Work Package、ATR、IHR。 |
| 需求 | JS-001..008；RUN-009、RUN-012；SEC-004、SEC-008；NFR-008（Should）。 |
| 验收 | 两种脚本调用统一权限、审核、超时和异常策略；JS 不能绕过 Action 服务；预览无法调用真实 Validate/写入；脚本失败不污染后续 Runtime；停用脚本或撤权立即阻断旧应用引用；NFR-008 按 Should 验收，不提升优先级。 |
| 测试 | 跨页面复用、参数/返回、纯转换、测试记录、异常恢复、无限循环超时、DOM/网络/ORM/宿主访问拒绝、预览模式写入阻断及测试环境标记；Designer 只负责启动/编辑，执行隔离与调试测试由本 CC 的服务验证；由 Codex 浏览器验证核心界面。 |

### CC-07 — PDA 入口、语言和操作反馈

| 项目 | 内容 |
|---|---|
| 目标 | 完成 PDA 面向操作员的应用入口和设备交互反馈，使不同用户只看到可用 App，扫码操作连续可用。 |
| 前置 | CC-03 基础组件/扫码焦点能力；CC-05 页面/菜单；CC-06 预览授权、调试和脱敏规则。 |
| 范围 | 依据当前用户权限列出 Applications；只有一个可访问 App 时直接进入；支持用户语言的菜单、标题、标签、按钮和提示翻译；按配置发出视觉/声音/振动反馈，处理浏览器/设备能力不支持；小屏流式布局、焦点与异常恢复。 |
| 复用 | TV-01/02 自动焦点和连续扫码能力作为基线；移动 WMS 参考截图作为外观和操作密度参考，不复制专用业务页面。 |
| 交付物 | PDA App chooser/直达逻辑、翻译维护与语言回退、反馈服务、窄屏响应式布局和浏览器组件测试；CC-07 独立 Work Package、ATR、IHR。 |
| 需求 | COMP-009；RUN-013；LOC-001；NFR-001、NFR-002；NFR-010（TBD）。 |
| 验收 | App 清单只来自当前授权范围；一项直达、多项可选、无授权拒绝；译文随用户语言显示并有默认语言回退；扫码成功/警告/错误呈现配置反馈；实体设备兼容不得在设备矩阵未定时宣称完成。 |
| 测试 | 多用户 App 列表/访问拒绝、语言切换、窄视口、焦点/连续扫码模拟、声音/振动 API 存在和缺失路径。Codex 完成浏览器模拟；设备现场测试留待 NFR-010 输入确定后。 |

### CC-08 — 真实业务 Method 集成与作业事务

| 项目 | 内容 |
|---|---|
| 目标 | 基于已安装真实 WMS addon 的业务模型实现正式入库、托盘绑定、非托盘操作和真实出库/多步节点的适配；补齐真实业务锁和服务器端事实保护。 |
| 前置 | CC-01..04 的受控执行、安全和事务接口；CC-03/07 的组件/输入；核验 WorldDepot/业务 addon 当前代码、manifest、ACL、模型字段、调用链、状态与真实测试订单。不得从实验模型推定生产接口。 |
| 范围 | 对每个作业写出 Plan/Fact/Compare/Validate/Cancel/Lock/Resume/识别 Method mapping；优先直接调用现有 ORM Method。缺失/不兼容 Method 时，必要逻辑放在真实业务所有模块或窄 Integration addon；按已核验的 WorldDepot 典型关系处理 `world.depot.inbound.order → stock.picking / stock.move.line`、托盘绑定、产品/LOT/SN/数量、异构比较、实时 CRUD、整票确认/取消；核实并实现真实出库和多步拣货/复核/离仓/发运业务节点；操作锁原子校验、刷新恢复、强制解锁、幂等和事务并发保护。 |
| 复用 | TV-03 `wms_integration.py` 和业务 Method 映射作为流程证据；TV-02 锁模型只参考并发用例，不能证明真实业务锁已通过。TV-03 Parser Hoot 未执行项纳入正式自动化测试。 |
| 交付物 | 每个目标业务 Method 的源码/权限映射；必要的现有业务 addon 变更或可选 Integration addon；配置 Action 和页面定义；事务/锁/Parser 自动化测试；差异和缺失接口清单；CC-08 独立 Work Package、ATR、IHR。 |
| 需求 | WMS-001..020；GEN-005、ORM-004..007；SEC-002/003；NFR-003、NFR-006、NFR-007。 |
| 验收 | 不使用模拟 Fact 冒充真实业务；真实出入库通过对应业务 Method，真实库存状态只在业务 Validate 后变化；重复 SN 拒绝、批量 SN 全成全败、Plan 外 SN 依 SRS 条件校验、dirty 输入挡对象切换；Fact 修改/删除和数量累加经 ORM；异常断开/刷新/退出/Validate/Cancel/管理员解锁按 TDD 锁策略处理；出库不得跳过业务独立确认节点。 |
| 测试 | 以事务测试覆盖成功/失败/回滚、库存/数量守恒、记录规则、幂等和竞态；对真实业务 Method 做接口契约/权限/状态测试；针对 parser 做 Hoot；本 CC 完成自动化及组件集成验证，不在此 CC 分散重复完整人工仓储旅程。 |

### CC-09 — 最终集成 CC 与完整 HVR

| 项目 | 内容 |
|---|---|
| 目标 | 在正式产品 addon 集合和既有测试环境完成全流程集成、AT-01 至 AT-14 HVR、技术验收、全量自动回归及 UAT 交接。此 CC 是完整业务人工技术验证的集中阶段；技术验收与真实业务用户 UAT 是两个独立结论。 |
| 前置 | CC-01..08 的功能冻结候选版本、各 CC ATR/IHR 及自动化/组件集成测试通过、真实业务 Method mapping 完整、测试主数据基线核验通过、现有授权 HVR 账号/权限可用。 |
| 范围 | 在 `pda_tv01` 的 Odoo `8071` 使用浏览器分别执行各端到端验收旅程；按业务单据/ORM 数据/库存结果检查，而非仅看页面；测试 Application 发布/回滚过程中活跃作业、当前权限实时撤销、真实出库节点、真实锁、用户选择、语言和反馈；执行完整 OWL/Odoo 自动回归；Codex 自主操作模拟扫码、保存截图、整理测试结果。 |
| 交付物 | 正式 addon install/upgrade 结果；AT-01..AT-14 完整 HVR 和截图（放在 `docs/hvr/`）；独立技术验收结论/报告；全量 Odoo/Hoot 自动化日志；测试前后 ORM/库存核对；缺陷修复及复测记录；需求验收追溯；UAT 交接包（业务旅程、测试账号角色、测试数据/记录、结果、已知限制和待办）。HVR、技术验收与 UAT 交接不得合并成业务 UAT 签署。 |
| 需求 | 横向验收全部 118 项；Must 114 项逐项出示证据；JS-008/NFR-008 按 Should 记录；NFR-009/NFR-010 保持 TBD，只有在量化基线和设备矩阵获得后才能作达标结论。 |
| 验收 | AT-01..AT-14 均有执行记录；Must 技术验收无未解释失败；未验证功能不得以源码审查/页面显示代替通过；至少对真实业务 Fact、状态、数量、库位、package、LOT/SN、锁 generation 和库存结果做 ORM 核对；Runtime 核心无场景专用分支；发布/回滚不破坏活跃作业及已确认 Fact。技术 PASS 仅表示技术需求/验收场景通过，不表示业务用户 UAT 已签署。UAT 由授权业务用户单独执行并记录 `PENDING` / `PASS` / `FAIL`，签署不由 Codex 或技术验收报告代替。 |
| 测试 | Codex 在浏览器完成真实 UI 操作和模拟扫码；所有数据库核验只经 Odoo ORM；多会话浏览器完成锁竞争/失效会话；完整回归自动化；HVR 证据可定位到测试账号角色、作业票/业务记录、结果和截图，不把凭证写入报告。另提供 UAT 场景/数据/限制交接包，业务用户签署单独跟踪。CC-09 独立 Work Package、ATR、IHR、HVR 及技术验收报告。 |

## 6. 冻结 SRS 需求覆盖矩阵

下表为每项需求的主要实施 CC；与其他 CC 的协同和最终 AT 复测见第 5、7 节。连续编号范围包含范围内每个编号。合计 118 项，与冻结 SRS 一致。

| 需求 ID | 优先级 | 主 CC | 主要完成证据 |
|---|---|---|---|
| GEN-001..002 | Must | CC-02 | Runtime 通用性、同一 JSON 渲染测试。 |
| GEN-003 | Must | CC-01 | JSON 引用模型、引用检查与重建测试。 |
| GEN-004 | Must | CC-03 | 独立 addon 插件发现和不改核心验证。 |
| GEN-005 | Must | CC-04 | 所有写入/确认只经受控 ORM Method。 |
| APP-001..012 | Must | CC-01 | Application CRUD/复制/发布/回滚/授权/审计和活跃作业保护。 |
| MENU-001..005 | Must | CC-05 | Menu Builder 配置及越权导航拒绝。 |
| PAGE-001、PAGE-009、PAGE-010 | Must | CC-02 | 单 JSON 协议、schema、节点/绑定/事件验证。 |
| PAGE-002..008、PAGE-011..013 | Must | CC-05 | Designer、画布/树/面板、流式布局、高级 JSON、undo/redo/复制/兼容校验。 |
| COMP-001..008 | Must | CC-03 | Component/Plugin metadata、基础/WMS 复合组件、扫码/焦点集成测试。 |
| COMP-009 | Must | CC-07 | 声音/振动/视觉反馈及降级测试。 |
| PLUG-001..006 | Must | CC-03 | Registry、Condition/Validator/Parser/Merge/Compare 插件测试。 |
| JS-001..007 | Must | CC-06 | Inline/Library 共用审核与执行边界、版本和安全测试。 |
| JS-008 | Should | CC-06 | 测试样例/结果留存；按 Should 报告，不升为 Must。 |
| ORM-001..008 | Must | CC-04 | Action 后台管理、参数映射、实时授权、引用和受控调用测试。 |
| RUN-001..008、RUN-010..011 | Must | CC-02 | Runtime 加载/变量/事件/作用域/条件/扫码/状态边界/离线拒绝测试。 |
| RUN-009、RUN-012 | Must | CC-06 | UI-only、模拟、授权真实测试隔离；调试信息权限/脱敏。 |
| RUN-013 | Must | CC-07 | 一个授权 App 直达、多 App 选择及越权拒绝。 |
| WMS-001..020 | Must | CC-08 | 实际 WMS Method、Plan/Fact、出库多节点、锁/恢复/并发 HVR。 |
| SEC-001、SEC-005..007 | Must | CC-01 | 角色/发布快照/软件版本隔离/审计/许可证检查。 |
| SEC-002..003 | Must | CC-04 | 服务端当前用户与业务权限、Action allowlist 测试。 |
| SEC-004、SEC-008 | Must | CC-06 | 可信脚本审核、限制上下文、异常脱敏和拒绝测试。 |
| NFR-001..002 | Must | CC-07 | 小屏布局和连续扫码焦点浏览器测试。 |
| NFR-003、NFR-006 | Must | CC-08 | 事务、故障恢复和已保存 Fact 恢复验证。 |
| NFR-004..005 | Must | CC-01 | 升级兼容/配置审计/发布操作审计。 |
| NFR-007 | Must | CC-04 | 授权范围外数据不出现在前端的权限测试。 |
| NFR-008 | Should | CC-06 | 可重复的模拟结果/参数测试，保持 Should。 |
| NFR-009 | TBD | CC-09 | 取得响应/并发量化目标后再运行测量；未获输入时保持 TBD。 |
| NFR-010 | TBD | CC-09 | 取得 PDA/OS/浏览器/扫码设备矩阵后进行实体设备验证；未获输入时保持 TBD。 |
| LOC-001 | Must | CC-07 | 文案翻译维护、语言切换及默认译文回退。 |

**计数检查：** 114 Must、2 Should（JS-008、NFR-008）、2 TBD（NFR-009、NFR-010）。不把两个 Should 升为 Must，也不把两个 TBD 写成已验收或阻断所有其他开发的前置。

## 7. AT-01 至 AT-14 与最终 HVR 安排

各 AT 可由前序 CC 的自动化和组件集成测试逐步覆盖，但完整人工业务旅程集中在 CC-09。Codex 尽量自主完成 Odoo 浏览器操作、模拟扫码、ORM 核验和截图；需要物理设备的项在测试输入确定后再由具备设备的验证者协助。

| AT | 最终 HVR 内容 | 主要前置 CC | CC-09 证据 |
|---|---|---|---|
| AT-01 | 两货主 Application 隔离、模板复制、独立发布/回滚、草稿与已发布隔离、代码版本不回滚。 | CC-01、05 | 管理端和 PDA 浏览器记录、版本/引用/权限 ORM 核验、活跃作业发布期间继续/恢复。 |
| AT-02 | 可视 Designer、高级 JSON、预览共享定义与校验；纯 UI 和模拟不写业务。 | CC-02、05、06 | 同一页面双编辑入口结果对照、错误 JSON/引用拒绝和写入拦截截图。 |
| AT-03 | 独立 addon 的标准/复合组件、Parser、策略和自定义 editor 自动发现配置。 | CC-03、05 | 通过真实 Registry 描述面板配置并在 Runtime 页面调用；无需改核心。 |
| AT-04 | 后台新建/复制/测试/停用 ORM Action、配置参数与返回、引用关系和权限拒绝。 | CC-04、05 | 后台配置、浏览器动作结果及未注册/停用/撤权/非法参数拒绝记录。 |
| AT-05 | 托盘作业对象层级切换/重入、追踪、累加、防重、Fact 修改删除、差异及最终确认。 | CC-03、04、08 | 真业务单据浏览器完整操作，ORM 核对 package、move line、LOT/SN、数量和状态。 |
| AT-06 | 非托盘作业，无 package 依赖，验证产品/LOT/SN/数量与事实恢复。 | CC-03、08 | 无托盘业务记录的 PDA 作业及 ORM 核对。 |
| AT-07 | 分离/复合标签、多 SN；存在重复/非法 SN 时整批拒绝。 | CC-03、06、08 | Parser UI 输入、Hoot 和事务后查询，确认无部分写入。 |
| AT-08 | 真实入库，Plan/Fact 可异构，Validate 后核对真实库存影响。 | CC-04、08 | 订单、picking、move line、状态、数量、LOT/SN、库存查询。 |
| AT-09 | 真实出库及每个独立仓储确认节点，不能由 UI 导航跳过。 | CC-08 | 用真实出库单执行所有实际业务节点，并核验各状态与对应 stock 数据；调用链缺口先补业务 Method。 |
| AT-10 | 双用户锁、正常退出、异常退出/刷新恢复、管理员解锁和旧 token 拒绝；发布期间保护事实。 | CC-01、04、08 | 独立浏览器会话操作和 ORM lock/session generation/Fact 对照。 |
| AT-11 | Inline/Library JS 参数返回、复用、异常、超时和宿主/网络访问限制。 | CC-06 | 浏览器脚本管理与作业结果，加自动化沙箱边界和错误恢复报告。 |
| AT-12 | UI-only、模拟、授权测试环境的隔离。 | CC-06 | 三模式实际触发写入尝试及服务器拒绝/授权成功记录。 |
| AT-13 | Application 选择及授权调试变量、事件、Action 和 JS 错误。 | CC-06、07 | 多用户授权差异、调试面板可见字段/脱敏与禁止越权操作截图。 |
| AT-14 | 多语言和声音/振动/视觉反馈，设备能力降级。 | CC-07 | 浏览器语言切换及 API mock/实际反馈记录；实体设备部分按 NFR-010 确认的矩阵验收。 |

## 8. 测试环境、数据与证据治理

1. **单一非生产环境。** CC-01..09 复用现有 `pda_tv01`、Odoo `8071`、PostgreSQL `5555` 和现存测试主数据；仅在具体 CC 已授权的范围内升级模块或重启服务，不创建同名或新数据库。生产环境永不用于开发测试。
2. **连接前核验。** 通过 `/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf`、当前 Odoo 进程和服务信息确认目标为 PostgreSQL `5555` 上的 `pda_tv01` / HTTP `8071`，并通过 Odoo ORM 核验已安装模块及数据基线；不得把 PostgreSQL host/port 填入直连工具，不得运行 SQL。环境不符时停止，不创建替代数据库。
3. **主数据幂等。** 默认只读复用既有主数据；未获针对具体主数据/操作的授权，不创建、删除、覆盖或修改记录、用户权限或基础配置。取得授权后通过 Odoo ORM 和幂等脚本准备限定的测试数据；初始化脚本不写临时密码，清理只限本轮明确创建且已核验归属的数据。
4. **依赖审查。** 每个正式 addon 的 manifest 和被调用业务 addon 的依赖链经源码核实。只安装本 CC manifest 直接/传递声明的真实必需依赖；不安装旧 PDA addon，不给 Runtime 增加 `stock_barcode` 依赖，不按猜测扩大依赖。
5. **自动化分层。** Python/Odoo 测试覆盖 ACL、Method、事务、业务状态、错误和并发；OWL/Hoot 覆盖 schema/Registry、动态渲染、组件事件、Action 参数和结果绑定、预览隔离、脚本及反馈；浏览器人工操作覆盖正式 HVR 的完整用户旅程。所有层在最终 CC 汇总回归。
6. **截图和日志。** CC 级测试证据留在相应实施记录；AT-01..14 最终截图、执行步骤、测试角色、作业单据与 ORM 查询结果归档在 `docs/hvr/`。报告不写密码、token 或其他 secret；敏感参数在日志中脱敏。

## 9. 项目级完成准则和未决输入

本 Implementation Plan 是实施基线，不表示产品实现已开始或已完成。CC-09 的技术验收与业务用户 UAT 分开管理；技术工作完成后交付 UAT 包，由业务用户独立执行、签署并记录结果。正式技术实现结束时应同时满足：

- 所有 114 Must 需求均有可重复测试证据和正式验收结果；118 项 ID 全部有明确主 CC 和验收位置。
- AT-01..AT-14 均形成 HVR 条目；关键业务动作由真实业务 ORM Method 执行并有服务器/ORM 事实核对。
- 最终完整自动化回归通过，所有中间 CC 的组件集成结果可追溯；没有以 TV 模拟模型替代真实仓储事实。
- 所有安全、实时授权、作业锁、并发、发布隔离、Action 管理、扩展发现、预览隔离和许可证限制均通过规定场景。
- JS-008、NFR-008 作为 Should 报告结果，不改变冻结优先级。NFR-009/010 按冻结 SRS 保持 TBD；只有量化响应/并发基线和设备矩阵由产品/业务确认后才能追加量测和实体设备结论，未确认时不得虚报通过。
- 如真实业务 Method 缺失，先在现有业务 addon 或必要的 Integration addon 中按业务所有权实现窄方法；保留 ORM 权限、状态、事务和库存约束。不修改 Runtime 来编码业务分支。
- 技术 PASS 不等于 UAT PASS。UAT 状态须由授权业务用户基于交接包独立确认；业务用户尚未签署时标记 `PENDING`，不得在技术验收或 HVR 中宣称 UAT 完成。

**基线状态：** Implementation Plan v1.0 已批准并冻结；三个 addon 边界、CC-01 至 CC-09 顺序、118 项需求分配及 AT-01..AT-14 验收位置保持不变。CC-01 至 CC-05 均已按授权关闭，状态为 CLOSED — PASS，实施和测试证据见各自 ATR/IHR。CC-03 的 `ProductQuantityInput` 补充交付记录在其 Work Package addendum 与关闭报告中。CC-05 的 Workspace、Application Designer、Page Designer 产品形态已冻结。CC-06 Work Package v1.0 正在提交评审，未授权实施。
