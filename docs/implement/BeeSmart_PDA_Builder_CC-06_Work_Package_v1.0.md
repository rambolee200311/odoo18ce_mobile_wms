# BeeSmart PDA Builder CC-06 Work Package v1.0

| 项目 | 内容 |
|---|---|
| 状态 | **Draft for review — Not authorized for implementation** |
| 目标 CC | CC-06 — JS Library、预览隔离、脚本调试和安全边界 |
| 基线 | 冻结 SRS v1.1、TDD v1.1、Technical Decision Log v1.1、Design Traceability v1.1、Approved Implementation Plan v1.0、CC-05 已关闭产品形态 |
| 前置 CC | CC-01 至 CC-05 均为 CLOSED — PASS；CC-05 Workspace、Application Designer、Page Designer 形态已冻结 |
| 需求追溯 | `JS-001..008`、`RUN-009`、`RUN-012`、`SEC-001/004/008`、`NFR-008`；端到端关联 `AT-02`、`AT-11`、`AT-12`、`AT-13` |
| 目标环境（仅未来经授权实施时） | 本机 Odoo `8071`、PostgreSQL `127.0.0.1:5555`、数据库 `pda_tv01`；遵守仓库 `AGENTS.md` |

## 1. 目标

在 CC-01 至 CC-05 已有配置、Runtime、事件队列、Script Asset、审计、ORM Action Executor 和 Builder 的基础上，交付可信脚本编辑及版本管理、Mock Action、授权非生产业务测试、变量/事件/动作诊断。三种模式共用既有 OWL Runtime 和唯一 Page Definition JSON，并由服务端按当前用户、Application、Action 和环境配置决定允许执行的能力。

CC-06 增加调试及执行能力，不改变 CC-05 已冻结的产品信息架构。管理员仍在当前 Builder 的上下文中打开脚本编辑、测试和诊断工具；这些能力采用面板、对话框或预览区扩展实现，返回后恢复当前 Application、Page、草稿、选中组件、Inspector 页签及滚动位置。

## 2. 已有基础及待补齐差距

| 资产/基线 | 已有能力 | CC-06 的处理 |
|---|---|---|
| `pda.wms.builder.script.asset`（`models/script_asset.py`） | 有 inline/library 类型、输入/输出 schema、timeout、revision、review state、checksum、审计及引用索引；改代码会使当前记录 revision 加一并回到 draft。 | 复用现有资产和审计。实现 SRS 要求的不可变已审核 revision、启用/停用和安全的版本选择/回滚语义；不另建一套 Library 目录或脚本权限体系。当前模型没有独立 active 字段，也没有保留每个已审核 revision 的不可变源码快照，实施时需补足此差距。 |
| CC-02 Runtime / Event Queue | 通用 OWL 渲染、`app/page/context/state/event/result` 变量域、事件串行队列、Parser/事件运行入口及生命周期保护。 | 继续复用现有队列、上下文和 Renderer；仅增加模式策略、受控脚本运行和调试事件钩子，不另建 Runtime 或事件引擎。 |
| CC-03 Component/Plugin Descriptor、Registry、Resolver | 组件和插件元数据驱动发现与执行。 | Inline JS 编辑器作为已有 Designer 属性/事件配置的元数据扩展，字段仍序列化进唯一 Page Definition JSON；不得为 CC-06 增加一套页面 Schema 或重做通用属性面板。 |
| CC-04 ORM Action Definition / Executor | 登记 Action、参数及结果契约、当前操作用户 ORM 环境执行、服务端引用和实时授权检查。 | 复用 Executor。Mock 必须在受控模式服务端截断真实执行路径；真实测试仍经过原 Executor 和 Odoo 权限，不增加业务权限引擎。 |
| CC-05 Workspace / Application Designer / Page Designer / UI Preview | 三层 Builder、实际纯 UI Preview、资源入口及设计上下文恢复；纯 UI Preview 已 fail closed。 | 保持三层页面的信息架构、布局、视觉层级和交互结构不变；在已有入口中加入模式选择、脚本编辑/测试、变量和事件调试。纯 UI Preview 继续保持现有无 Action、无 JS/插件副作用的行为。 |
| TV-02 `custom_js_sandbox.js` 及安全测试 | 可信脚本的受限 JSON 输入、Worker/CSP、异常和超时行为已有验证。 | 迁移并扩展至正式产品回归；Worker/CSP 仅为受审可信脚本的执行约束，不宣称能隔离恶意作者或形成进程级安全边界。 |

本表为源码基线摘要；获准实施后仍须先检查当前分支和相应实现，不把 TV 实验 addon 作为正式模块依赖。

Implementation Plan 在 CC-06 前置中提到 CC-05 的“调试 UI”，按 CC-05 实际交付和本次明确的范围，将其理解为现有 Builder/Preview 中可承载调试工具的界面入口；变量快照、事件追踪、Action 诊断和 JS 错误调试功能由 CC-06 实现，不视为 CC-05 未完成项，也不据此重开 CC-05。

## 3. 实施范围

### 3.1 Inline JS 与 JS Library

- 支持两种正式脚本用法：页面/事件内嵌 JS 与可跨页面/应用引用的 JS Library。二者都能声明用途、输入参数、有限上下文、输出契约、超时和错误处理，并遵守相同的审核、安全和执行策略。
- Inline 编辑入口放在现有 Page Designer 的组件/事件属性上下文中；保存到同一个 Application 草稿及 Page Definition JSON。Library 从现有公共资源入口创建、编辑、复制、查看引用、测试和管理。编辑或测试返回后恢复 Page Designer 上下文。
- 避免双重事实来源：inline 正文以冻结配置协议指定的 Page Definition 表达为准；若复用 Script Asset 提供审核、哈希、版本或审计信息，必须以稳定引用/内容校验关联，不能再维护一份可独立编辑且与 Page JSON 不同步的 inline 正文。Library 正文由 Script Asset 持有。任何物理模型细节不得形成第二套 Designer 配置语言。
- 完成脚本 revision 生命周期：未审核内容可编辑；审核通过后引用精确、不可变的已审核版本；修改代码或输入/输出契约产生新的 Draft revision，不覆盖已审核版本；回滚是选择已审核旧 revision 供后续草稿/发布使用，不改写历史 Application 发布快照或软件代码。
- 增加明确的停用状态。停用或撤销发布的脚本必须在下一次调用时被服务端实时拒绝，包括旧 Application 发布版本中的引用；操作前显示受影响引用。脚本版本固定不得绕过安全停用。删除继续遵守既有保护规则。
- 审核操作沿用 TD-039 的单一可信 PDA Builder Administrator 管理边界，不增加作者、审核者、脚本执行者等细粒度 Builder 角色。未审核脚本不能进入发布 Application 的有效执行链。
- 提供脚本测试入口：使用结构化测试输入运行所选 approved revision 或当前 Draft 的安全测试副本，展示结构化返回、错误类别、耗时及超时结果。测试入口不得执行 ORM Action，除非显式处在下述“授权环境真实业务测试”模式；JS-008 对测试样例/结果留存保持 Should 优先级。

### 3.2 三种预览/测试模式

三种模式由既有 Builder 入口选择，使用同一 Renderer 和事件队列；模式之间不复用可写会话、Action mock 或脚本执行凭证。

| 模式 | 行为和许可 | 必须禁止 |
|---|---|---|
| **纯 UI Preview** | 延续 CC-05 已实现行为。渲染当前 JSON 和组件布局，显示样例变量及安全的 UI 输入状态；显著显示纯 UI 标识。 | 不调用 ORM/RPC、ORM Action、业务 Validate/Cancel、Parser/Condition/Local Action/JS 等会改变或派生业务结果的执行路径；不产生真实业务写入。触发被禁用事件时显示清楚的禁用反馈。 |
| **Mock Action Test** | 在隔离的调试会话中运行同一事件路由、Validator、Condition、已审核 JS 及纯本地状态更新。为页面实际引用的 ORM Action 提供测试者配置/选择的 JSON mock 返回值；可重复使用测试输入和 mock 结果。显示 `Mock` 标识及结果来源。 | 真实 ORM Action/RPC、业务 Method、Validate/Cancel、真实业务读取/写入一律不触发。禁止因 Mock 缺失、错误或超时而回退到真实执行。 |
| **授权环境真实业务测试** | 仅在服务端明确标记并允许的非生产环境开放。运行页面实际引用且有效的 ORM Action，使用当前 Odoo 用户 ORM 环境，保留 Application 使用授权、Action 引用、Action/Script 启用状态、ACL、Record Rules 和业务 Method 检查。清楚显示数据库/环境提示和真实调用标识，进入前由用户明确选择此模式。 | 生产环境一律拒绝该模式；不得使用 `sudo` 绕过业务权限；不得由浏览器提交一个 `mode=test` 等参数自行授予能力；不得绕过 CC-04 Executor 或任意调用 `model.method`。纯 UI/Mock 的失效、遗漏或错误请求不得降级为真实调用。 |

- 模式和环境能力由服务端配置/会话上下文确定；若现有产品代码尚无环境标记，CC-06 只补一个服务端非生产环境 allowlist/profile 检查，不建设通用环境管理系统。浏览器的标签、按钮隐藏和请求参数不是授权边界。模式切换需结束旧调试会话并清除其临时 mock、变量和 trace，不能把旧模式凭证带入新模式。
- 真实测试模式是正式平台通用能力，不是 WMS 业务流程实现。CC-06 使用已登记、适于测试的非生产 Action 验证通道；真实入库、出库及库存业务旅程仍属后续 CC-08/CC-09，不在此处模拟或宣称通过。
- 已授权真实测试可能对非生产数据库执行实际 ORM 写入；UI 必须在调用前明确显示这一事实、目标环境和当前模式。该模式不得在没有服务端授权配置的环境启用。

### 3.3 变量查看、事件追踪与脚本调试

- 从现有 Preview/测试入口打开临时调试抽屉或视图，不改变 CC-05 的三栏主界面。提供变量快照，可按 `app`、`page`、`context`、`state`、`event`、`result` 及路径查看当前值和类型；限制为当前调试会话和当前授权 Application。
- 提供有序事件追踪：事件来源/组件/事件名、Validator/Condition/Local Action/Script/ORM Action 的配置步骤、开始结束时间/耗时、通过/跳过/失败结果及关联错误标识。异步步骤顺序与 CC-02 串行事件队列一致。
- ORM Action 步骤展示已登记 Action key、脱敏后的参数摘要、返回摘要/绑定位置、耗时和安全错误；绝不显示密码、token、会话凭证、服务端密钥或无权查看的业务字段。
- JS 步骤展示脚本资产/Library revision 或 inline 内容哈希、输入摘要、输出摘要、耗时、异常类别及超时/隔离结果。调试器提供可定位的脚本错误信息，不展示内部 traceback、宿主对象或未授权数据。
- 变量、事件和 Action 数据使用同一脱敏策略；对不可展示值明确标记为已隐藏，不通过调试接口提供额外读取权限。普通 PDA 操作用户不能打开 Builder 调试视图；仍使用现有可信 Builder Administrator 配置边界。
- Trace 默认只存在于受控调试会话和必要的脱敏审计事件中；不得无依据持久化完整业务 payload。关闭、超时或切换模式后释放临时 trace 和 mock state。
- 脚本或事件失败后终止当前事件剩余步骤，返回安全错误并恢复 Runtime 可操作状态；不得自动重放已执行的 ORM 写入。不得因调试模式绕开业务异常、事务边界或并发锁。

### 3.4 可信 JS 执行边界

- 仅运行授权、已审核且当前 active 的受信脚本。Inline 与 Library 共用 Runner、输入输出 JSON 校验、timeout、异常转换和审核状态检查。
- 使用 TDD/TV-02 验证过的 Worker/CSP/opaque-origin 等机制及有限 JSON 接口；禁止 DOM、ORM、Odoo RPC、宿主 Runtime 对象、未授权网络、localStorage 及任意宿主能力访问。脚本只返回结构化结果；宿主验证可写入的变量路径和允许的已登记 Action 引用后再应用结果。
- 超时、语法错误、输入/输出 schema 失败、脚本停用或版本不一致均 fail closed；事件后续业务步骤不执行，错误通过受控消息/关联 ID 展示。
- 文档、代码和 UI 不得称 Worker/CSP 为可抵御恶意作者的完整安全沙箱。若产品威胁模型变化为需要运行不可信作者脚本，应提交独立安全设计评审，不在 CC-06 默默扩大承诺。

## 4. 主要交付物

1. 完成的 Inline JS / JS Library 编辑、审核、版本、停用、引用和测试操作，并复用现有 Script Asset/审计/引用机制。
2. 页面事件中的 Inline 编辑器扩展，保存后仍修改同一 Application 草稿及 Page Definition JSON；公共 JS Library 管理入口保留 Designer 上下文。
3. 同一 Runtime 的纯 UI、Mock、授权非生产真实业务测试三种隔离模式，以及服务器侧模式和环境门禁。
4. 变量查看、事件路由追踪、ORM Action 参数/结果摘要和 JS 错误诊断能力。
5. Python/OWL/Hoot 自动化测试、组件/服务集成测试、必要浏览器验证和安全边界结果。
6. `docs/implement/BeeSmart_PDA_Builder_CC-06_ATR_v1.0.md`、`docs/implement/BeeSmart_PDA_Builder_CC-06_IHR_v1.0.md`，以及本 CC 的独立测试截图/记录；这些是未来 CC 关闭所需交付物。

## 5. 不在 CC-06 范围

- 不修改、扩展或重新设计 CC-05 已冻结的 Workspace、Application Designer、Page Designer 信息架构、布局、视觉层级或主导航；仅可在原有资源入口、Preview 区或上下文面板中加入 CC-06 能力。
- 不重建 CC-01 至 CC-04 的 Application/JSON/Validator/Registry/Runtime/Event Queue/ORM Action/权限体系，不创建第二套 Designer JSON、脚本 Runtime、事件队列或业务权限引擎。
- 不新增 Builder 管理角色、组件级权限、Action ACL 矩阵、复杂审批工作流或 BPM。
- 不实现具体 WMS 页面、Plan/Fact 规则、入库/出库/盘点业务流程或真实仓库交易验收；不替代 CC-08 业务集成及 CC-09 完整人工 HVR/UAT 交接。
- 不在生产环境执行真实业务测试；不创建新的 PostgreSQL/Odoo 实例、数据库或端口；不安装无关模块；不调整主数据来让测试通过。
- 不执行新的 TV 阶段，不开发多版本软件 Runtime，不实现恶意用户脚本托管、离线运行、版本发布管理系统或无需审核的 eval/任意代码入口。
- 不改变 SRS/TDD 的需求含义或优先级；特别是 `JS-008`、`NFR-008` 保持 Should。

## 6. 验收标准

| 编号 | 验收条件 | 优先级/追溯 |
|---|---|---|
| CC06-01 | Inline 与 Library 都能配置参数、有限上下文、结果及错误处理；编辑/事件绑定仍落入同一 Page Definition JSON 协议；两种来源共用审核与执行安全策略。 | Must；JS-001..004 |
| CC06-02 | 已审核 revision 内容不可变；编辑生成新 Draft；发布 Page 固定引用经审核 revision；停用/撤权立即阻止新执行并展示受影响引用；旧版本选择/回滚不改写旧 App Snapshot 或代码版本。 | Must；JS-002/007、APP-版本基线 |
| CC06-03 | 正常返回、参数/结果绑定、跨页 Library 复用、校验/转换用途、异常、非法输出、超时都通过自动化测试；脚本失败后 Runtime 可继续使用且不自动重放写入。 | Must；JS-003/004、SEC-004/008 |
| CC06-04 | 纯 UI Preview 延续 CC-05 的安全行为：实际组件仍可渲染，但不执行 Parser、Validator、Condition、Local Action、Script 或 ORM Action 等配置行为处理器；触发写入/Validate 没有进入 ORM Executor，界面给出纯 UI 禁用反馈。 | Must；RUN-009、AT-02/12 |
| CC06-05 | Mock 能执行受控事件链并返回配置的 Mock 结果；浏览器、服务端和日志均证明真实 ORM/RPC/业务写入未触发；Mock 缺失或失败时 fail closed。 | Must；RUN-009、NFR-008 |
| CC06-06 | 真实测试模式仅在服务端授权的非生产环境进入，界面清楚显示环境；使用当前 Odoo 用户和 CC-04 Action Executor；生产、未授权 Application、未引用/停用 Action、无业务权限及非法参数均被拒绝。 | Must；RUN-009、SEC-001、ORM-001..008 |
| CC06-07 | Builder Administrator 可在调试会话查看变量域、事件步骤/路由、Action 参数与结果摘要、JS 错误/耗时；普通用户不能访问，敏感值及无权业务数据已脱敏。 | Must；RUN-012、AT-13、SEC-008 |
| CC06-08 | DOM、ORM/RPC、宿主 Runtime、未授权网络及 localStorage 访问被拒；Worker/CSP/timeout 能中断超时脚本；脚本返回值不能任意调用 Action 或写任意 state 路径。 | Must；JS-005/006、SEC-004 |
| CC06-09 | Inline/Library 测试输入和结果可按授权范围留存/重复使用且不造成真实库存写入；如不能满足，应在 ATR 单列 Should 缺口，不提升成 Must，也不得把预期写成已完成。 | Should；JS-008、NFR-008 |
| CC06-10 | 三种能力在 CC-05 当前产品形态内可达；打开/关闭编辑、测试或调试工具后，原页面草稿、Application/Page、选中项及 Inspector 状态保持；未更改冻结的主布局。 | Must；PAGE 基线、UI/UX Design v1.0 |

CC-06 技术验收必须区分 Must 与 Should。自动化通过不等于完整 WMS HVR 或业务用户 UAT；CC-09 的 HVR/UAT 计划不因本 CC 改变。

## 7. 测试计划

### 7.1 自动化与组件/服务集成

- Script Asset：普通用户拒绝管理；未审核发布拒绝；审核通过后快照不可变；改代码/schema/timeout 创建新 draft；停用立即阻断；旧 approved revision 可安全选用；引用列表与审计更新正确。
- Runner：Inline/Library 参数和返回 schema、跨页面复用、纯转换、校验、异常、超时、非法 JSON、过大输入及 Worker 中断；失败后再执行一个普通 Runtime 事件确认队列已恢复。
- 模式策略：分别证明纯 UI、Mock、授权测试服务端执行路径隔离；强制伪造浏览器 mode/environment 参数、重放旧 token、缺少 mock、切换已过期会话均拒绝或 fail closed。
- Mock：同一事件链中 Validator、Condition、JS、Local Action 与 Mock ORM Action 顺序及结果绑定正确；所有触发不调用真实 ORM Action Executor/RPC。
- Authorized test：在获准非生产 Odoo 环境使用已登记且安全的测试 Action 核对当前用户 ACL/Record Rules、Application/页面 Action 引用、Action active/revocation、服务器环境标记及真实返回/事务；不以测试方法替代 CC-08/09 WMS 业务验证。
- Diagnostics：变量域和跨事件状态、串行步骤顺序、Action 参数/返回、JS 错误/耗时、不同角色与脱敏；断言日志和响应中无密码/token、内部 traceback 和不授权字段。
- UI：上下文资源编辑返回、模式显著标识、Debug 抽屉开关与 Builder 页面状态保留；验证 CC-05 原页面主要布局与信息架构无回归。
- 在适用时执行已有 CC-01..05 自动化和 Hoot 回归；ATR 列出实际命令、数据库、模块版本、真实用例数、失败及重跑，不重复声称未运行的测试。

### 7.2 Codex 浏览器验证

浏览器验证限定于 Builder 及脚本测试功能：编辑并测试 inline 脚本、创建/审核/复用/停用 Library、运行 Mock Action 流程、查看变量/事件/Action/JS trace、尝试越权/生产/失效模式请求并观察拒绝。授权真实业务测试仅在符合 AGENTS 的已核验非生产配置下使用安全测试 Action；不得为了 HVR 创建数据库、调整基础主数据或运行真实 WMS 单据流程。截图记录实际模式标识和结果，不以原型或静态源码代替浏览器证据。

完整真实入库、出库、作业锁与恢复、多货主场景的人工验收由后续 CC-09 集中完成。

## 8. 执行边界与偏差处理

- 本文当前为 **Draft for review — Not authorized for implementation**，不授权修改代码、升级模块或连接 Odoo 环境。实施须待用户明确授权并确认本工作包基线。
- 获批实施前重新核对 `AGENTS.md`、批准的 Implementation Plan、SRS/TDD 和 CC-01..05 源码/证据；只使用现有 `127.0.0.1:5555 / pda_tv01 / 8071`。不访问 `55432`，不新建数据库/端口，不直接操作 PostgreSQL。
- 如发现冻结 TDD、Script Asset 现状和唯一 JSON 协议之间有无法同时满足的冲突，先记录实际源码、需求条款、影响和最小选项，提交评审；不得擅自建设第二套配置、放宽脚本安全或改动 CC-05 冻结界面。
- 后续实施按本项目规范交付独立 ATR、IHR；浏览器/测试证据和未验证项如实记录。技术 PASS 不代表业务用户 UAT。

## 9. 评审状态

本工作包仅供评审。评审通过并收到明确实施授权后方可启动 CC-06；当前不实施、不升级模块、不运行测试、不启动新的 TV。
