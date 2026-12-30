# BeeSmart PDA Builder CC-01 Work Package v1.0

| 属性 | 内容 |
|---|---|
| 状态 | Closed — PASS（2026-12-30，经用户授权关闭） |
| 基线 | [Approved Implementation Plan v1.0](BeeSmart_PDA_Builder_Implementation_Plan_v1.0.md)、冻结 SRS v1.1、冻结 TDD v1.1 |
| 目标 addon | `pda_wms_builder` |
| 计划需求 | GEN-003；APP-001..012；SEC-001、SEC-005..007；NFR-004、NFR-005 |
| 关联验收 | AT-01 的 Application/版本基础、AT-10 的授权/审计基础 |
| 当前阶段结论 | CC-01、CC-02 已关闭；CC-03 Work Package v1.0 已提交评审，尚未授权实施 |

## 1. 工作目标

在 Odoo 核心 addon `pda_wms_builder` 中建立 Application 配置、授权与配置版本生命周期的服务端基础。Application 草稿配置只保留一个规范 JSON 来源；发布生成不可变整应用配置快照；授权在每次请求时按当前状态检查。CC-01 定义存储/发布/权限/引用委托的契约，不定义页面 JSON 的内部语法。

## 2. 前置与授权边界

- SRS v1.1、TDD v1.1、Technical Decision Log v1.1、Design Traceability v1.1 和 Implementation Plan v1.0 均为已冻结/批准基线；本工作包不得改写这些基线。
- Implementation Plan 和本工作包均已批准；当前任务明确授权启动 CC-01，实施严格限定在本工作包内，不进入 CC-02 或后续 CC。
- 当前测试环境为本机 PostgreSQL `127.0.0.1:5555`（角色 `odoo`）、数据库 `pda_tv01`、Odoo HTTP `http://127.0.0.1:8071`。使用仓库外受限配置 `/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf`，并通过 Odoo 服务进程及 ORM 核验目标。历史 TV 证据中的 `55432` 是迁移前源环境，不用于当前 CC。
- 所有数据检查/准备/修改/清理仅通过 Odoo ORM。禁止 `psql`、`psycopg2`、SQL、直接 PostgreSQL 和 `env.cr.execute()`，包括只读操作。Odoo shell 使用明确目标数据库；不得新建数据库或擅自删除已有数据库。
- 复用现有主数据、用户和权限。未经具体授权不修改基础数据、用户或权限；若执行中确需补充，应先说明对象、用途和影响并取得授权。测试密码不得进入代码、报告或版本库。
- 自动化/组件集成测试可在 Odoo 测试事务中经 ORM 构造必要的临时测试用户、权限和配置数据；测试必须回滚，不能永久更改现有主数据、测试用户、用户组或基础权限配置。不得用测试事务豁免正式访问控制。
- 经用户明确授权，测试环境已按 Odoo 官方流程迁移并将 8071 切换到 PostgreSQL 5555；实施证据见 [迁移报告](BeeSmart_PDA_Builder_Test_Environment_Migration_Report_v1.0.md)。此授权不涵盖后续端口、连接配置或容器变更；今后若需调整仍须单独授权。不访问生产环境，不安装旧 PDA 模块或当前 CC 无关模块。

## 3. CC-01 与 CC-02 的配置契约边界

### CC-01 负责

- Application 记录、归属/适用范围、启用状态、当前草稿修订号及当前发布版本指针。
- `draft_definition_json` 作为**不透明配置载荷**的单一草稿来源；本 CC 只检查可序列化类型和 Application 级信封/版本字段。
- 发布版本中的完整不可变配置快照、原子发布/回滚状态变化和相关审计。发布/回滚不复制 Menu/Page 子表，不回滚 addon 软件代码。
- 当前 App/用户/作用范围授权、服务端管理权限、发布审计和安全停用接口。草稿或快照中的配置不能缓存/冻结安全授权。
- 发布操作调用共享 JSON Validator 的委托接口；引用索引有存储/查询接口、来源修订号和可重建标记，但由协议解析层提供引用集合。
- Validator Stub 只允许由自动化测试/组件集成测试注入。正式发布必须调用真实、受信的共享 JSON Validator 和 Reference Extractor；其缺失、异常或拒绝时必须 fail closed，不得有 production context、管理员开关或应用配置可以绕过校验。

### CC-02 负责

- 唯一 Page Definition JSON 的根结构、协议版本、页面/菜单节点结构、组件实例、绑定、事件、导航、插件/Action 引用语法和字段约束。
- 唯一结构/语义 Validator 与 Reference Extractor。Designer、JSON 编辑、导入、发布和 Runtime 都调用同一实现。
- 将 CC-01 暴露的 Validator/Reference Extractor 接口接上正式实现。CC-01 的测试可用 contract stub 验证发布委托与事务，不得另写一份页面 schema、引用语法解析或 Runtime JSON 校验器。
- Stub 由测试专用依赖注入限定，仅用于验证 CC-01 的委托、失败回滚和事务；它不是有效配置校验器，禁止注册到正式服务、生产部署或被正式发布流程调用。

### 明确不做

CC-01 不定义组件属性 schema、不校验事件/变量绑定、不解析页面树、不构建 Runtime 或 Designer。CC-02 不重复定义 Application/Version 数据模型、发布状态机、权限/审计存储或引用索引数据库表。CC-01 对发布/回滚的校验结果依赖 CC-02 的共享 Validator，不接受不一致的第二套规则。

## 4. 范围与实施任务

1. **现状检查。** 阅读核心模块、TV Registry/Executor、ACL 和数据模型源码；确认当前没有可复用的正式 Application 配置模型，记录 TV 实验模型的边界及任何既有配置迁移需求。只做 Odoo ORM 检查，不直连数据库。
2. **核心模型。** 实现 Application、不可变 Application Version、Script/ORM Action 元数据占位模型（仅 CC-01 需要的配置和授权字段）、Audit Event，以及可选 Derived Reference Index 的服务端基础。禁止建立通用 Fact 模型。
3. **配置生命周期。** 实现草稿写入/修订号、复制/停用、版本快照、发布和回滚事务；用约束保护已发布快照不可变。引用索引从草稿或快照派生、允许重建，不成为发布或授权事实来源。
4. **发布委托。** 发布前调用共享 Validator contract 并接收引用提取结果；CC-01 只负责授权、事务、快照和审计。Validator 失败时不切换 published pointer，不留下部分发布状态。
5. **访问与实时授权。** 定义 Application 适用范围和服务端访问检查；所有读取、复制、发布、回滚、停用等入口使用当前用户上下文。旧 App 快照不能绕过用户权限、App 停用或安全策略变更。
6. **管理基础。** 提供 Application/Version/配置引用/审计的必要 Odoo 管理视图和受权操作入口；这里只建立 Action/Script Definition 的平台存储及访问模型，不在 CC-01 实现 CC-04 的完整 Action Editor/Executor，也不实现 CC-06 的脚本编辑/运行界面。
7. **文档与证据。** 实施结束后提交独立 ATR 和 IHR，记录确切模块版本、ORM 测试、升级结果、改动和未覆盖项；链接本工作包。测试未执行时说明原因，不得标 PASS。

## 5. 交付物

- `pda_wms_builder` 核心 addon 的 Application、Version、基础访问控制、发布委托、引用索引存储接口及审计能力。
- 模型/服务/安全测试和必要的模块升级支持；复用的 TV 行为有正式回归覆盖。
- 发布验证和引用提取的明确 contract，供 CC-02 实现并由 CC-05/06 使用同一验证服务。
- 实施关闭时形成：
  - `BeeSmart_PDA_Builder_CC-01_ATR_v1.0.md`
  - `BeeSmart_PDA_Builder_CC-01_IHR_v1.0.md`

本次实际交付记录：[CC-01 ATR v1.0](BeeSmart_PDA_Builder_CC-01_ATR_v1.0.md) 和 [CC-01 IHR v1.0](BeeSmart_PDA_Builder_CC-01_IHR_v1.0.md)。

本 Work Package、实际 ATR 和 IHR 已独立归档；最终实测结论及限制以 [ATR](BeeSmart_PDA_Builder_CC-01_ATR_v1.0.md) 和 [IHR](BeeSmart_PDA_Builder_CC-01_IHR_v1.0.md) 为准。

## 6. 验收准则

- Application 草稿只有一个规范配置来源；发布时生成一个完整、不可变的版本快照并原子更新指针。
- 发布/回滚不会复制出第二套 Menu/Page 持久层；引用索引可以从当前 JSON 快照重建，索引不可用时不产生越权或错误发布。
- 草稿和已发布版本互相隔离；配置回滚只改变配置版本，不变更 OWL/Plugin/Python addon 软件版本。
- App、用户和业务适用范围在服务端按当前权限检查；停用、撤权和安全策略变更对旧会话/旧配置立即生效。
- 发布失败回滚所有快照/版本指针/审计事务写入；成功发布保留可查审计。
- CC-01 只调用共享 Validator/Reference Extractor 契约，没有自行实现 Page Definition schema、组件/事件/绑定解析或另一套检查逻辑。
- 不修改 TV 实验 Fact、订单、产品、LOT/SN、仓库、货位、托盘、测试用户和基础权限来通过测试；未经授权不新增测试主数据。
- Odoo 后端自动化测试和与配置生命周期相关的服务集成测试通过；AT-01、AT-10 的 CC-01 基础证据可复现。未完成项在 ATR 标为 `INCOMPLETE` 或 `BLOCKED`。
- Work Package、ATR、IHR 均独立存在并相互链接；在 ATR/IHR 完成前不得关闭 CC-01。

## 7. 测试设计与执行记录

下表为批准的测试设计；实际运行命令、结果、失败重跑、浏览器冒烟边界及最终 ORM 核对见独立 [ATR](BeeSmart_PDA_Builder_CC-01_ATR_v1.0.md) 和 [IHR](BeeSmart_PDA_Builder_CC-01_IHR_v1.0.md)。

| 测试组 | 计划验证 |
|---|---|
| 模型与权限 | 授权/未授权用户的 Application 创建、读取、复制、停用；适用范围限制；服务端拒绝客户端伪造的 App/版本。 |
| 草稿与快照 | 保存草稿、连续修订、发布、重发、回滚；快照不可修改；Application 间隔离；代码版本不随配置回滚。 |
| 发布事务 | Validator stub 拒绝、Method 异常、索引写入失败时无部分发布；成功时只更新一次发布指针并写审计。 |
| Validator/索引契约 | CC-01 正确调用委托接口并保存源修订和引用列表；无重复的 schema/parser；失效索引可从委托结果重建。 |
| 实时授权 | 用户权限撤销、Application 停用/范围收紧、Action 安全停用接口变化时，旧快照调用不继续沿用旧授权。 |
| 版本/审计 | 回滚恢复历史 JSON；审核/发布/回滚记录版本、操作者、结果和时间；敏感值脱敏。 |
| 安装升级 | 仅通过已核验的 Odoo 配置将授权的目标 addon 更新到既有 `pda_tv01`；验证升级不覆盖或清理现存主数据。 |

测试命令和日志路径由 ATR 记录。数据库查询仅由 Odoo ORM 执行，禁止 SQL/直连 PostgreSQL。

## 8. 依赖和风险

- **先决契约风险：** CC-02 尚未实现时，CC-01 仅按双方冻结的接口 contract 和测试 stub 构建调用方；如果 contract 尚未评审，暂停相关联调，不自建临时 JSON schema。
- **发布/实时权限边界：** 发布快照不能封存 ORM Action 授权。Action 当前状态及当前用户、记录权限由请求时执行的授权服务检查；完整 Action Definition 和 Executor 交付由 CC-04 负责。
- **主数据与测试权限：** 环境已有记录不代表可修改。任何额外主数据/用户授权需具体批准；不通过新建数据库、直接 SQL 或提高权限来绕过测试问题。
- **实施方式：** 当前正式 addon 名称沿用批准计划；不依赖 TV addon，不直接复制 eh_board OPL-1 代码，不在 Runtime 加 `stock_barcode` 依赖。

## 9. 工作包状态

`CLOSED — PASS (2026-12-30)`。用户已明确授权关闭 CC-01。Implementation、范围内测试结果和残余边界分别记录在独立 ATR/IHR；临时浏览器用户及联系人已清理，目标主数据基线保留。CC-02 仅起草契约，未实施。
