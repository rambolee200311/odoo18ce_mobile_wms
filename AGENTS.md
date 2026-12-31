# BeeSmart PDA Builder 项目协作规范

本文件适用于本仓库的所有工作。具体任务指令可以进一步收窄范围；未经用户明确授权，不得扩大本文件允许的环境或数据操作。

## 1. 项目状态与基线

- 正式产品名称为 **BeeSmart PDA Builder**，服务于 BeeSmart 3PL ERP 多货主移动仓储作业，技术平台为 Odoo 18 CE / OWL。
- TV-01、TV-02（含补充验证）和 TV-03 的技术验证已完成。TV PASS 不等于正式产品验收或业务用户 UAT 签署。保留 TV 源码、报告、测试记录、截图及历史证据；不得将实验 addon 当作正式产品直接安装。
- CC-01、CC-02、CC-03（含补充交付）和 CC-04 已 CLOSED — PASS。CC-05 尚未启动；当前允许进行产品 UI/UX 设计，但这不构成 CC-05 工程实施授权。
- 需求基线为 `docs/design/BeeSmart_PDA_Builder_SRS_v1.1.md`；技术基线为 `docs/design/BeeSmart_PDA_Builder_TDD_v1.1.md`、`BeeSmart_PDA_Builder_Technical_Decision_Log_v1.1.md` 和 `BeeSmart_PDA_Builder_Design_Traceability_v1.1.md`。TD-039 是已批准的权限简化补充，覆盖上述基线中冲突的细分 Builder/Action 角色描述；不改变业务需求编号、优先级和范围。实施前以仓库实际文件及其状态为准。
- Implementation Plan、CC 工作包及验收报告须放在 `docs/implement/`；最终人工验证记录 HVR 放在 `docs/hvr/`；需求与技术设计文档放在 `docs/design/`。不得把计划、预期结果写成已实施证据。
- 当前正式实施顺序以经评审批准的 Implementation Plan 和明确的 CC 任务为准。状态仍为“草案/待评审”的文档不构成实施批准；不要仅因本仓库已有计划文件就启动 CC。
- 不新增 TV 阶段，不擅自扩大冻结范围。若发现实质性需求、业务或架构问题，记录依据和影响并提交评审；未经批准不得改变基线。
- 自研模块作者公司使用 `beesmart group`，作者使用 `lijianqiang`（沿用 Contract 项目规范）。正式 addon 名称、依赖和拆分以已批准的 Implementation Plan 为准。

## 2. 仓库、Git 和敏感信息

- 仓库 URL、目录、remote、默认分支及正式 addon 清单以当前工作区实际配置为准。首次正式实施前核验，不猜测、不套用 Contract 仓库地址。
- 不保存 Token、密码、SSH 私钥、会话令牌、数据库凭证、真实业务敏感数据或个人本地密钥配置；通过 `.gitignore` 排除合适的本地文件。
- 保留历史设计、TV、CC 和测试证据；不得擅自删除用户修改、清理历史记录、重写 Git 历史、提交、推送或发布 Tag。只有用户明确要求时才进行 Git 发布操作。

## 3. Odoo 测试环境与数据安全（强制）

- 默认测试环境为本机 PostgreSQL `127.0.0.1:5555`（角色 `odoo`）、数据库 `pda_tv01` 和 Odoo HTTP `http://127.0.0.1:8071`。Odoo 使用 `/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf`；凭证只保存在该仓库外的受限权限配置文件中，不复制到文档、脚本或 Git。所有测试和 Odoo shell 操作均以该配置为准。
- PostgreSQL `127.0.0.1:55432` 是迁移保留的历史源实例，包含迁移前 `pda_tv01` 及其源 Filestore。不得将其用于当前开发、不得停止或删除源数据；如需后续清理，必须另获明确授权。历史 TV 报告和命令记录保留原样，不将历史端口改写成当前环境。
- 每次执行前核对 Odoo 实际配置、进程、目标数据库和 addons 路径。禁止使用 Contract 项目的 `odoo18ce_contract` 或 8070 服务作为本项目默认环境。
- 不为 TV、CC 或测试场景新建数据库；不得擅自删除此前误建或遗留的数据库。备份、恢复或其他数据库管理只能按用户明确授权和 Odoo 官方管理流程执行。本次已授权迁移的记录见 `docs/implement/BeeSmart_PDA_Builder_Test_Environment_Migration_Report_v1.0.md`。
- 复用现有业务模块与测试主数据。只安装当前批准任务实际需要的模块及其真实依赖；不为复用业务 Method 而恢复整套旧 PDA 应用，也不安装与当前任务无关的模块。
- 未经明确授权，不修改 Docker/Compose、服务启动配置、端口、数据库连接配置，不重建或替换容器，不访问生产环境。涉及 Docker 时先阅读 `odoo-docker-dev` Skill 和本项目实际开发指南；不得照搬 Contract 项目的 Compose 路径。
- 不硬编码 ngrok 或其他公网隧道地址；新增公网暴露须单独取得授权。

### 3.1 数据库访问规范（强制）

- **永远禁止直接操作 PostgreSQL。** 所有数据库查询、检查、准备、修改及测试数据清理都通过 Odoo ORM 完成。命令行数据操作使用 `odoo-bin shell` 并显式指定经核验的目标数据库。
- 禁止 `psql`、`psycopg2`、直接数据库连接以及 `env.cr.execute()` 等绕过 ORM 的方式，包括只读 SQL。
- 只读检查不得提交事务。写操作必须符合当前任务授权、Odoo 权限和业务约束。
- 不得因测试、性能分析或排障绕过上述规则。

### 3.2 测试主数据规范（强制）

- 复用 TV-02/03 建立的货主、产品、tracking、LOT/SN、仓库、货位、托盘和测试用户；依据 `docs/PDA_WMS_TV_Master_Data_v1.0.md`、初始化脚本及 ORM 实际核验结果，不猜记录 ID。
- 正式实施前确认主数据基线；不得重新初始化覆盖已有记录或调整基础数据来换取测试通过。
- 未经具体授权，不新增、删除或修改主数据、用户权限和基础配置。已确认授权的测试用户/登录操作仅限其授权范围，不代表可任意修改权限或主数据。
- 可在授权范围内创建必要的真实业务测试单据和事实，保留测试历史。清理只限明确创建且核对归属的数据。
- 如果必须补充主数据，说明具体记录类型、用途和原因，等待授权后再执行。

## 4. 核心架构原则（强制）

**能抽象的组件化，能配置的配置化，难以抽象的 JS 化，业务事务 ORM 化。**

- 不追求 100% 无代码；成功标准是 Runtime 核心不含业务专用分支、组件可复用、Application 可独立发布。
- 页面是设计单元，组件是复用单元，Application 是交付单元，Runtime 是共享运行底座。
- 一个货主可拥有独立 PDA Application，配置菜单、页面、标签解析、Plan/Fact、JS 和 ORM Action；不要求一个货主一个数据库或一个物理 addon。
- Designer 与 Runtime 使用唯一 Page Definition JSON。组件、插件和 ORM Action 元数据驱动发现、属性/事件/参数配置及变量绑定；不得建立第二种 Designer 配置语言。
- 保持 Odoo 18 CE / OWL 路线，不引入 AMIS、Vue 或 React Runtime 替代现有运行底座。
- Runtime 不依赖具体 WMS 模型或 `stock_barcode`。业务 addon 自身的必需依赖依据实际 manifest 和调用链处理。
- 数据采集、货物绑定、空间转移、货物提取、交接确认是非穷尽且可组合的交互参考，不是固定枚举、数据模型、Controller 或五套作业引擎。
- 不建设统一 Fact 表、强制 Adapter Framework、通用 BPM、离线写入或多版本软件 Runtime。
- 可以直接复用、完善或新增现有业务模块的 ORM Method；仅在需要时增加独立 Integration addon。改动业务 Method 必须有针对性回归；Runtime 核心保持通用不等于禁止修改业务 addon。
- 不将 TV 实验模型、方法名称或实验操作顺序直接固化为正式业务规范。

### 4.1 通用工具产品建设原则（强制）

BeeSmart PDA Builder 是面向可信管理员的通用低代码开发工作台，不是传统 Odoo 业务管理模块。

- 产品设计以管理员构建、调试和交付 Application 的效率、灵活性与操作体验为首要目标；交互参考成熟 Builder 工具，包括 eh_board 的可用交互思路，但遵守代码许可证边界。
- 平台提供通用能力，不替 Application 开发者规定作业流程、业务规则或 Plan/Fact 结构。
- 充分使用 Odoo ORM、ACL、Record Rules、事务和业务 Method；不重复建设 ORM、业务校验、库存规则或第二套业务权限引擎。
- 能组件化的组件化，能配置化的配置化，难以抽象的 JS 化，业务事务 ORM 化。
- 不追求过度抽象、过度配置、过度权限控制或理论上的架构完备性；新增机制必须对应明确的实际使用价值。
- 技术自动化测试通过只是技术验收，不代表 Builder 的产品目标或真实业务用户 UAT 已完成。最终评价是可信管理员能否简单、快速、灵活地构建并交付不同货主的 PDA WMS Application。

### 4.2 Builder 与 Runtime 权限边界（强制）

- Builder 管理采用单一 `PDA Builder Administrator` Odoo 组，统一管理 Application、Menu、Page、Component/Plugin 元数据、ORM Action、JS Library、配置审核及发布。不得再按页面/组件/Action/脚本功能拆分多个 Builder 管理角色，也不建设组件级权限矩阵。
- Builder 管理权限不自动授予任何 PDA Application 的运行权限。Runtime 仍按 Application 的授权用户/公司/适用范围检查当前用户；菜单隐藏不是授权边界。
- Runtime ORM Action 只从服务端已登记的 Action Definition 调用，并且必须是当前已授权发布版本、当前 Page JSON 实际引用的 Action。Action 参数/结果契约、可信 Method 登记、事务边界、异常脱敏与审计仍保留。
- Action 不再叠加 Action 级用户组或公司授权策略。业务记录访问由当前操作用户的 ORM 环境、ACL、Record Rules 和被调用业务 Method 负责；平台不复制业务授权逻辑。
- 可信 Method 目录用于限定可调用实现来源和登记过的 Model/Method，并约束调用形态、事务及测试属性；它不是第二套业务角色/记录权限引擎。管理员登记不要求每个 Method 新增代码级 Registry 或 Adapter。
- JS 脚本的审核状态、安全边界和审计仍保留；作者/审核不拆成独立 Builder 角色，由统一 Builder Administrator 管理。

## 5. 配置、发布和安全（强制）

- Application 草稿 JSON 是唯一可变配置来源；发布生成不可变快照；引用索引是可重建的派生数据。不要重复保存同一菜单/页面版本并引入双向同步。
- Application 独立发布和回滚只涉及配置版本，不回滚 addon 软件代码。发布/回滚不得破坏其他 Application、进行中的作业或已确认 Fact。
- 配置版本隔离不冻结安全授权；每次执行都实时检查当前用户、Application 范围、业务访问权限、Action 启用状态及安全策略。
- ORM Action 由授权管理员管理。页面只引用已登记 Action，不允许任意 `model.method` 或任意 RPC。Executor 默认使用当前用户权限，不以 `sudo` 绕过业务约束。
- 内嵌 JS 与 JS Library 遵循同一授权、审核、测试和执行边界。只允许可信且经审查的脚本；脚本不直接访问 DOM、宿主 Runtime、ORM 或未授权网络。Worker/CSP 不能被描述为抵御恶意代码的进程级安全沙箱。
- 纯 UI 预览和模拟动作测试不得写入真实业务数据；授权真实业务测试只在核验过的测试环境执行，并向操作者明确显示环境。
- 日志、调试器和错误提示必须脱敏，不输出密码、token、内部密钥或越权业务数据。

## 6. WMS 业务和交互规则（强制）

- Plan、Fact、Compare、Validate 的来源、维度和行为分别绑定真实业务 Method；不强制统一模型、持久化结构或 Method 签名。
- 典型入库验收 Plan 为 `world.depot.inbound.order`，Fact 为 `stock.picking` 及其真实作业明细。托盘货物绑定 Plan 为 `stock.picking`，Fact 由业务 Method 写入/重构真实 `stock.move.line`。实际关系以已核验业务源码和流程为准；TV-03 的过账后绑定实验不能被当作固定正式业务流程。
- 托盘和非托盘作业共用 Runtime。托盘不是所有作业的必需对象；标签格式、扫描顺序和页面交互可按 Application/货主配置。
- 产品追踪方式支持 `serial`、`lot`、`none`。每条 SN 数量为 1，重复 SN 必须拒绝，多 SN 批次必须全成全败。只有业务计划明确给出 SN 清单且要求一致性时，才拒绝计划外 SN。
- 已确认作业明细即时通过 ORM 保存。Validate 是整票最终业务检查和确认，不是首次保存。数据库中的真实业务记录是已确认 Fact 的唯一可信来源。
- 有未确认输入时禁止切换任何作业对象，包括产品。必须先确认并成功保存或由用户显式清除；不可因扫入新对象而静默丢弃输入。已保存 Fact 不得因上下文重置被删除。
- 作业锁覆盖单据生命周期；正常退出、成功 Validate/Cancel 后释放。刷新和异常退出支持恢复；授权主管强制解锁后旧会话失效。锁校验和业务写入必须受同一事务/并发保护。
- 入库验货与上架、出库下架与查验及离仓/发运等独立业务节点须分别确认并留痕。页面导航不能代替业务确认；实际节点由源码确认。
- PDA 页面应围绕现场流程设计，优先连续扫码、自动聚焦/焦点恢复、清楚反馈、少输入和少点击，不要把数据库字段直接堆到页面。
- Plan/Fact 差异需清晰呈现；是否阻断 Validate 由实际业务规则决定。不得为通过测试放宽业务约束。
- 支持配置声音、振动和视觉反馈；设备不支持时至少保留有效视觉反馈。

## 7. 代码和国际化规范（强制）

- 自研 Python、JavaScript、XML 和测试代码包含必要且有意义的中文注释，说明业务规则、设计意图及关键约束；不要为形式增加无意义注释。
- UI 英文为基础语言，通过 Odoo i18n 和可翻译配置支持简体中文、荷兰语；不要把多语言文案硬编码在不可翻译逻辑中。
- 不修改第三方源码以满足注释或国际化要求。
- 复用 TV 资产和 Odoo 能力前核验真实源码、接口、manifest 依赖、权限、事务及许可证。未经许可审核不得复制 `eh_board` 的 OPL-1 代码。

## 8. 开发、验证和报告（强制）

- 按冻结 SRS、冻结 TDD、已批准 Implementation Plan 和当前 CC 工作包执行。每个 CC 都要有范围、前置依赖、交付物、需求追溯、自动化/组件集成测试和完成标准。
- 中间 CC 以自动化测试和组件/服务集成测试为完成依据；完整业务人工 HVR 集中安排在最终集成 CC，不要求用户逐个验收未完成的组件。
- 完整功能交付前，Codex 应先阅读 `codex-browser` Skill，再尽量自主通过内置浏览器执行真实端到端操作，并经 Odoo ORM 核对事实。浏览器截图和 UI 成功提示不能替代服务端/库存核验。
- 在明确授权的范围内自主测试、修复并回归，不把开发者验证转交给用户。需要用户执行或另行授权的步骤除外。
- 覆盖冻结 SRS 和 AT-01 至 AT-14，保持 Should/TBD 原优先级。正式验收须包括真实入库/出库、真实业务锁与恢复、扩展发现、发布隔离、脚本边界和权限等 TV 遗留项。
- 浏览器键盘模拟扫码不等于实体 PDA、扫码枪或摄像头验收。设备型号、性能目标尚未提供时，标记未确认，不捏造测试结果或门槛。
- 不通过降低权限、改主数据、删历史测试记录或放宽业务约束来让测试通过。区分实际执行、静态检查和未执行项；未完成时标记 `INCOMPLETE` 或 `BLOCKED`，不能声称 PASS。
- 技术验收不代替真实业务用户 UAT 签署。

## 9. CC 文档和 HVR 记录（强制）

- 每个 CC 必须有独立 ATR（自动化测试报告）和 IHR（实施历史记录），作为关闭和状态评审交付物。
- ATR 记录真实环境/数据库、模块版本、实际命令、测试范围、用例数与结果、静态及组件检查、失败和重跑历史、未覆盖项与结论。测试未执行或被阻断时记录原因、影响和状态。
- IHR 记录实施时间线、实际修改文件/配置、执行命令和目标数据库、服务停止/恢复、ORM 数据影响与授权边界、偏差、遗留项、CC READY/BLOCKED/PASS/INCOMPLETE 结论，并链接 ATR。
- 命名格式：`BeeSmart_PDA_Builder_CC-NN_ATR_vX.Y.md` 和 `BeeSmart_PDA_Builder_CC-NN_IHR_vX.Y.md`。最终集成阶段另存 HVR、需求验收追溯和 UAT 交接证据。
- 不将测试计划、预期结果或未执行测试写成已完成证据；失败历史和既有报告应保留。

## 10. AI 和第三方能力复用

- 如冻结范围明确涉及 AI，优先复用现有 BeeSmart Agent、Business API、Business Skill 等能力，不另建通用框架；不得把 AI 自动加入本期范围。
- AI 不得突破 Agent 权限；AI 发起的正式业务写入须取得用户明确确认，并通过现有权限与业务约束。这不要求普通 PDA 扫码作业额外加入 AI 确认。
- 复用第三方组件前核验源码、许可证、维护成本及业务适配性；不因参考项目具备某功能就自动扩大产品范围。
