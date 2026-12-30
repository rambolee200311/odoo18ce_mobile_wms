# PDA WMS Builder — TV-02 补充技术验证报告

**验证日期**：2026-12-29  
**环境**：Odoo 18 CE 非生产环境，数据库 `pda_tv01`  
**基线**：[设计基线 v1.0](../../docs/PDA_WMS_Builder_Design_Baseline_v1.0.md)、[测试主数据 v1.0](../../docs/PDA_WMS_TV_Master_Data_v1.0.md)

## 1. 最终结论

补充验收通过。真实 Odoo 浏览器完成了独立 addon 盘点页及双用户锁/旧会话验证；数据库配置的隔离 JS Validator 在实际盘点 Fact 保存路径中执行成功；TV-01 / TV-02 / 扩展 addon 共 22 项后端回归和 7 项 OWL/Hoot 浏览器测试通过。Runtime 冻结文件 SHA-256 全部与基线一致。

TV-02 已证明：**冻结 Runtime 核心后，可以用独立 addon 注册组件和插件，由 JSON 页面配置组合 UI、事件路由、脚本校验及 ORM Method 来实现新的 PDA 作业页面。** 可以进入评审后的真实 WMS Business Method 集成验证；本结论不代表当前实验 addon 可直接部署生产，也不启动 TV-03 或可视化设计器。

## 2. 验收问题逐项回答

| 验收问题 | 结论 | 依据 |
| --- | --- | --- |
| 新增业务页面是否需要修改 Runtime 核心？ | 不需要 | 新增的盘点页面位于独立 `pda_wms_builder_tv02_extension`；Runtime 冻结清单 7 个文件哈希均未变化。 |
| 新增组件和插件是否可由独立 addon 提供？ | 可以 | 独立 addon 注册 CountTicketPicker、CycleCountCapture 和 Validator / Condition / Local Action / Merge / Parser / ORM Action；由组件模块显式导入插件模块，避免只被测试直接 import 才注册。 |
| JSON 是否能发现、配置、调用新增插件？ | 已验证 | `cycle_count.json` 组合新增组件、`tv02_isolated_js`、`tv02_count_candidate`、`tv02_cycle_count_sheet`、`cycle_count`、`tv02_count_accumulate` 和 `ext.count.*`。浏览器保存链成功，Hoot 通过组件入口及 Registry 调用断言。 |
| 自定义 JS 执行能力及安全边界是否得到验证？ | 能力已验证，安全边界有明确限制 | Hoot 通过跨页面重用、参数/返回、异常恢复、无限循环超时、无 DOM/parent/odoo/Runtime、CSP 网络拒绝。此方案不是浏览器进程级隔离，不能把恶意脚本视为安全；数据库脚本限管理员审核发布。 |
| 作业锁和失效会话控制是否可靠？ | 本实验模型范围内已验证 | A/B/Admin 真实浏览器操作及 ORM 检查：占用拒绝、正常解锁、管理员强制解锁、旧 token 拒绝、Fact 不变、重新进入恢复。 |
| 是否具备进入真实 WMS Business Method 集成验证的条件？ | 具备，供评审后进入 | 当前实验确认 Runtime/Registry/JSON/ORM Action 组合可行。下一步应对选定真实业务 Method 做接口映射、权限、并发及服务端业务规则验证；不应把模拟 ORM 方法直接用于生产。 |

## 3. 独立 addon 复用及新增代码

| 代码/插件 | 注册位置 | 页面实际用途 |
| --- | --- | --- |
| `CountTicketPicker` 基础组件 | `static/src/js/cycle_count_components.js` | 选择盘点票、发出选择事件。 |
| `CycleCountCapture` 复合组件 | 同上与 `static/src/xml/cycle_count_components.xml` | 根据产品 tracking 显示 LOT/SN/数量输入与事实确认事件。 |
| `tv02_isolated_js` Validator | `static/src/js/cycle_count_plugins.js` | 校验数量并标准化 LOT；数据库 JSON 配置引用脚本 key。 |
| `tv02_count_candidate` Condition | 同上 | 以识别结果分流货位、托盘、产品、LOT 候选。 |
| `cycle_count` Local Action | 同上 | JSON 中更新页面状态、清输入、保存 token、恢复焦点。 |
| `tv02_script` Local Action | 同上 | Hoot 直接执行数据库脚本并绑定转换结果。 |
| `tv02_count_accumulate` Merge Strategy | 同上 | 组件预览已有批次数量与本次数量的合计。 |
| `tv02_cycle_count_sheet` Barcode Parser | 同上 | 解析 `CC:` 盘点票码；统一扫码输入同时复用已有 GS1 / multi-SN parser。 |
| `ext.count.*` ORM Actions | `data/action_registry.xml` | 经服务端授权和参数 schema 调用实验盘点票/事实/锁模型方法。 |
| 盘点页面 JSON | `data/pages/cycle_count.json` 及 `pda.tv02.page` | 声明布局、变量绑定、条件、Validator、动作、事件路由及 ORM 调用。 |

新插件描述包含 label、description、参数类型、required/default 等元数据，为后续属性面板提供 schema 依据；这不是可视化设计器实现。

## 4. 实际浏览器结果

### `TV-CC-02` 盘点页

该测试票有 22 条 Plan，总计划数 136。浏览器选票后扫描货位 `TV-LOC-A01`、托盘 `TV-P001`、LOT 产品 `TV-BC-LOT01`、批次 `TV-LA-01`，录入数量 2。首次保存暴露 Registry 加载缺陷并被拦截；没有生成 Fact。修复扩展入口导入后重试，数据库脚本 Validator 通过、页面显示 `Count fact saved`，Fact 实时绑定刷新；退出后页面显示 `Count lock released`。

ORM 只读核对结果：状态 `in_progress`，Plan 22 行 / 136，Fact 1 行 / 2，批次和货位/托盘均与扫描一致；锁 inactive、用户为空、token 不存在；测试产品 `stock.quant` 查询 0 行。

完整步骤见 [TV-02 补充 E2E 记录](tv02_supplementary_e2e_record.md)。关键图片：[差异高亮](screenshots/cycle_count_confirmed_variance.jpg)、[失效会话拒写](screenshots/cycle_count_stale_rejected.jpg)。

### 双用户锁

A 取得锁后，B 被拒绝；A 退出后 B 可进入并恢复 Fact；管理员强制解锁后，B 的旧会话提交被拒绝且数据库 Fact 未变化；A 可重新进入恢复已有 Fact。真实浏览器 E2E 与 Odoo ORM 锁行查询相互核对。临时账号口令未写入文件和报告。

### 最终锁核对

TV-CC-02 最后退出后的锁字段为 `active=false`、`user_id=false`、token 为空。记录状态仍为 `in_progress`，因为该票用于插件保存路径复核，没有整票确认或取消；更早的 TV-CC-01 浏览器盘点完整执行了 Fact 删除、差异展示、整票确认及终态检查。

## 5. 自动化回归与浏览器测试

### 后端回归

- Odoo 最终回归：**22 个实际启动的测试方法，0 failed，0 errors**。
- 按 `Starting Test...` 日志逐项核算：TV-01 Action Executor 9 项、TV-02 作业状态及校验 8 项、独立盘点 addon 5 项，共 22 项。
- Odoo 的 `odoo.tests.stats` 模块行显示 11 / 10 / 7（合计 28），属于包含子用例的统计口径，不能与实际启动方法数混用。
- 最新日志：`/private/tmp/pda_tv02_supplement_full_backend_final3.log`。

### OWL / Hoot

- Odoo `/web/tests`，过滤 `@pda_wms_builder_tv02_extension`：**7/7 passed**。
- 覆盖四个自定义 JS 用例、三个独立 Registry/组件用例。插件注册测试只导入复合组件入口，不再显式导入 Registry 模块，确保实际扩展导入链有效。
- 浏览器内 Hoot 的错误中包含一份早期运行的过期结果（4 通过 / 3 失败）；最终重载后的正式运行是 7/7 通过。旧结果不是最终结果，修复后已重新运行。

### 静态检查及服务状态

- `node --check`：扩展插件、扩展组件及 Hoot 文件通过。
- `python3 -m compileall`：TV-01/TV-02/扩展 Python 文件通过。
- `shasum -a 256 -c`：冻结 Runtime 7 个文件全部通过。
- Odoo 非生产服务已恢复运行于本地 8071，数据库为 `pda_tv01`。

## 6. 自定义 JS 隔离边界

当前实现将 DB 脚本数据、参数和有限事件上下文 JSON 化后传入 sandboxed opaque-origin iframe 中的 Worker。CSP 禁止连接/资源加载；Worker 与宿主页面无 DOM、`parent`、Odoo client、ORM 或完整 Runtime 引用。宿主超时清除 iframe 并终止执行；异常通过受控结果返回。浏览器测试确认正常返回、跨页面重用、参数映射、转换结果、抛错后恢复、无限循环结束和网络请求拒绝。

这不是浏览器漏洞对抗或操作系统进程级隔离。数据库自定义 JS 仍属于执行代码。进入可视化配置阶段前，应限制为管理员审核/发布的可信脚本；若需让普通用户输入不可信脚本，必须采用更强的独立执行隔离和安全审查，当前方案不能满足该用途。

## 7. Runtime 冻结和缺陷修复

- 无 Git 元数据，使用 [`runtime_core_freeze_baseline.sha256`](runtime_core_freeze_baseline.sha256) 作为文件冻结基线。
- 独立扩展阶段 7 个 Runtime 文件哈希全部保持一致，详见 [Runtime 核心检查报告](runtime_core_diff_report.md)。
- 修复内容只在扩展 addon：CycleCountCapture 组件模块增加对本插件文件的显式 import；测试删除对插件文件的显式 import，以验证组件入口加载 Registry。
- 页面配置改用新增 `tv02_isolated_js` Validator，真实 UI 保存通过。首个失败明确记录为缺陷修复过程，不计入最终通过结果。

## 8. 限制及阶段决定

- 盘点事实是实验模型数据，不代表真实盘点库存调整；测试商品量为 0，`stock.quant` 未改变。
- 未连接物理扫描设备或摄像头；浏览器中使用测试条码键入后按 Enter。
- 无 Git 提交差异；冻结检查使用哈希证据。
- 自定义 JS 只适合可信脚本，不能宣称对抗恶意脚本安全。
- 已具备开始评审真实 WMS ORM Method 接口集成的技术条件；真实库存方法、生产权限/并发和配置发布治理需在该阶段单独确认。

**阶段结论：TV-02 补充验收通过，TV-02 结束并等待评审；不启动 TV-03，不开发可视化设计器。**
