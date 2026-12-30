# BeeSmart PDA Builder CC-02 契约 v1.1

| 属性 | 内容 |
|---|---|
| 状态 | **Approved / Baseline — 已冻结；不构成 CC-02 实施授权** |
| 日期 | 2026-12-30 |
| 基线 | 冻结 SRS v1.1、TDD v1.1、Implementation Plan v1.0、已关闭 CC-01 |
| 前版 | [CC-02 契约 v1.0](BeeSmart_PDA_Builder_CC-02_Contract_v1.0.md)，保留为原评审稿 |
| 上游 | [CC-01 Work Package](BeeSmart_PDA_Builder_CC-01_Work_Package_v1.0.md)、[ATR](BeeSmart_PDA_Builder_CC-01_ATR_v1.0.md)、[IHR](BeeSmart_PDA_Builder_CC-01_IHR_v1.0.md) |
| 范围 | Application/Page JSON 关系、共享 Validator/Reference Extractor、最小 Component Resolver、通用 OWL Runtime、事件队列和加载边界 |

## 1. 目的与基线

本契约固定 CC-02 与 CC-01、CC-03/04/05/06 的数据及接口边界。Designer、JSON 编辑、预览、发布和 PDA Runtime 共享唯一 Application Definition JSON 与 Page Definition 结构，不建立另一套页面配置语言。

CC-01 已提供 Application 草稿/发布快照、权限/审计、派生 Reference Index，以及抽象模型 `pda.wms.builder.definition.validator`。CC-02 实现并接通此 Validator 契约，不重建 Application/Version/Reference Index 模型。CC-01 的 `_validate_definition()` 已要求有效响应包含 `valid=true`、非空 `protocol_version`、`references` 数组，以及每条引用的 `kind`/`key`。

遵循冻结原则：Runtime 业务无关；业务写入由后续受控 ORM Action/业务 Method 完成；不引入任意 RPC、任意 JavaScript 执行、WMS 对象分支、AMIS/Vue/React Runtime、离线写入或第二套配置协议。

## 2. Application Definition 与 Page Definition

### 2.1 包含关系

- CC-01 `draft_definition_json` 与发布快照 `published_config_json` 保存**一份完整 Application Definition JSON**。每个 Application 只有该 JSON 草稿来源和整应用不可变发布快照；不建立 Menu/Page 配置表。
- Application Definition 根包含 `protocolVersion`、Application 菜单定义和 `pages` 数组。**Page Definition 是 `pages[]` 的一个子对象**，包含单页结构、变量、事件、导航与显式引用。页面编辑器读取并更新这个子对象，但保存仍写回同一个 Application Definition JSON。
- TDD §5.1 的单页示例表示 Page Definition 的页面内容；在持久化 Application Definition 中，它位于 `pages[]`，协议版本由 Application 根统一声明，不再为页面复制一份协议根。
- Application 记录的 stable key、名称、货主/公司和授权范围仍由 CC-01 ORM 记录负责，不重复复制到 JSON 中制造身份冲突。

### 2.2 Application Definition 结构

```json
{
  "protocolVersion": "1.0",
  "menus": [
    {
      "key": "home",
      "title": {"en_US": "Home"},
      "sequence": 10,
      "parentKey": null,
      "targetPageKey": "home_page"
    }
  ],
  "pages": [
    {
      "page": {
        "key": "home_page",
        "title": {"en_US": "Home"},
        "template": "home",
        "regions": {"header": [], "content": [], "actionBar": []}
      },
      "variables": {"initial": {"state": {}}},
      "events": {},
      "navigation": {},
      "references": {"components": [], "plugins": [], "actions": [], "scripts": []}
    }
  ]
}
```

`menus` 使用稳定 key、可翻译标题、排序、父菜单 key 和目标 Page key；是否可发布、可见条件及菜单层级都必须由整 Application 校验。`pages` 允许顺序化 JSON 数组；`page.key` 在 Application 内唯一。菜单必须引用存在的 Page，`parentKey` 必须引用存在的菜单；菜单父级关系不得有断环。

Page Definition 子对象包含 `page`、`variables`、`events`、`navigation`、`references`。`regions` 只使用受限流式布局区域：固定头部、内容区、固定操作栏；容器方向、网格和嵌套约束由组件元数据表达，不支持绝对坐标。Home/List/Operation/Form 仅为可编辑模板 key。

### 2.3 校验边界

| 校验层 | 输入与检查内容 | 单独校验的边界 |
|---|---|---|
| Page Definition 校验 | 单页 `page` 基本字段、区域/节点树、页内唯一 node id、属性/绑定/事件、局部导航语法、该页组件/插件/Action/Script 引用 | 若没有整 Application 上下文，只报告页内问题；不得据此宣称跨页面导航及菜单引用有效 |
| Application Definition 校验 | 根协议、菜单树与 key 唯一性、页面集合及 `page.key` 唯一性、所有 Page Definition、跨页面导航目标、菜单到页面目标、各页引用汇总及版本兼容 | 发布/导入必须执行完整校验；任何子页错误或跨页引用错误阻止整应用通过 |
| 编辑期校验 | 修改中的单页连同当前 draft Application 上下文 | 返回页内问题及跨页面影响；不持久化，不创建快照或索引 |
| 发布期校验 | CC-01 当前完整 draft Application Definition | 服务端权威校验；通过后 CC-01 在同一事务保存快照、切换指针、更新派生索引和审计 |

`validate_page` 不能替代 `validate_application`。页面编辑期间暂时缺页或未完成引用可作为 draft 诊断；发布验证使用严格模式，所有菜单目标、页面 key、跨页导航和依赖必须完整有效。循环导航是合法的用户导航；菜单 parent 树循环无效。

## 3. Page Definition 节点、绑定与引用

### 3.1 组件节点

组件节点包含稳定 `id`、稳定 `type`、`componentVersion`、`props`、`bindings`、`events` 和可选 `children`。`id` 在单个页面内唯一。组件复制生成新的节点 ID；删除节点移除该子树及相应显式引用。未知组件、组件版本不兼容、未声明属性、非法区域和不支持的子节点均在发布前拒绝。

结构/语义 Validator 对 Application 根、菜单、Page Definition、组件、事件步骤、绑定路径、导航和引用进行递归校验。结构错误按完整 Application JSON 路径报告，例如 `$.pages[1].page.regions.content[0].props.value`。

### 3.2 Runtime 变量和绑定

| 根 | 读取 | 写入 |
|---|---|---|
| `app` | 当前已授权 Application 摘要 | 只读 |
| `page` | 当前 page key、标题和页面配置 | 只读 |
| `context` | 服务端提供的有限运行上下文 | 只读 |
| `state` | 当前页面显示状态、输入和交互数据 | 仅允许 Schema/组件声明的路径 |
| `event` | 当前队列事件的隔离 payload | 只读；每个事件重新建立 |
| `result` | 当前事件内动作的结构化返回值 | 仅 Runtime 受控赋值；新事件开始时清理 |

允许固定 JSON 值和受限 `$bind`、`$event`、`$result`、`$condition` 引用。禁止任意表达式、`eval`/`new Function`、对象反射及写入 `app/page/context/event`。`state` 不是已确认业务 Fact；确认事实必须从服务端 ORM Action 结果重新绑定或刷新。

### 3.3 引用与派生索引

每页 `references` 显式分类为 `components`、`plugins`、`actions`、`scripts`。Validator 必须从配置树独立提取实际引用并比对声明列表，不能信任客户端传入的目录或引用结果。返回 CC-01 的引用数组时将所有页面引用汇总成单数 kind：`component`、`plugin`、`action`、`script`，每条包含 `key`、可选 `revision` 及指向 Application JSON 的 JSONPath 风格 `path`。

CC-01 通过 `_replace_for_source(...)` 保存聚合引用索引。该索引是可重建查询数据，不是 JSON 真相、授权信息或可执行权限。校验、索引或快照阶段异常必须回滚整个发布事务；CC-01 已有索引失败回滚测试是此接口的回归门槛。

## 4. Validator / Reference Extractor 接口

### 4.1 服务端入口

CC-02 在 `pda.wms.builder.definition.validator` 上实现：

```python
validate_for_publish(application, application_definition) -> dict
validate_for_import(application, application_definition) -> dict
validate_application(application, application_definition, mode='draft'|'publish') -> dict
validate_page(application, page_definition, application_definition=None, mode='draft') -> dict
validate_for_editor(application, application_definition, page_key=None) -> dict
```

前两个方法是 CC-01 已建立的接口且输入为**完整 Application Definition**。其余是同一 Parser/Schema/Reference Extractor 的纯校验入口，不创建另一套校验规则。`validate_page` 的页面编辑诊断应提供当前 Application draft 上下文，以执行跨页检查。所有方法无写入副作用，不创建版本、引用索引或审计，不调用 WMS 业务 Method、不执行 JavaScript。

### 4.2 响应形状

有效 Application Definition 返回至少：

```json
{
  "valid": true,
  "protocol_version": "1.0",
  "dependencies": {"components": [], "plugins": [], "actions": [], "scripts": []},
  "references": [
    {"kind": "component", "key": "PageHeader", "revision": "1.0", "path": "$.pages[0].page.regions.header[0]"}
  ],
  "issues": [],
  "warnings": []
}
```

- `valid` 为 JSON boolean；合法发布必须是 `true`。`protocol_version` 必须是非空字符串；`dependencies` 为 object；`references` 为 array。该字段名与 CC-01 Python contract 一致。
- 每条引用包含非空 `kind`、`key` 和全 Application 路径；可选 `revision` 为依赖契约版本。引用 kind 使用单数形式，与 CC-01 Reference Index 的映射一致。
- `dependencies` 是发布快照的兼容性摘要，不得包含/冻结用户权限、Action active 状态或安全策略。
- `issues` 项含 `code`、`message`、`path`、`severity`；`warnings` 不阻断发布。任何 `valid=false` 都需至少一个阻断诊断；也可以抛出 Odoo `ValidationError`/`UserError`，但必须 fail closed。
- 错误信息不得输出 traceback、凭证、token 或越权业务内容。

### 4.3 编辑期与跨页面诊断

`validate_for_editor` 返回相同诊断格式，并可限定选中 page key 以聚焦展示，但仍以同一完整 Application Definition 检查跨页引用。诊断至少覆盖：重复菜单/Page/node key、菜单父级错误、缺失 page target、跨页 navigation target 不存在、未注册组件或插件、引用声明与提取结果不一致、属性/绑定/事件不兼容。

客户端允许做增量预校验以获得响应速度，但保存/发布/导入服务端须调用同一权威规则。客户端结果不能覆盖服务端拒绝；编辑期校验不改变 draft revision 或发布状态。

## 5. 最小可运行 Component Resolver

CC-02 必须提供正式 `pda_wms_builder` addon 中可运行的最小组件解析与注册机制，不仅提供空接口或测试 stub。

- 复用 OWL/Odoo Registry category `pda_runtime_components` 的动态发现机制；Runtime 不按组件名动态 import 任意文件。
- CC-02 提供公开注册 helper（实现命名可在 Work Package 细化）及最小 descriptor：稳定 `key`、组件 `version`、OWL Component 类。重复 key、无效 Component 和不兼容版本必须清楚拒绝，不能静默覆盖。
- Runtime Resolver 输入 `type + componentVersion`，返回已注册 Component；未知或不兼容 key 显示安全配置错误并 fail closed。
- Core 至少注册能够实际渲染最小页面的通用组件（例如 PageHeader、ScanInput、StatusMessage）；这些只作 Runtime 最小运行面，不作为完整组件库交付。
- CC-03 在同一 category、helper、descriptor/Resolver 上扩展版本兼容、属性/事件/输入输出/容器等元数据，并注册其组件和插件；不得另建 Registry、Resolver、JSON 协议或替换运行时查找机制。
- 注册入口应由安装的 Odoo addon/OWL 模块加载，配置 JSON 本身不能注册代码。

## 6. Runtime 事件队列与变量隔离

### 6.1 TV 复用依据及正式要求

复用 TV-01 `tv/pda_wms_builder_tv01/static/src/js/runtime.js` 的 `pendingScans`、`busy`、异步 `executeEvent()` 和 `finally` 出队机制；`components.js` 的 ScanInput 把 Enter 扫码交给 Runtime；`barcode_runtime_base.js` 提供焦点、安全 timer 与卸载清理。TV 原型的扫描等待队列上限为 20，动作步骤使用 `await` 串行运行，失败在事件层显示消息并释放 busy 状态。

CC-02 不照搬原型边界缺陷：当前实现的非扫码事件在 busy 时可能直接返回，扫码 Parser 位于事件 busy guard 之前。正式 Runtime 必须将事件入队与 Parser/校验/动作处理放进一个串行消费者，避免两个异步 Parser 并发，也避免忙碌时静默丢弃输入/点击。

### 6.2 队列语义

- 会改变 Runtime `state` 或页面路由的 `load`、`input`、`click`、`scan/Enter` 等事件统一进入 FIFO 队列，由单个 consumer 顺序 `await` 完成；一个事件未结束时不得并发执行下一个。
- 连续扫描按入队顺序逐条解析及分派。沿用 TV 的 20 条待处理扫码上限；达到上限必须给出可见反馈并保留/明确拒绝新输入，不得静默丢码。其他可排队事件使用受控上限及一致 back-pressure 反馈。
- 每个队列项在入队时包含独立 payload、event key/correlation key、Application 发布版本和 Page key。导航到另一页面后，旧页面的未执行输入须明确取消/报知，不能在新页面上下文下误执行；同一页内上下文更新后，下一事件使用更新后的 `state`。
- 每个事件内的 Validator、Condition、Parser、Local/ORM Action 调用、结果绑定及通知按配置顺序完成。运行期 busy 仅用于显示/交互，不作为并发正确性的唯一机制。
- 组件卸载时停止调度队列和清理 timer；已发出的服务端请求可能已经执行，Runtime 不自行重试。模糊的写入结果遵循 TDD 的 correlation/idempotency 约束并从业务 ORM 恢复事实。

### 6.3 异常恢复与变量隔离

- 单个事件异常应捕获为脱敏 `code/message/path/correlationId`；在 `finally` 清除 loading/busy、恢复焦点（页面仍有效时），并让后续队列事件可继续处理。非预期 Runtime 致命错误可停止队列并显示受控错误，不能留下永久 busy 状态。
- `event` 为该队列项不可变快照；开始新事件时替换旧 `event` 并清除旧 `result`。动作结果只在当前事件序列中可见，失败事件的结果不能泄漏给下一个事件。
- `app`、`page`、`context` 为只读数据；共享 `state` 只在串行 consumer 内按许可路径更新。异常不得静默清除未确认输入；已确认 Fact 以服务端 ORM 返回为准。
- 写入 Action 不自动重试。若之前步骤已由业务 Method 成功提交，后续 UI 步骤失败，Runtime 不伪称业务事务已回滚；以服务端读取恢复事实并给出相关错误提示。

## 7. 正式运行与 Designer 预览边界

| 项目 | 正式 PDA Runtime | Designer 预览接口边界 |
|---|---|---|
| 配置来源 | 服务端从当前有权访问的 Application **已发布快照**加载；拒绝草稿和客户端任意 JSON | 后续 Designer 持有授权草稿 JSON；复用相同 Renderer/Schema，不经正式运行 loader |
| 用户/应用权限 | 每个服务请求基于当前用户检查 App、公司、适用范围及业务记录权限 | 只允许有 Designer/配置权限者请求；客户端隐藏按钮不是权限边界 |
| Action 能力 | 只能经之后 CC-04 完成的受控 Action Dispatcher | 本 CC 定义隔离的执行能力接口；CC-02 不下发业务执行凭证，不允许真实 ORM、Validate/Cancel 或副作用 |
| 本 CC 交付 | 已发布配置安全加载并由共享 Renderer 运行 | 仅内部 renderer 可接受经过验证的内存定义，用于 OWL/JSON 集成测试；不交付完整预览 UI、Mock 编辑器或真实业务测试模式 |

两种入口只共享纯 OWL rendering/binding core 和相同 JSON Validator；配置 Provider、授权检查和 Action capability 分开。CC-05 提供 Designer 预览 UI，CC-06 完成 UI-only、Mock、授权测试环境三种预览与服务端隔离。不得提前在 CC-02 中实现完整预览系统，也不得用 `preview=true` 等浏览器参数绕过生产端安全检查。

## 8. CC-02 交付、验收与需求映射

CC-02 Work Package 至少应覆盖以下交付和测试：

1. Application Definition 与 Page Definition Schema/合法及非法样例；草稿诊断、单页结构检查、整应用校验、跨页面引用错误路径。
2. 服务端 Validator/Reference Extractor；接通 CC-01 `validate_for_publish`/`validate_for_import`，验证发布/索引错误全事务回滚，不新增 Application/Version/Reference Index 模型。
3. 最小真实 OWL Component Registry helper 和 Resolver，内建最小可运行组件；使用独立测试 addon 注册组件证明扩展发现，确保 CC-03 可在同一机制上扩展。
4. 正式 Runtime 从已发布快照加载；单一 OWL renderer、六变量空间、绑定更新和事件队列；隔离测试/预览注入点不得执行业务 Action。
5. 事件 FIFO、20 连续扫码与 overflow、异步动作串行、解析异常后继续、变量/结果隔离、页面导航时清理旧队列、焦点和异常恢复测试。
6. Odoo 后端单元/服务测试、JSON contract 测试、OWL/Hoot 动态组件/事件与响应式刷新测试；复用 TV-01 首次刷新缺陷回归。

需求追溯以 Implementation Plan CC-02 行为准：GEN-001、GEN-002、GEN-005；PAGE-001、PAGE-009、PAGE-010；RUN-001..008、RUN-010、RUN-011；NFR-003、NFR-006、NFR-007。

CC-02 不交付完整 Registry 元数据编辑、标准完整组件/WMS 复合组件、ORM Action Executor、Designer UI、全套预览模式/JS 执行隔离、Application/Version/权限/审计新模型、WMS 业务 Method、离线能力或 HVR。组件元数据扩充归 CC-03；Action Executor 归 CC-04；Designer 归 CC-05；预览隔离及 JS 归 CC-06。

## 9. 实施细节保留项

- 具体 JSON Schema 库、OWL 内部目录和私有方法名属于 CC-02 实施设计；不得改变本契约中的 Application/Page 包含关系、引用规则或外部校验响应。
- `validate_for_import` 是无副作用校验接口；导入执行事务由配置/Designer 生命周期服务负责，不由 Validator 写入。
- CC-03 可扩充 descriptor 元数据字段，但必须向后兼容 CC-02 的 `key/version/component` Resolver 输入输出。
- 本契约已冻结，但不授权 CC-02 修改代码、升级模块或创建测试数据；启动 CC-02 仍需独立授权及批准工作包。
