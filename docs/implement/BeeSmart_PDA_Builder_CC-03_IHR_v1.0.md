# BeeSmart PDA Builder CC-03 实施历史记录（IHR）v1.0

| 项目 | 内容 |
|---|---|
| 状态 | **CLOSED — PASS（含 CC-03-SUP-01 补充交付）** |
| 执行日期 | 2026-12-30 至 2026-12-31 |
| 工作包 | [CC-03 Work Package v1.0](BeeSmart_PDA_Builder_CC-03_Work_Package_v1.0.md) |
| 自动化测试报告 | [CC-03 ATR v1.0](BeeSmart_PDA_Builder_CC-03_ATR_v1.0.md) |
| 环境 | Odoo 18 CE；`pda_tv01`；PostgreSQL `127.0.0.1:5555`；HTTP `127.0.0.1:8071` |
| Addons | `pda_wms_builder` `18.0.1.0.4`；`pda_wms_builder_wms` `18.0.1.0.2` |

## 1. 实施摘要

依据冻结 CC-03 Work Package，在现有 `pda_wms_builder` 上补充 Plugin Descriptor 持久化描述、统一 Component/Plugin 验证、运行时插件索引和通用组件扩展；新增正式 `pda_wms_builder_wms` addon，交付 WMS 复合组件和插件。核心运行时没有 WMS 对象类型分支；复合组件及插件通过受信 descriptor/registry key 发现，由 JSON 节点和事件引用配置。

没有创建额外实验 addon，没有修改 `worlddepot`、stock 或其他真实 WMS 业务 addon，没有写入真实仓储业务事实；没有新增数据库、端口或测试主数据。

## 2. 关键实现

### 2.1 Core addon：`addons/pda_wms_builder`

- 版本由 CC-02 `18.0.1.0.2` 升至 `18.0.1.0.4`；CC-03 首次交付为 `.3`，CC-03-SUP-01 补充交付将核心 addon 版本升至 `.4`。manifest 增加通用 plugin registry JS asset。
- `models/plugin_descriptor.py` / `models/__init__.py`：新增受信 `pda.wms.builder.plugin.descriptor` ORM 描述模型，记录 kind、stable key、版本、registry implementation、metadata 与 active 状态，并提供受控契约导出。
- `models/runtime_service.py`：导出 active Plugin Descriptor；运行时载入发布页时调用共享 Validator 再检查组件/插件仍然存在且兼容，失效引用 fail closed。
- `models/definition_validator.py`：扩展已有应用/页面校验，消费共享 Component/Plugin Descriptor；校验插件 kind/key/version、组件插件槽位、容器子节点声明、Parser/Validator/Condition/Local Action 和 WMS merge/compare 引用，输出未知插件及不兼容版本错误。未建立独立组件目录或 Resolver。
- `data/component_descriptors.xml`：扩充基础组件的 Designer 可消费属性、约束、默认值、事件、I/O、容器区域及 registry implementation metadata；按既有 key/version 契约兼容旧六个组件。
- `data/application_definition.schema.json`：允许已描述的 Action 可选版本字段，维持已有 JSON 协议结构。
- `static/src/js/plugin_registry.js`：通用 plugin kind registry、元数据/实现/API 版本解析、稳定配置 key 到 addon registry implementation 的映射，以及 `projectExtensionMetadata()` 纯数据投影函数。
- `static/src/js/runtime.js`：继续使用 CC-02 `resolveRuntimeComponent()`；加载 Plugin Descriptor 索引，处理配置 props 默认值，串行执行已注册 Parser/Validator/Condition/Local Action，并通过统一解析器拒绝缺失或不兼容实现。解析输出绑定到 event scope；无业务场景分支。
- `runtime_components.js`、`runtime.xml`、`runtime.scss`：扩展 `NumberInput`、`SelectionInput`、`RecordCardList`、`Container`、`Section` 等基础组件及其元数据一致性。
- `security/ir.model.access.csv`：增加内部用户对可信 Plugin Descriptor 的受控读取。

### 2.2 正式 WMS addon：`addons/pda_wms_builder_wms`

- manifest 明确只依赖 `pda_wms_builder`；无 stock、stock_barcode、TV 或旧 PDA 依赖。
- Component Descriptor：`ProductTrackingInput`、`ProductQuantityInput`、`OperationSummary`、`RecordEditor`、`PlanFactBoard`、`SourceTargetContext`、`PalletContent`。metadata 描述稳定 key/version、OWL registry key、props/default、事件、输入输出与插件槽位。
- Plugin Descriptor：Required Validator、Has Value Condition、Normalize Local Action、Trim Barcode Parser、Sum Merge Strategy、Quantity Compare Strategy、ORM Action Contract metadata，共 7 类/实例。ORM Action 项只描述参数与结果契约；没有实现 CC-04 Executor。
- `static/src/js/wms_components.js`：通过共享核心组件和插件 Registry 注册 WMS 实现，组件实现包含追踪输入联动、汇总、记录编辑、计划/事实呈现、源/目标上下文和托盘明细呈现。
- `static/src/xml/wms_components.xml`、`static/src/scss/wms_components.scss`：WMS 组件模板和轻量布局样式。
- `data/examples/wms_tracking_pages.json`：两个不同页面定义复用同一 `ProductTrackingInput@1.0`，一个 serial、一个 lot，并分别绑定变量、事件/校验；第二页还组合扫码 Parser、Local Action、Condition、Merge/Compare 插件；第三个页面以 `ProductQuantityInput` 覆盖 serial/lot/none 三类 tracking。
- `tests/test_wms_extension.py`、`static/tests/wms_extension.test.js`：后端目录/拒绝/配置复用测试及 10 项 Hoot OWL/Runtime/metadata 测试。

## 3. 工作包状态与基线

将 `BeeSmart_PDA_Builder_CC-03_Work_Package_v1.0.md` 更新为 Approved / Baseline，并记录用户评审补充条件：

1. 优先采用正式 WMS addon，不额外创建临时实验 addon；需要证明未知扩展和版本不兼容拒绝。
2. 至少两份不同 JSON 配置复用同一 WMS 复合组件。
3. 自动化验证 Component/Plugin metadata 能投影为后续 Designer 可直接消费的属性/绑定/事件/参数数据；不提前制作 Designer UI。

这些条件同步到范围、交付、测试和验收章节。本报告记录实际实现，Work Package 文件是冻结基线。

## 4. 缺陷修复与验证过程

1. 按授权环境部署 Core/WMS addon，并通过 Odoo 模块升级加载模型、XML Descriptor 和 assets。随后在 Odoo Apps 页面查到正式 WMS addon，确认其已安装状态并点击 `Upgrade`；服务端日志记录 `button_immediate_upgrade` 请求 HTTP 200，页面回到 Odoo 应用入口后可重新打开 Apps。
2. 初次后端回归发现共享 Descriptor 对照测试错误地把 WMS 命名空间 key 当作核心 OWL 类集合；同时已配置 Action `version` 未被 Schema 接受。调整测试比较范围，更新既有 Schema 可选版本约束，再运行两 addon 的定向 Odoo 回归。
3. CC-03 初始回归阶段，Runtime Hoot 有一项仅初始化 pageState 的 fixture 不完整，给可选状态访问加了兼容保护；该阶段核心 Runtime Hoot 为 12/12。
4. CC-03 初始回归阶段，WMS 插件事件集成测试确认 Parser 输出需要对后续事件参数绑定可见；通用事件处理将规范化 Parser 输出合并到 `$event` scope，初始 WMS Hoot 为 6/6。CC-03-SUP-01 后续补入 ProductQuantityInput 和基础组件覆盖，最终结果以第 9 节及 ATR 为准：核心 Runtime 13/13、WMS extension 10/10。
5. 最终后端日志为 `/private/tmp/cc03_odoo_regression.log`：28 条启动测试记录、终结 summary 0 failed/0 error of 28；模块 stats 行为 core 32、WMS 6。计数口径差异在 ATR 保留披露，没有伪装成统一数字。
6. CC-03 初始阶段浏览器分别筛选并运行核心 `@pda_wms_builder/runtime_queue` 12 项和 WMS `@pda_wms_builder_wms/wms_extension` 6 项，均全部通过。CC-03-SUP-01 的最终扩展套件结果见第 9 节。WMS metadata 用例断言组件 props/event 契约和 Validator 插件参数的 Designer 投影。没有跑无筛选全局 Odoo Hoot 测试树。
7. `git diff --check`、Python compileall、JSON/XML 解析检查通过。

8. 查看同一 Odoo 服务日志时发现 `ir_model: Missing model spreadsheet.revision` 在本次模块 UI 升级前已经出现，升级后再次出现。该缺失模型来自测试库既有 Spreadsheet 元数据，不属于本次两个 addon；模块加载及升级请求均完成。本 CC 未安装无关 Spreadsheet addon，也未清理既有元数据。

## 5. 文件清单

| 类别 | 文件/位置 |
|---|---|
| Core 模型与服务 | `addons/pda_wms_builder/models/plugin_descriptor.py`、`models/__init__.py`、`models/definition_validator.py`、`models/runtime_service.py` |
| Core 声明与权限 | `data/component_descriptors.xml`、`data/application_definition.schema.json`、`security/ir.model.access.csv`、`__manifest__.py` |
| Core 前端 | `static/src/js/plugin_registry.js`、`runtime.js`、`runtime_components.js`、`static/src/xml/runtime.xml`、`static/src/scss/runtime.scss` |
| Core 测试 | `tests/test_definition_runtime.py`、`static/tests/runtime_queue.test.js`（既有测试扩展） |
| WMS addon | `addons/pda_wms_builder_wms/__manifest__.py`、`data/wms_component_descriptors.xml`、`data/wms_plugin_descriptors.xml`、`data/examples/wms_tracking_pages.json` |
| WMS 前端 | `static/src/js/wms_components.js`、`static/src/xml/wms_components.xml`、`static/src/scss/wms_components.scss` |
| WMS 测试 | `tests/test_wms_extension.py`、`static/tests/wms_extension.test.js` |
| 实施文件 | 本文件及 [CC-03 ATR](BeeSmart_PDA_Builder_CC-03_ATR_v1.0.md)；冻结工作包见上文 |

## 6. 环境、数据与安全影响

- 仅对本地授权 `pda_tv01` 做 addon 安装/升级；没有创建数据库、修改 PostgreSQL/Odoo 连接参数、加端口或初始化主数据。
- 数据库中新增由正式 XML 声明的可信 Component/Plugin Descriptor 记录和插件模型结构；业务 Application fixture 以文件 JSON + 测试事务使用，没有作为业务配置永久留存的意图。
- Odoo `TransactionCase` 用例在事务中创建/读取测试对象并随测试回滚；未以直连 PostgreSQL、SQL 或外部 DB 驱动操作数据。
- 没有触发真实库存 CRUD、入库/出库/Validate 或 WMS ORM Action；Runtime 与 WMS 复合组件是业务对象无关的呈现/局部数据行为。
- Python 静态检查产生的缓存文件受 `.gitignore` 管理；无新增数据库备份/Filestore 操作。

## 7. 限制与未交付项

- `pda_wms_builder_wms` 是正式扩展 addon，但 CC-03 只完成组件/插件 Registry metadata 与客户端调用链；`orm_action` descriptor 是未来 Action 配置契约，实际后台管理、权限解析和 ORM 执行属于 CC-04。
- Designer 自动发现/表单生成的消费接口由 metadata 投影测试证明，Designer 页面、属性面板和画布仍在后续 CC。
- 未做真实 WMS 业务事务或人工 HVR，也未验证设备级扫码器、声音/振动等产品需求。
- ORM shell 只读检查尝试因本机 Odoo CLI 遇到 `psutil` 进程枚举权限异常而失败；未绕开项目数据访问边界。当前安装和运行证据以 Odoo 模块加载/定向测试日志及浏览器 Hoot 页面为准。

## 8. 实施结论

CC-03 工作包的自动化与组件集成验收项均有测试证据，新增扩展由正式 `pda_wms_builder_wms` 提供，未建立另一套 Runtime Registry/Resolver。CC-03 经用户授权关闭并判定 **PASS**。以下补充交付和复测作为同一 CC 的关闭证据，不启动 CC-04 实施。

## 9. CC-03-SUP-01 ProductQuantityInput 补充交付

### 9.1 实现

- `addons/pda_wms_builder_wms/static/src/js/wms_components.js` 新增独立注册的 `ProductQuantityInput`，继承公共 `ProductCaptureWidget` 以复用产品名展示；与 `ProductTrackingInput` 分离，不含追踪字段或库存业务调用。
- `addons/pda_wms_builder_wms/static/src/xml/wms_components.xml` 提供产品条码输入、Enter 触发 `identify`、品名、始终显示的数量输入和 `confirm` 操作。
- `data/wms_component_descriptors.xml` 声明默认数量、产品/条码/数量绑定、输入输出、事件、焦点选项及标签属性，沿用同一 Descriptor/Registry/Resolver/JSON contract。
- `data/examples/wms_tracking_pages.json` 新增 quantity_capture 页面，以 serial、lot、none 三种产品配置复用同一组件；确认事件引用 Number Range Validator。
- `static/src/js/wms_components.js` 的 `beesmart_wms.number_range` Validator 支持最小/最大边界和闭开区间；服务端 `definition_validator.py` 对 Registry 参数 schema 执行通用未知字段、required、类型、enum、最小/最大值检查。
- 组件仅发出结构化 `identify`/`confirm` 事件，前端不写库存，不代替后端 ORM Method 业务校验。产品识别结果经 JSON binding 写回后，组件按产品变化重置条码/数量临时值并将焦点交给数量框。

### 9.2 自动化与浏览器复测

- 定向 Odoo 后端测试用例：`TestPdaDefinitionRuntime`、`TestPdaBuilderWmsExtension`。日志 `/private/tmp/cc03_closure_targeted.log` 的 summary 为 `0 failed, 0 error(s) of 13 tests`；per-addon stats 为 10+7=17，与 summary/start count 不一致，此差异原样披露。
- 用临时 Python 测试入口抑制 Odoo test mode 自启 HTTP listener，CLI 使用已批准的 `pda_tv01_5555.conf` 并更新/测试两个目标 addon；没有改动配置端口、启动另一个服务或访问新的数据库。测试为 Odoo `TransactionCase`，数据随事务回滚。
- 通过真实 `http://127.0.0.1:8071/web/tests` 实际执行 `@pda_wms_builder_wms/wms_extension` **10/10 PASS** 和 `@pda_wms_builder/runtime_queue` **13/13 PASS**。
- WMS 用例覆盖三种 tracking 下数量框始终可用且无 LOT/SN 输入、默认值、产品识别 Enter 事件、结果绑定、产品切换后的输入清理、数量焦点、confirm 输出；组合 Condition、数值范围及非法参数拒绝也覆盖。核心 Hoot 新增全套 PDA 基础组件真实 OWL 挂载/控件事件用例。
- 补测首轮发现 `animationFrame` import 漏项、component resolver fixture 形状错误、多个隐藏测试实例互相干扰、合成扫码漏发 input event。修复后重新执行，最终上述两组 Hoot 均无失败。没有为解决测试问题修改 Runtime 核心逻辑。

### 9.3 文件及边界

- 增改文件：`addons/pda_wms_builder_wms/static/src/js/wms_components.js`、`static/src/xml/wms_components.xml`、`data/wms_component_descriptors.xml`、`data/examples/wms_tracking_pages.json`、`tests/test_wms_extension.py`、`static/tests/wms_extension.test.js`；core 通用参数校验和基础组件覆盖见 `addons/pda_wms_builder/models/definition_validator.py` 与 `addons/pda_wms_builder/static/tests/runtime_queue.test.js`。
- 按补充授权在 [CC-03 Work Package](BeeSmart_PDA_Builder_CC-03_Work_Package_v1.0.md) 增补 SUP-01 范围和验收，需求映射复用既有 GEN-004、COMP-006、COMP-007；冻结 SRS/TDD 和 Runtime 架构未改动。
- 不执行 ProductQuantityInput 的真实业务保存，不改变任何库存事实；不新增 CC，也不开始 CC-04。
