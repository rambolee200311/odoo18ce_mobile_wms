# BeeSmart PDA Builder CC-02 契约（草案）v1.0

| 属性 | 内容 |
|---|---|
| 状态 | Draft — 待评审；本文件不构成 CC-02 实施授权 |
| 依据 | 冻结 SRS v1.1、TDD v1.1、Implementation Plan v1.0、CC-01 已关闭实现 |
| 上游工作包 | [CC-01 Work Package](BeeSmart_PDA_Builder_CC-01_Work_Package_v1.0.md) |
| 上游验收 | [CC-01 ATR](BeeSmart_PDA_Builder_CC-01_ATR_v1.0.md)、[CC-01 IHR](BeeSmart_PDA_Builder_CC-01_IHR_v1.0.md) |
| 本契约覆盖 | Page Definition JSON、共享校验/引用提取接口、通用 OWL Runtime 与边界集成 |

## 1. 目的

固定 CC-02 与 CC-01、后续 CC-03/04/05/06 的输入输出边界，使唯一 Page Definition JSON 能由服务端保存/发布校验、Designer 编辑和 OWL Runtime 共同解释。CC-02 是统一协议和 Runtime 的实施工作包输入，不创建第二种编辑语言，也不改变已冻结业务决策。

CC-01 已关闭并提供 Application 草稿/快照、权限/审计、派生引用索引，以及 `pda.wms.builder.definition.validator` 抽象接口。CC-02 应实现这个接口，不重建 Application/Version/Reference Index 模型，不将 TV 实验模型作为正式配置来源。

## 2. 基线原则与 CC-02 范围

- Designer、JSON 编辑、导入、预览、发布和 Runtime 只读写同一 Page Definition JSON。
- JSON 是页面结构和交互的配置，不是 ORM 查询语言、业务事务语言或库存状态机。
- Runtime 只执行通用呈现、变量绑定、事件顺序、组件解析、动作委托、错误显示和导航；不得出现 WMS、托盘、产品、批次、序列号、库位或仓库类型分支。
- 服务端 Validator 是授权发布和服务端入口的权威；客户端预校验只用于及时反馈，不能替代服务端校验。
- JSON/OWL 中不得使用任意 `eval`、`new Function` 或从配置直接发起任意 RPC。动作通过后续已登记的受控接口调用。
- CC-02 负责根协议、Schema、绑定语义、动态渲染及事件/动作调用边界；真实组件/插件目录元数据及标准 WMS 组件由 CC-03 完成，完整 ORM Action Executor 由 CC-04 完成，Designer 由 CC-05 完成，JS 执行/预览隔离由 CC-06 完成。

## 3. 唯一 Page Definition JSON 契约

### 3.1 根对象

`Page Definition` 必须是 JSON object，包含如下协议根：

```json
{
  "protocolVersion": "1.0",
  "page": {
    "key": "operation_page",
    "title": {"en_US": "Operation"},
    "template": "operation",
    "regions": {
      "header": [],
      "content": [],
      "actionBar": []
    }
  },
  "variables": {"initial": {"state": {}}},
  "events": {},
  "navigation": {},
  "references": {
    "components": [],
    "plugins": [],
    "actions": [],
    "scripts": []
  }
}
```

约束如下：

- `protocolVersion` 为非空版本字符串。运行/发布端拒绝未知或不兼容的主协议版本；配置迁移必须写入新草稿，不得静默修改不可变发布快照。
- `page.key` 在同一 Application 内唯一且稳定；`title` 支持 Odoo 多语言文案；`template` 是普通起始模板 key，不形成 Runtime 页面类型分支。
- `regions` 表达受限流式区域：头部、滚动内容、底部操作栏；容器的方向、网格及嵌套由组件属性和后续 Registry 元数据约束。协议不定义绝对坐标。
- `variables.initial` 仅提供页面初始数据，不创建或覆盖全局变量根。
- `events` 声明事件和有序步骤；具体 Validator、Condition、Action、Script 参数结构必须满足对应 Registry 元数据，未知 key 不得通过发布校验。
- `navigation` 只能引用同一已发布 Application 中已声明页面 key 或受控导航目标；不允许 JSON 直接提供任意 URL/RPC。
- `references` 是显式依赖声明。Validator 必须从 JSON 实际结构重算引用并检查二者一致，不能信任客户端提交的引用清单。

### 3.2 组件节点

组件节点包含稳定 `id`、稳定 `type`、`componentVersion`、`props`、`bindings`、`events` 和可选 `children`。同页 id 不得重复。`type` 与 `componentVersion` 必须能在受信 Component Registry 中解析；属性、事件、区域和子组件约束由该组件元数据判定。

节点复制时生成新 id；组件删除时同步删除后代节点及其派生引用。JSON Parser 必须保留输入的语义值，不把字段顺序当作业务含义。未知字段按协议的扩展性规则处理：协议根和安全关键结构拒绝未知字段；组件 `props` 仅允许已注册 Schema 声明的字段。

### 3.3 变量和绑定

Runtime 提供固定变量空间：

| 根 | 读取 | 写入 |
|---|---|---|
| `app` | 当前已授权 Application 摘要 | 禁止 |
| `page` | 当前页面 key、标题和配置摘要 | 禁止 |
| `context` | 服务端授予的有限上下文 | 只读 |
| `state` | 页面状态、用户当前输入及显示数据 | 仅允许 Validator 明确许可的路径 |
| `event` | 本次事件输入 | 事件范围只读；新事件替换旧事件数据 |
| `result` | 当前顺序动作的结构化结果 | 仅由 Runtime 的动作返回绑定更新 |

协议支持固定 JSON 值及受限引用操作符 `$bind`、`$event`、`$result`、`$condition`。引用必须可解析并符合输入/输出类型；路径格式在 Schema 中统一。禁止任意 JavaScript 表达式、任意对象反射、任意根变量写入，以及将 `state` 伪装成服务器已确认的业务 Fact。

## 4. Validator / Reference Extractor 接口契约

### 4.1 现有服务端入口

CC-02 在 `pda.wms.builder.definition.validator` 上实现 CC-01 已定义的两个方法：

```python
validate_for_publish(application, definition_json) -> dict
validate_for_import(application, definition_json) -> dict
```

`application` 是 Odoo `pda.wms.builder.application` 单记录；`definition_json` 是待检查 JSON object。两方法必须无写入副作用，不创建版本、索引或审计，不调用业务 ORM Method。发布事务仍由 CC-01 Application 服务拥有；导入执行/草稿保存归相应配置服务负责，Validator 只判断输入并返回诊断。

合法结果必须兼容 CC-01 `_validate_definition` 的既有校验：

```json
{
  "valid": true,
  "protocol_version": "1.0",
  "dependencies": {
    "components": [],
    "plugins": [],
    "actions": [],
    "scripts": []
  },
  "references": [
    {"kind": "component", "key": "page_header", "revision": "1.0", "path": "$.page.regions.header[0]"}
  ],
  "issues": [],
  "warnings": []
}
```

响应要求：

- `valid` 必须是 JSON boolean；合法结果为 `true`。若返回 `false`，`issues` 至少包含一条阻断诊断。
- 合法结果的 `protocol_version` 必须是非空字符串；`dependencies` 为 JSON object；`references` 为 JSON array。
- 每个 reference 的 `kind` 及 `key` 是非空字符串，`path` 是指向配置节点的稳定 JSONPath 风格路径（例如 `$.page.regions.content[0]`）；可选 `revision` 描述所引用依赖的契约/组件版本。
- `kind` 使用单数 `component`、`plugin`、`action`、`script`，与 CC-01 Reference Index 适配逻辑一致；顶层 JSON 的分类数组仍用复数名称。
- `dependencies` 用于发布快照的兼容性摘要；不是授权快照，不缓存用户权限、Action 当前 active 状态或安全策略。
- `issues` 项至少包含 `code`、`message`、`path`、`severity`；`warnings` 不阻止发布。不能在诊断中泄露 traceback、凭证或越权数据。
- 结构无效时可返回 `valid:false` 和诊断，也可抛出 Odoo `ValidationError` / `UserError`；两种方式都必须 fail closed。不得返回 `valid:true` 但附带阻断 issue。

### 4.2 编辑期校验

Designer 需要逐步显示结构错误和引用错误。CC-02 应提供与上述规则共用 Parser/Schema/Resolver 的诊断入口（可在同一 Validator 模型扩展），其结果为 `{valid, issues, warnings, protocol_version?, dependencies?, references?}`。不能另写一套客户端宽松规则；客户端可做快速预校验，最终结果仍以同一服务端 Validator 为准。编辑期校验无持久化副作用。

### 4.3 引用索引交接

发布校验返回的 `references` 交给 CC-01 `pda.wms.builder.reference.index._replace_for_source(...)` 写入派生索引。CC-02 不建立另一套引用表、不直接管理其 CRUD。保存草稿/发布快照 JSON 是唯一配置事实；引用索引可重建，不决定权限或执行资格。任何校验、索引或快照异常必须处于同一 Odoo 事务，失败不得留下部分发布状态。CC-01 的索引写入失败故障注入用例是该接口的现有回归门槛。

## 5. Runtime / OWL 契约

- 输入必须是服务端已授权加载的已发布 Application 版本及该版本内 Page Definition。Runtime 不自行读取草稿、不接受调用者传入任意模型或 JSON 来替代已授权加载。
- 页面切换仅从同一 Application 的有效 Page key 解析。未授权应用、草稿、未知页或不兼容配置由服务端拒绝或 fail closed。
- OWL Runtime 解析 JSON 节点并通过受信 Component Resolver 按 `type + componentVersion` 获取已注册组件；缺失/不兼容组件显示安全配置错误，不回退到任意组件名动态导入。
- Runtime 暴露通用 load、binding resolve/write、event dispatch、sequenced async step、result binding、notification、focus 和 navigation 协作点。具体 JS 私有函数名不作为协议；组件/动作扩展通过 Registry/受控 Dispatcher 交互。
- 页面事件至少覆盖 load、input、click、scan/Enter、focus；一个事件内步骤按配置顺序串行 await。每步输入/输出使用结构化 JSON，写状态只经允许路径；异常统一成安全错误反馈，失败动作之后不自动重放写入。
- Runtime 不解释 Action 的 ORM 权限或 WMS 业务语义；ORM Action 通过已登记 Executor（CC-04），其他扩展通过 Registry/Dispatcher（CC-03/06）委托。CC-02 不允许任意 RPC。
- state 更新应通知 OWL 重新渲染；响应式更新和焦点恢复不可依赖业务专用组件名称。

## 6. 错误和安全行为

配置诊断需定位到稳定路径。运行期对操作者返回可理解且脱敏的 message/code；技术日志记录相关 Application key/version、page key、event key 和 request correlation id，不记录密码、token、脚本正文或完整敏感业务 payload。权限错误不得用缓存的发布依赖或 Designer 隐藏按钮绕过。

Validator 只检查协议和注册依赖，不执行自定义 JS，不调用任意 Model/Method，不创建真实业务记录。`state` 与 `result` 只能表示页面交互数据；事实确认仍来自受权 ORM Method。Runtime 的异常恢复不得把未确认输入自动当作已保存 Fact，也不得静默清除未确认输入。

## 7. 版本和兼容规则

- 协议版本随发布快照固定；运行时仅加载当前实现明确支持的版本。
- 不兼容主版本、未知组件/插件版本、未知绑定操作符或无法确认安全的扩展引用均 fail closed，并提供诊断路径。
- 兼容迁移只写入新的 Application 草稿并增加 draft revision；不得原位改写已发布快照或自动切换运行中的作业。
- Component/Plugin/API 的元数据字段与独立 addon 发现由 CC-03 实现；CC-02 只定义 Runtime/Validator 消费的稳定 resolver 契约，不自建第二套 Registry。

## 8. CC-02 交付与验收边界

CC-02 实施工作包应基于本契约给出实际改动文件、迁移策略、实现顺序及测试记录，至少覆盖：

1. 正式 JSON Schema、合法/非法样例、协议兼容规则和稳定诊断格式。
2. 真实服务端 Validator/Reference Extractor，实现并接通 CC-01 `validate_for_publish` 与 `validate_for_import`；发布成功写入快照/索引，任一阶段失败整体回滚。
3. 唯一 JSON 的 OWL Runtime：动态渲染接口、六类变量根、限定绑定、事件串行与错误更新。
4. 已验证 TV-01 Runtime 行为迁移或等价实现，并补首次刷新后响应更新回归。
5. 后端 Odoo 测试、OWL/Hoot、JSON contract 和服务集成测试；与 CC-01 兼容并验证正常/拒绝路径。

需求追溯以 Implementation Plan CC-02 行为准：GEN-001、GEN-002、GEN-005；PAGE-001、PAGE-009、PAGE-010；RUN-001..008、RUN-010、RUN-011；NFR-003、NFR-006、NFR-007。

CC-02 不交付完整 Component/Plugin 元数据库、WMS 复合组件、ORM Executor、Designer、JS 执行器/预览隔离、Application/Version/权限/审计新模型、WMS 业务 Method 或离线能力。不得因本契约修改冻结 SRS/TDD；发现实质冲突须先提评审。

## 9. 待评审项

- 本契约落地为独立 CC-02 Work Package 前，评审确认 JSON schema 和错误诊断口径；具体 Schema 库、OWL 文件组织、Registry 的内部 API 留给实现设计，不改变这里的外部契约。
- `validate_for_import` 的调用服务需与 Application/Designer 导入功能所有者对齐；Validator 负责校验，不自行承担导入写入事务。
- Component/Plugin metadata 的完整字段集由 CC-03 契约确定；CC-02 只消费稳定 key、版本、兼容性和可校验的属性/事件描述。
- 本草案获评审后，另行按 Implementation Plan 建立 CC-02 独立 Work Package、ATR/IHR；本文件本身不授权修改代码、升级模块或开始 CC-02。
