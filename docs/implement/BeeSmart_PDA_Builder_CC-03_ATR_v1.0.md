# BeeSmart PDA Builder CC-03 自动化测试报告（ATR）v1.0

| 项目 | 结果 |
|---|---|
| 状态 | **CLOSED — PASS（含 CC-03-SUP-01 补充交付）** |
| 执行日期 | 2026-12-30 至 2026-12-31 |
| 工作包 | [CC-03 Work Package v1.0](BeeSmart_PDA_Builder_CC-03_Work_Package_v1.0.md) |
| 实施记录 | [CC-03 IHR v1.0](BeeSmart_PDA_Builder_CC-03_IHR_v1.0.md) |
| 测试环境 | Odoo 18 CE；PostgreSQL `127.0.0.1:5555`；数据库 `pda_tv01`；HTTP `127.0.0.1:8071` |
| Addons | `pda_wms_builder` `18.0.1.0.4`；`pda_wms_builder_wms` `18.0.1.0.2` |

## 1. 验收范围与结论摘要

依冻结工作包，在 CC-02 的可信 Component Descriptor、Registry、Resolver、Validator、Runtime Service 及共享 OWL Runtime 上扩展正式 WMS addon。验证独立扩展注册/发现/调用、缺失和不兼容拒绝、两份不同 JSON 页面复用同一复合组件、插件元数据投影，以及基础组件和 WMS 复合组件的 OWL 行为。未实现 Designer UI、真实库存业务操作或 ORM Action Executor；这些均不属于 CC-03。

| 验收项 | 结果 | 证据 |
|---|---|---|
| 同一 Component Descriptor/Registry/Resolver 扩展，无第二套目录 | **PASS** | 后端 Descriptor 服务/Validator 测试；Hoot Resolver/Registry 测试 |
| 正式 `pda_wms_builder_wms` 被发现并校验 | **PASS** | Odoo 后端测试 `test_formal_addon_component_and_plugin_catalogs_are_discoverable`；升级日志 |
| 未安装插件、未知 key、错误版本及不兼容 API 拒绝 | **PASS** | 后端缺失/版本测试；浏览器 Hoot plugin fail-closed 测试 |
| 两种不同配置的 JSON 页面复用同一 WMS 复合组件 | **PASS** | `wms_tracking_pages.json`；后端发布校验；Hoot 序列号与批次挂载测试 |
| Component/Plugin metadata 可投影为 Designer 属性、绑定、事件/参数输入 | **PASS** | Hoot `WMS extension metadata projects directly into Designer field and event inputs` |
| 新增插件实际运行而非仅注册 | **PASS** | Parser、Validator、Condition、Local Action、Merge、Compare 的 JSON/OWL 集成用例 |
| 基础组件与容器契约 | **PASS** | 服务端 child-contract 测试；核心 Runtime 组件集成及静态检查 |
| CC-02 Runtime/队列/生命周期回归 | **PASS** | 核心 Hoot 13/13；后端定向 TransactionCase；实际 Odoo 8071 Hoot |
| CC-03-SUP-01 `ProductQuantityInput` | **PASS** | Hoot 覆盖 serial/lot/none、默认数量、identify/confirm、变量绑定更新及焦点；后端 metadata 和非法参数校验 |
| 真实库存业务作业 | **未在本 CC 范围内** | 无真实库存写入；遵守工作包边界 |

## 2. 安装与环境

- 对照项目授权配置使用 `127.0.0.1:5555 / pda_tv01 / 8071`；没有建立数据库、增加端口、重新初始化主数据或安装与 CC-03 无关的 addon。
- 升级 `pda_wms_builder` 并安装依赖它的正式 `pda_wms_builder_wms`。Odoo 完整模块加载日志显示两个 addon 均进入 registry，WMS 描述数据已载入；Hoot 通过 `8071` 的实际 unit-test 页面加载两 addon 前端 assets 并运行测试。
- Odoo Apps 中 `pda_wms_builder_wms` 显示已安装（模块详情显示 `Upgrade`/`Uninstall` 而非 `Activate`）。通过 UI 发起 `button_immediate_upgrade`；服务端日志记录请求 HTTP 200，随后 Apps 页面成功重新加载。升级前的服务日志中已出现 `ir_model: Missing model spreadsheet.revision`；UI 升级后同一缺失模型错误再次出现，但模块 registry 正常完成，未阻止本次升级。该测试库既有 Spreadsheet 元数据状态未在 CC-03 中修改。
- Odoo 测试执行期间曾按已有环境约束在同一配置下重启 8071 服务；测试后服务进程继续监听 8071，浏览器页面实际读取并运行测试 assets。执行环境中的 shell `curl`/`ps` 受 macOS 进程/网络权限限制，故不以该 shell 检查作为 HTTP 可用性的证据。
- 补充回归使用既有 `pda_tv01` 和配置文件，通过临时 Python 测试入口抑制 Odoo 测试模式自启 HTTP listener；未改变 8071/5555 配置、未打开其他网络端口。测试只选择两个 addon 的 TransactionCase 类，浏览器 Hoot 则通过现有 8071 服务另行实测。
- Odoo shell 的附加只读核验尝试因本机 `psutil` 调用 `sysctl(KERN_PROC_ALL)` 被操作系统拒绝而未完成；没有改用数据库直连或 SQL。Addon 安装/升级由模块加载日志、Apps UI 状态与升级请求、实际 Hoot 页面及下述测试确认。
- Odoo 完整测试日志：`/private/tmp/cc03_odoo_regression.log`。浏览器入口：`http://127.0.0.1:8071/web/tests?debug=assets&filter=%40pda_wms_builder%2Fruntime_queue` 与 `http://127.0.0.1:8071/web/tests?debug=assets&filter=%40pda_wms_builder_wms%2Fwms_extension`。

## 3. 后端自动化测试

执行命令：

```bash
/Library/Frameworks/Python.framework/Versions/3.11/bin/python3 \
  /Users/lijianqiang/Documents/odoo-18.0/odoo-bin \
  -c '/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf' \
  -d pda_tv01 -u pda_wms_builder,pda_wms_builder_wms \
  --test-enable --test-tags '/pda_wms_builder,/pda_wms_builder_wms' \
  --stop-after-init --no-http --log-level=test \
  --logfile /private/tmp/cc03_odoo_regression.log
```

最终日志包含 28 条 `Starting Test` 记录，测试结果汇总为 **0 failed、0 error of 28 tests**。同一日志的 `odoo.tests.stats` 行则列出 `pda_wms_builder: 32 tests`、`pda_wms_builder_wms: 6 tests`（合计 38），与最终 summary/启动记录数不一致。报告保留这三个原始口径，不把它们折算成同一个数；所有启动的测试及 summary 均无失败。此为 Odoo 测试统计输出口径差异，未发现失败用例。

CC-03 后端用例明确覆盖：

- 6 个正式 WMS Component Descriptor 及 7 类 Plugin Descriptor 可由共享服务发现。
- 两个 Page Definition 以不同 props/绑定/事件配置复用 `ProductTrackingInput`，完整 Application publish 校验引用同一组件及已注册插件。
- 未安装插件产生 `UNKNOWN_PLUGIN`；版本不兼容产生 `INCOMPATIBLE_PLUGIN_VERSION`。
- 容器子组件违反声明契约时拒绝。
- CC-02 已有 Application 生命周期、权限、发布/Runtime 服务、Descriptor/Validator 和管理视图测试同轮回归。

最终日志结尾：

```text
pda_wms_builder: 32 tests 0.49s 897 queries
pda_wms_builder_wms: 6 tests 0.06s 38 queries
0 failed, 0 error(s) of 28 tests when loading database 'pda_tv01'
```

## 4. OWL / Hoot 浏览器测试

通过真实 Odoo 8071 的 Web Unit Tests 页面分别筛选并执行目标套件：

| 套件 | 结果 | 覆盖 |
|---|---:|---|
| `@pda_wms_builder/runtime_queue` | **13/13 PASS** | Descriptor 与实现解析、组件动态渲染、事件队列 FIFO、异步 Parser 串行、变量隔离、页面切换/卸载后的迟到结果保护、异常后恢复、队列上限、全部基础 OWL 组件实际挂载和事件 |
| `@pda_wms_builder_wms/wms_extension` | **10/10 PASS** | 原六个 WMS 复合组件交互；两份页面配置复用；ProductTrackingInput serial/lot/none 清理和焦点；ProductQuantityInput 三种 tracking 的数量输入、identify/confirm、默认值与焦点；Condition 组合、数值范围 Validator；插件调用及拒绝路径 |

新增 WMS 用例的实际覆盖：

1. 同一个 `ProductTrackingInput@1.0` OWL 实现分别挂载序列号页面及批次页面配置；核对产品、输入字段展示和配置值差异。
2. 正式扩展插件行为：Required Validator、Has Value Condition、Normalize Local Action、Trim Parser、Sum Merge Strategy、Quantity Compare Strategy。
3. 将 Parser、Validator、Condition、Local Action 写入 JSON 事件配置，实际通过共享 `PdaBuilderRuntime` 的扫码事件队列路由执行，并验证 parsed event 与 state 结果绑定。
4. `projectExtensionMetadata()` 分别从 Component Descriptor 投影字段类型、默认值、枚举、绑定能力、事件参数和 I/O；从 Validator Plugin Descriptor 投影参数类型、必填和默认值。两者均验证未来 Designer 可直接消费的数据结构，没有实现 Designer UI。
5. 未安装扩展、未支持版本、不兼容 API 均拒绝解析；组件描述符存在但 OWL 实现未加载时也 fail closed。

## 5. 静态检查与数据影响

| 检查 | 结果 |
|---|---|
| `git diff --check` | PASS |
| Python `compileall`（core 与 WMS addon） | PASS |
| 新增/修改 JSON、XML 解析 | PASS |
| 目标 Odoo 后端测试 | PASS；计数口径如上披露 |
| 核心 Runtime Hoot | 13/13 PASS |
| WMS extension Hoot | 10/10 PASS |

### 5.1 关闭评审补充定向回归（2026-12-31）

- Odoo CLI 定向加载并升级 `pda_wms_builder,pda_wms_builder_wms`，执行 `TestPdaDefinitionRuntime` 和 `TestPdaBuilderWmsExtension`；结果日志：`/private/tmp/cc03_closure_targeted.log`。
- Odoo 最终 summary 为 **0 failed, 0 error(s) of 13 tests**；相同日志的 per-addon stats 为 `pda_wms_builder: 10 tests`、`pda_wms_builder_wms: 7 tests`（合计 17），与启动记录数和 summary 不一致。保留所有原始口径，不将统计差异折算或隐藏。
- 真实浏览器中 WMS Hoot 最终 **10/10 PASS**，核心 Runtime Hoot **13/13 PASS**。ProductTrackingInput 与 ProductQuantityInput 测试各有 1 条 warning log，但无测试失败或错误。
- 首轮补测暴露了 Hoot 测试 `animationFrame` 漏导入、Resolver 测试传错 node/descriptor 形状、同一用例重叠挂载，以及扫码测试未触发 `input` 更新等 fixture 问题。分别修正 import、使用真实 `type@version` node 解析、单实例顺序更新、先发送 input 再发送 Enter；最终两个套件通过。产品组件实现未因此增加 Runtime 特例。
- ProductQuantityInput JSON fixture 包含针对 `confirm.quantity` 的声明式 Number Range Validator。后端用例拒绝未知参数、错误类型和缺失 required 参数；OWL 用例覆盖合法/越界数值结果，不将前端校验当作业务事务校验。

模块升级只增加/更新 addon 声明的 Component/Plugin Descriptor 及对应模型/资产；未创建持久 Application 测试记录或写入仓储业务事实。后端配置用例为 Odoo `TransactionCase`，测试数据随事务回滚。没有执行真实入库、出库、库存或托盘业务事务。

## 6. 首轮失败及修复复测

- 后端首轮遇到两个问题：通用 Descriptor 测试把 WMS 命名空间的 OWL key 当作核心 addon 类名比较；JSON Schema 未允许 action 的可选版本字段。修复测试过滤为 core 命名空间并扩展现有 Schema 后，定向 Odoo addon 回归全部通过。
- Runtime Hoot 首轮有 1 项测试 fixture 缺少 `pageState`；Runtime 对尚未初始化的 page state 改为安全可选读取。原 CC-03 回归为 12/12；补充基础组件覆盖后核心套件 13/13。
- WMS Hoot 原套件为 6/6；本轮 ProductQuantityInput 补充后 10/10。过程中暴露的事件解析结果绑定问题由通用 Runtime 将 parser output 合并进当前 event scope 修复，并由 CC-02 Runtime 及 WMS 两个套件复测通过。
- 不将这些已修复首轮失败计作最终失败；相关回归均重新执行并通过。

## 7. 最终结论与边界

CC-03 工作包及 CC-03-SUP-01 的正式 addon 扩展、共享目录、插件拒绝路径、JSON 复用、Designer metadata 可消费性、ProductQuantityInput 三种 tracking 模式、基础/WMS 组件行为和核心 Runtime 回归均有自动化及真实 Odoo 浏览器证据。**技术验收 PASS；CC-03 按用户关闭授权正式 CLOSED。**

本 CC 没有交付 Designer UI、ORM Action 的后台管理或执行器、Custom JS 执行、真实 WMS 作业 Method、真实库存 HVR，也没有证明正式业务部署安全；这些分别归后续 CC/最终集成验收。
