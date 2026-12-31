# BeeSmart PDA Builder 软件需求规格说明书（SRS）v1.1

| 属性 | 内容 |
|---|---|
| 文档状态 | 已冻结基线；按 TD-039 作批准补充 |
| 版本 | 1.1 |
| 日期 | 2026-12-30 |
| 产品 | BeeSmart PDA Builder |
| 目标平台 | Odoo 18 Community Edition / OWL |
| 需求基线 | Design Baseline v1.0、Plan / Fact Design v1.1、已确认业务决策、TV-01/02/03 报告、Open Source Research v1.0 |

**批准补充记录：** TD-039（Builder 权限简化）经后续评审批准，修订本 SRS 的角色边界及 ORM-002/005/008、SEC-001/002、AT-04 验收口径；需求编号、优先级、数量和业务范围保持不变。

本版本在 v1.0 评审通过基础上作局部修订；保留 ORM Action 管理、Plan/Fact 业务示例、SN 与对象切换规则、应用配置回滚边界，以及模板复用、多语言、调试、操作反馈、应用选择和发布期间作业保护需求。其余 v1.0 决策和范围保持不变。

## 1. 文档目的和范围

本文定义 BeeSmart PDA Builder 的产品目标、角色、功能需求、业务约束、安全边界、非功能要求和可验收标准。它是正式产品 SRS 基线，不是 TDD 或 Implementation Plan。权限角色按已批准的 TD-039 统一管理原则执行；该决策修订本文件的角色边界及相关验收口径，不改变需求编号和优先级。

本补充仅修订 Builder 管理角色和权限验收边界；未改变 118 项需求编号、优先级、业务流程或验收范围。后续需求变更仍须通过新 SRS 版本记录。

本产品为 Odoo 18 CE 中的通用 PDA 低代码平台，服务于 BeeSmart 3PL ERP 的多货主仓库作业页面快速配置和交付。平台提供 Application Builder、Menu Builder、Page Builder、共享 OWL Runtime、组件/插件库、自定义 JS 管理及受控 ORM Action 配置能力。

本期要求平台能覆盖典型入库、出库、库存和库内作业交互，但不要求一次性实现所有可能的仓库业务。作业页面、业务对象、Plan/Fact 来源和最终业务规则由配置和对应 Odoo 业务 Method 组合；不能把作业类型或托盘模型做成 Runtime 固定枚举。

### 1.1 范围内

- 货主级独立 PDA Application 的创建、复制、配置、草稿、发布、隔离、基础回滚和导入导出。
- 授权管理员维护 ORM Action Definition，成熟 Application 作为新应用模板复用。
- Application 的菜单/首页入口管理及页面管理。
- 可视化 Page Designer、高级 JSON 编辑、共享 Page Definition、预览和验证。
- 由组件、插件及 ORM Action 元数据驱动的 Designer 发现和配置。
- Odoo OWL 运行时、数据绑定、事件路由、脚本执行边界和受控 ORM 调用。
- 标准化扫码交互、tracking 联动、明细记录、Plan/Fact 展示及作业上下文能力。
- Odoo 权限、脚本授权、发布授权、审计、真实业务异常和作业恢复处理。
- 菜单和操作文案多语言、授权页面调试及可配置操作反馈。
- 已知 TV 未验证项纳入后续正式开发验收，不再增加 TV 阶段。

### 1.2 不在本期范围

- 通用 BPM/BPMN 工作流平台。
- 100% 无代码，或把所有特殊业务强行抽象成配置/插件。
- 多人同时编辑或执行同一票业务时的数据合并。
- 离线作业、离线同步及复杂冲突处理。
- 穷尽实现所有仓库作业、所有标签格式或所有货主定制流程。
- 允许普通用户编写和发布不可信任 JavaScript 的任意代码执行平台。
- 单产品多计量单位采集。
- 效期、生产日期、重量、照片、货损和备注等附加采集的专项业务实现。
- 以 UI 条件或前端校验替代 Odoo ORM/业务方法中的最终授权、业务校验和库存事务。

平台应保留合理的扩展机制；以上排除项不会因此被设计为封闭枚举。

## 2. 产品目标与成功标准

1. 让 Builder Administrator 能够通过 Application、Menu、Page 配置，为不同货主和项目交付独立 PDA 应用。
2. 让可复用交互由组件化能力承载、可配置差异由 JSON 表达、难以抽象的特殊逻辑由受控 JavaScript 表达、业务事务由 ORM Method 处理。
3. 同一 OWL Runtime 和一套 Page Definition 支持托盘与非托盘作业及不同 WMS 数据结构。
4. 允许标准组件和插件通过独立扩展注册提供，新增扩展不要求改 Runtime 核心或 Designer 核心。
5. Application 的草稿、已发布版本和其他 Application 相互隔离；发布和回滚行为可审计。
6. 延续既有 TV 证明的 JSON 渲染、动态组件、注册动作调用、连续扫码和插件扩展能力，正式验收聚焦尚未完成的产品能力和真实业务缺口。

成功标准：Runtime 保持业务无关；页面和扩展可复用；Application 可独立发布。SRS 不规定实现这些标准的模块拆分、物理字段、接口签名或实施顺序。

## 3. 术语和定义

| 术语 | 定义 |
|---|---|
| PDA Application | 可独立配置、绑定适用范围、菜单和页面并独立发布的 PDA 应用交付单元。 |
| Menu | Application 首页及后续导航中显示的分组或作业入口，可指向 Page、受控动作入口或权限受控导航。 |
| Page Definition | 同时供 OWL Runtime 渲染和 Designer 可视化/JSON 编辑使用的唯一 JSON 页面定义。 |
| Runtime | 加载已发布 Application 及 Page Definition、渲染 OWL 组件、处理数据绑定/事件/插件调用并通过 Action Registry 调用 Odoo 的共享运行底座。 |
| Component Registry | 运行时组件及其 Designer 元数据的注册和发现能力。 |
| Plugin Registry | Validator、Condition、Action、Barcode Parser、Merge Strategy、Compare Strategy 等扩展的注册发现机制。 |
| ORM Action | 通过授权注册项调用指定 Odoo model.method 的配置化动作。页面本身不能任意挑选未授权模型或方法。 |
| ORM Action Definition | Builder Administrator 在 Odoo 后台维护的 Action 配置项，描述已登记可信 Method、调用方式、参数和返回值；新增定义不要求修改 Registry 源码。 |
| Custom JS | 经授权、审核和安全执行边界约束的页面内嵌脚本或独立 JS Library 资产。 |
| Application 配置版本 | 某个 Application 的菜单、页面 JSON、绑定和配置引用的已发布快照；与 addon 的 Python/OWL 软件代码版本分开管理。 |
| Plan | 某一业务作业的计划/期望数据视图。Plan 不是统一持久化模型。 |
| Fact | 已由对应业务 Method 保存的作业实际数据视图。Fact 不是统一持久化模型。 |
| Compare | 对 Plan 与 Fact 按所配置维度、映射和比较策略计算出的展示结果。 |
| Validate | 由对应业务 ORM Method 对整票作业执行最终检查和业务确认。 |
| LOT / SN | Odoo 批次号/序列号追踪信息。 |
| 货主 | BeeSmart 业务中的货物所有者；一个货主可拥有独立 Application。 |
| 作业对象 | 当前作业上下文中的业务实体，如单据、货位、托盘、产品、批次或序列号；实际层级由作业 Method 和配置决定。 |

## 4. 已确认的设计原则

1. **能抽象的组件化，能配置的配置化，难以抽象的 JS 化，业务事务 ORM 化。**
2. Runtime 保持通用，不内置 WMS、托盘、产品、LOT/SN、货位、作业类型、货主或 Plan/Fact 业务分支。
3. 页面是设计单元，组件是复用单元，Application 是交付单元，Runtime 是共享运行底座。
4. Designer 与 Runtime 必须使用同一套 Page Definition JSON；不建立两套配置语言或只给 Designer 使用的业务 Schema。
5. Component、Plugin、ORM Action 元数据驱动 Designer 发现、属性/参数/事件配置及变量绑定。标准扩展不得要求修改 Runtime 或 Designer 核心；特殊组件允许注册自定义属性编辑器。
6. PDA 页面采用流式布局，支持固定头部、滚动内容、固定操作栏、纵向、横向、卡片网格及必要的嵌套容器；不建设自由坐标画布。
7. Home、List、Operation、Form 是可编辑、可扩展的初始 JSON 页面模板，不是封闭页面类型或 Runtime 页面分支。
8. 继续采用 Odoo 18 CE + OWL Runtime；不引入 AMIS、Vue 或 React Runtime。
9. 优先复用经源码核实的 Odoo ORM 业务方法；仅在缺少可用接口或需要窄业务校验时新增适配 Method。不强制统一业务 Method 命名或统一 WMS 持久化模型。
10. UI 校验和自定义脚本不能代替 ORM 权限、业务校验、原子事务、库存约束或幂等处理。
11. 未经授权审查不得复制 eh_board 的 OPL-1 代码。本 SRS 将其视为设计参考，不把其源码列为产品交付代码。

## 5. 用户角色及业务边界

| 角色 | 职责 | 典型权限边界 |
|---|---|---|
| PDA Builder Administrator | 可信管理员统一管理 Application、Menu、Page、可配置 Component/Plugin 元数据、ORM Action、JS Library、审核、测试、发布及回滚。 | 使用一个 Builder 管理组；不按页面、组件、Action、脚本再拆分管理角色。Builder 管理权不自动赋予任何 PDA Application 的运行权，也不绕过业务 Method。OWL/Python 代码型扩展仍通过 addon 开发与部署，不等于在线编辑任意代码。 |
| 组件/插件扩展提供者 | 通过独立 Odoo addon 交付 OWL 组件、复合组件和 Registry 插件。 | 代码由受控的软件部署/升级提供；不是数据库 JSON 注入任意 JS 类。 |
| PDA 作业人员 | 通过已发布 Application 执行仓库作业。 | 仅能加载明确授权给当前用户/公司/适用范围的 Application；业务记录仍由 ORM ACL、Record Rules 和业务 Method 决定是否可访问。 |
| 后台业务主管 | 处理业务例外、按现有业务授权解锁作业或执行后台业务处理。 | 高权限操作需确认并审计；不能因作业失效令旧会话继续写入。 |

货主、项目、仓库及适用用户是 Application 的适用范围属性。配置范围不构成业务授权来源；服务器始终重新校验当前用户、公司/项目/仓库及业务记录访问权限。

## 6. 功能架构及系统边界

```mermaid
flowchart TB
  AB[Application Builder] --> MB[Menu Builder]
  AB --> PB[Page Builder]
  PB --> JD[同一 Page Definition JSON]
  JD --> RT[共享 OWL Runtime]
  PB --> META[组件 / 插件 / ORM Action 元数据]
  META --> PB
  RT --> CR[Component Registry]
  RT --> PR[Plugin Registry]
  RT --> AR[受控 ORM Action Registry / Executor]
  AR --> ORM[现有或窄适配 ORM Method]
  ORM --> BIZ[真实 Odoo 业务模型、校验和事务]
  JS[审核的内嵌 JS / JS Library] --> RT
  JS --> AR
```

**分工：** Builder 管理 Application、Menu、Page 及配置发布；Runtime 消费已发布 JSON 和已注册扩展；OWL 组件提供界面与可复用交互；JS 处理限定的页面级数据逻辑；ORM Method 对业务归属、业务状态、权限、持久化、库存及整票结果负责。

**应用发布边界：** 每个货主级 Application 独立管理版本。草稿变更不能影响当前已发布运行版本；发布一份 Application 不改变其他 Application；回滚将该 Application 恢复到所选基础发布版本。

**配置/代码版本边界：** Application 回滚只恢复 Application 菜单、页面 JSON 和配置引用等配置快照，不会回滚、卸载或切换 OWL Component、Plugin 或 Python addon 软件代码。平台不建设多版本代码 Runtime；addon 代码仍由 Odoo 正常部署/升级管理。应用发布或回滚不得丢失进行中的作业及已确认 Fact。

## 7. 功能需求

### 7.1 通用平台需求

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| GEN-001 | Must | Runtime 必须与具体货主、仓库作业类型、托盘结构、产品追踪方式和业务状态机无关。 | 加载不同货主、托盘/非托盘和不同业务 Page Definition 时使用同一 Runtime；无页面/作业专用 Runtime 分支。 |
| GEN-002 | Must | 同一 Runtime 必须消费 Builder 保存并发布的 Page Definition JSON。 | 可视化编辑、JSON 编辑、预览和 PDA Runtime 对同一有效 JSON 的结构/引用解释一致。 |
| GEN-003 | Must | Application、菜单、页面、组件、插件、脚本和 Action 应有可追踪的引用关系。 | 复制/导入/停用/发布前能发现缺失、停用或不兼容引用并给出对象级错误。 |
| GEN-004 | Must | 独立 addon 可通过既定扩展机制提供标准组件和插件，不修改 Runtime 或 Designer 核心。 | 安装/升级扩展后，声明了合法元数据的组件/插件被目录发现并可配置；现有页面仍能运行。 |
| GEN-005 | Must | 平台对所有写入和最终业务确认调用服务端受控 ORM Method。 | 绕过 UI 直接发 RPC 时，未授权、非法记录或不满足业务条件的请求仍被服务器拒绝。 |

### 7.2 Application Builder

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| APP-001 | Must | 授权人员应能创建、编辑、复制和停用 PDA Application。 | 创建 App 后可配置并保存；复制生成独立配置和引用关系；停用 App 不影响其他 App。 |
| APP-002 | Must | 一个货主应能拥有独立 Application；不同项目/仓库可配置各自适用范围和适用用户。 | 使用不同货主和项目登录时只加载符合授权与范围的 App；不匹配用户不能从直接 URL/RPC 读取应用数据。 |
| APP-003 | Must | Application 应支持名称、图标、首页入口、菜单、页面、扩展、脚本和 ORM Action 的引用管理。 | 保存/复制/发布时检查引用存在、启用且兼容；页面/菜单展示使用引用的当前发布配置。 |
| APP-004 | Must | Application 草稿和当前已发布版本必须隔离。 | 编辑草稿时 PDA 用户仍加载原发布版本；草稿校验或保存失败不改变线上可用发布版本。 |
| APP-005 | Must | Application 应支持版本化发布，应用之间独立发布。 | 发布 App A 只切换 A 的运行版本；App B 的菜单、页面和版本不变。 |
| APP-006 | Must | Application 应支持基础版本回滚。 | 发布新版本后可将当前运行版本恢复为历史基础发布版本；恢复后页面、菜单和引用一致且有审计记录。 |
| APP-007 | Must | Application 发布前必须验证全部页面 JSON、扩展、脚本和 ORM Action 引用。 | 缺失或停用依赖时拒绝发布，返回明确引用路径；不得发布后在运行时静默丢弃组件/动作。 |
| APP-008 | Must | Application 应支持安全的配置导入、导出及复制复用。 | 导入前结构/引用校验；稳定逻辑 key 重映射，不依赖源数据库数字 ID；目标无依赖时显示错误而不误绑定。 |
| APP-009 | Must | Application 的适用范围、草稿/发布/回滚和停用操作应按授权控制并审计。 | 无相应权限者不能执行相应变更；记录 App、版本、操作者、时间、操作和结果。 |
| APP-010 | Must | 授权人员可将成熟 Application 作为新 Application 的模板复用现有复制机制。 | 从已发布 Application 创建新 App 后，菜单、页面和配置引用可在新 App 中独立修改；源 App 与其已发布版本不受影响；无需另建模板引擎。 |
| APP-011 | Must | Application 发布或回滚不得破坏正在执行的作业及已确认 Fact。 | 发布/回滚时活跃作业可以安全继续或恢复；已确认业务事实仍可从 ORM 查询，且不会因配置切换被删除、重写或丢失。具体版本固定策略留给 TDD。 |
| APP-012 | Must | Application 配置版本回滚必须与 addon 软件代码版本管理分离；不建设多版本 OWL/Plugin/Python Runtime。 | 回滚仅恢复应用配置快照；已部署 addon 代码版本不因 Application 回滚发生变化。 |

### 7.3 Menu Builder

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| MENU-001 | Must | 授权人员应能可视化配置 App 首页和作业入口菜单。 | 保存后 Home Runtime 按发布菜单顺序和分组显示入口。 |
| MENU-002 | Must | 菜单应支持分组、排序、图标、标题和可配置显示条件。 | 调整顺序、标题/图标和条件后，预览与已发布 Home 页面一致；隐藏菜单不能破坏其他入口。 |
| MENU-003 | Must | 菜单入口可绑定已存在页面或经授权的应用导航/动作入口。 | 点击菜单进入预期页面/动作；无引用或目标不可用时发布校验失败。 |
| MENU-004 | Must | 菜单显示和导航必须同时遵守 Application、页面和业务对象访问权限。 | 隐藏入口不等同授权；直接调用目标页面或 Action 仍由服务端校验。 |
| MENU-005 | Must | 菜单系统不得将仓库作业类型设计为固定枚举。 | 注册的新 Page/Action 可供菜单引用；无需修改 Runtime 核心增加作业类型。 |

### 7.4 Page Builder 和 Page Definition

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| PAGE-001 | Must | Page Builder 与 Runtime 使用同一 Page Definition JSON，且所有编辑入口编辑同一已保存定义。 | 通过可视化编辑或 JSON 编辑所做变更互相可见；保存、导入、预览和 Runtime 引用同一 JSON。 |
| PAGE-002 | Must | Page Designer 应支持组件目录、手机画布、结构树、属性面板和事件配置区。 | 组件目录选择节点后画布/结构树/属性面板定位同一节点；组件更改即时反映在 JSON 和预览。 |
| PAGE-003 | Must | 页面应提供固定 Header、可滚动 Content 和固定 Action Bar 区域。 | 内容滚动时头部/底部固定区域行为符合配置；底部动作可见且不遮盖可操作内容。 |
| PAGE-004 | Must | Content 支持纵向流、横向排列、卡片网格和必要的嵌套容器。 | 画布重排及预览在所选布局中一致；容器只允许其元数据声明的子节点。 |
| PAGE-005 | Must | 页面不支持任意自由坐标定位。 | 页面 JSON/画布操作不需要绝对 x/y 位置；屏幕变化后按流式布局重排。 |
| PAGE-006 | Must | Page Builder 应支持节点添加、插入、删除、复制、排序、选中和结构树操作。 | 每项操作仅更改目标 JSON 节点/顺序；复制节点生成独立标识，删除后移除其事件/属性绑定。 |
| PAGE-007 | Must | Home、List、Operation、Form 应作为可编辑的初始 JSON 模板提供。 | 从任一模板创建后，可修改区域、组件、布局、变量和动作；不需要该模板对应专用 Runtime 页面代码。 |
| PAGE-008 | Must | Page Builder 应保留高级 JSON 编辑能力。 | 合法 JSON 可保存并在可视 Designer/Runtime 显示；非法 JSON 有定位错误并不能覆盖有效草稿/发布版本。 |
| PAGE-009 | Must | 可视化编辑、JSON 编辑、导入、应用发布应执行相同的结构及引用校验。 | 同一非法配置从任一入口提交均以相同规则拒绝；有效配置在各入口下得到同一校验结果。 |
| PAGE-010 | Must | 页面应支持组件实例标识、组件类型、属性、绑定、事件、子组件/区域和导航配置。 | Runtime 依据同一 JSON 递归渲染已注册组件；未知类型或不合法属性在发布前可发现。 |
| PAGE-011 | Must | 页面应支持撤销、重做、预览及草稿保存。 | 编辑会话撤销/重做恢复节点与属性；预览不改已发布版本；草稿保存不影响正在运行版本。 |
| PAGE-012 | Must | 页面可复制并由同一 Application 或授权的其他 Application 复用。 | 复制后页面实例、组件 ID 和依赖引用可独立编辑；目标 App 缺少扩展时提示并阻止发布。 |
| PAGE-013 | Must | Page Definition 应支持可发现的兼容性与可迁移校验。 | Runtime/插件不兼容、引用缺失、已停用等页面不能发布且显示可定位原因。详细迁移算法留待 TDD。 |

### 7.5 组件库及 Designer 元数据

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| COMP-001 | Must | 基础和复合组件须通过 Component Registry 注册，Runtime 按 JSON 类型动态加载。 | 新 addon 声明组件后能够被同一 Runtime 渲染；未知 key 不会静默替换成其他组件。 |
| COMP-002 | Must | 组件元数据应驱动 Designer 组件发现、分类、默认值和通用属性编辑。 | 增加带有效元数据的标准组件后无需改 Designer 核心，组件出现在可配置面板并用默认值创建节点。 |
| COMP-003 | Must | 组件元数据应描述配置属性、类型/约束、绑定能力、事件名称及参数、输入/输出和容器/区域兼容性。 | Designer 依元数据生成对应属性、变量绑定和事件控件；参数无效时校验拒绝。元数据具体字段由 TDD 决定。 |
| COMP-004 | Must | 特殊组件可提供自定义属性编辑器，同时仍操作同一 Page Definition。 | 使用自定义编辑器后修改仍同步 JSON、预览和发布；组件逻辑不进入 Designer 全局硬编码分支。 |
| COMP-005 | Must | 首批组件能力应覆盖 Page Header、扫码输入、文本/数值/选择输入、Action Button/Bar、状态提示、Record Card List、Container/Section。 | 可配置页面能组合这些组件形成 Home、List、Operation 和 Form 起始页面。 |
| COMP-006 | Must | WMS 复合组件库应提供产品追踪采集、作业摘要、明细编辑、Plan/Fact、来源/目标对象及托盘内容展示等可复用能力。 | 通过 metadata 可配置输入/输出、绑定和事件；单组件不硬编码货主及真实库存事务。具体首发清单与验收在实施阶段按已确认业务场景覆盖。 |
| COMP-007 | Must | 产品追踪组件按产品 tracking 联动 Serial、Lot 和 None 采集界面。 | serial 显示 SN、数量固定 1；lot 显示 LOT 和数量；none 隐藏 LOT/SN 并显示数量；产品切换清空未提交输入且保留已存 Fact。 |
| COMP-008 | Must | 扫码组件须支持连续扫码、回车/扫码枪输入、自动焦点、异常后焦点恢复和忙碌状态。 | 连续输入按顺序处理，不重复确认/丢失记录；异常后页面仍能继续作业。实体 PDA 和指定扫描设备未验证部分列为验收缺口。 |
| COMP-009 | Must | PDA 页面支持按页面或操作配置声音、振动和视觉反馈，用于扫码成功、警告及错误等操作结果。 | 在支持相应能力的设备上按配置触发反馈；用户可识别成功/警告/错误状态；设备不支持声音或振动时仍提供视觉反馈，不影响业务动作结果。 |

### 7.6 Plugin Registry

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| PLUG-001 | Must | Registry 支持 Validator、Condition、Local Action、ORM Action、Barcode Parser、Merge Strategy 和 Compare Strategy。 | 每类插件可通过稳定注册 key 被配置引用；缺失插件导致配置校验/发布失败。 |
| PLUG-002 | Must | 插件元数据驱动 Designer 的发现、描述、参数配置、默认值、类型/约束和文档提示。 | 新注册插件无需 Runtime/Designer 核心修改即可出现在正确动作/校验/Parser 选择器并生成参数表单。 |
| PLUG-003 | Must | 独立 addon 可新增标准组件和插件；运行逻辑与 Designer 编辑元数据由扩展提供。 | 安装/升级插件 addon 后同一 Page JSON 可以配置并调用新增能力；不修改 Runtime/Designer 核心。 |
| PLUG-004 | Must | Condition 支持单项及 all/any/not 组合，并可用于显示、禁用、必填、只读、动作分支。 | 变量变化时 UI 联动正确；组合条件求值稳定且错误可诊断。服务端业务有效性仍由 ORM 验证。 |
| PLUG-005 | Must | Validator 至少支持必填、数值正负、整数/范围、格式和重复值等可复用校验。 | 合法值放行、非法值阻止交互；需要业务裁决的数据仍由服务端重验。 |
| PLUG-006 | Must | Parser 只负责标签解析/标准化；Merge/Compare 策略只负责被配置委托的数据操作或比较。 | Parser 不负责货主归属/库存授权/保存；异常批量结果由 ORM 原子保存规则裁决。 |

### 7.7 自定义 JS 管理

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| JS-001 | Must | 系统同时支持页面/事件内嵌 JS 与独立 JS Library 脚本资产。 | 两种形式都能声明参数/输入/输出、被配置引用、接受审核和测试；内嵌逻辑可按需提取为可复用 Library。 |
| JS-002 | Must | 内嵌脚本和 Library 必须遵守统一权限、审核、测试、版本与安全执行策略。 | 任何入口未经授权/审核均不能发布；同一脚本在不同页面引用时应用相同安全检查和执行边界。 |
| JS-003 | Must | 脚本可用于特殊条件、校验、条码解析、纯数据转换、比较/合并或事件局部逻辑。 | 脚本输入输出为受控数据；可测试各用途结果；业务归属和业务事实仍由 ORM Method 决定。 |
| JS-004 | Must | 脚本支持显式输入、参数、有限上下文、结果返回、异常处理和执行超时。 | 测试正常/异常/超时：返回值可绑定，失败提示受控，超时终止，Runtime 之后仍能使用。 |
| JS-005 | Must | JS 可在受控 Runtime 接口内更新页面变量或触发当前发布 Page 实际引用的已登记动作；不得任意 ORM 调用。 | 未登记、未启用或未由当前发布 Page 引用的动作，以及未授权 Application 调用均被拒绝；脚本无法直接写库存/业务数据。 |
| JS-006 | Must | 脚本不能直接访问 Odoo ORM、业务数据库、宿主 DOM、宿主 Runtime 对象或未授权网络能力。 | 安全验收验证访问受限及 CSP/执行上下文；脚本执行能力不表述为对抗恶意浏览器代码的完全沙箱。 |
| JS-007 | Must | JS 资产支持授权编写、审核、测试、发布、停用、版本及回滚，并审计变更和引用关系。 | 非审核脚本不可被已发布 App 引用；停用/升级被引用脚本时阻止破坏已发布配置并报告影响。 |
| JS-008 | Should | 提供脚本测试样例与测试结果留存，供审核者比较脚本版本行为。 | 同一组样例可重复执行并查看结果/错误；测试不产生真实库存写入。 |

### 7.8 ORM Action Registry 和可视化配置

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| ORM-001 | Must | Builder 应可视化配置已注册 ORM Action，而非在页面 JS 硬编码 ORM 调用。 | Builder Administrator 可选择已登记 action key，无法手工指定未注册 model.method。 |
| ORM-002 | Must | ORM Action 元数据应可发现已登记 Method 的 Model / Method 标识、调用方式、参数和返回描述。 | Builder Administrator 可根据元数据配置 Action 参数及返回绑定；运行权限由 Application 授权和当前操作用户的 Odoo 业务访问控制决定，不维护 Action 级用户组矩阵。 |
| ORM-003 | Must | ORM Action 配置支持 Record IDs、args、kwargs、输入变量映射、常量/参数配置和返回结果映射。 | 事件值可映射到参数；ORM 返回字段绑定到变量/组件后刷新；非法参数由服务端拒绝。 |
| ORM-004 | Must | Get Plan、Get Fact、Save Fact、Update Fact、Delete Fact、Validate、Cancel、Lock、Unlock、Resume 和识别类业务调用均可作为独立 ORM Action 绑定。 | 页面可分别配置不同已登记方法；不强制统一方法名或强制业务模型继承平台基类。 |
| ORM-005 | Must | ORM Executor 从服务端登记项解析目标 Model/Method，校验当前发布 Page 的 Action 引用、Application 使用授权、参数形状和返回结果，并使用当前操作用户的 ORM 环境。 | 未登记/停用/未被当前页面引用、当前用户无 Application 使用权、ORM ACL/Record Rules/业务 Method 拒绝、非法参数或越权 record IDs 均被服务端拒绝且不产生未授权业务写入。 |
| ORM-006 | Must | ORM Action 按 Odoo 事务和业务异常返回处理，保留已有 ACL、记录规则、业务约束、幂等和库存规则。 | 业务异常使事务按 ORM 规则回滚并转为可操作提示；重复请求不会生成违规重复业务事实。 |
| ORM-007 | Must | 平台不得强制使用统一 Plan/Fact 持久化表或统一 WMS Action 接口。 | 可将不同业务模型/Method 的真实数据映射到同一通用界面，不新增统一业务存储来替换既有事实源。 |
| ORM-008 | Must | Builder Administrator 可在 Odoo 后台创建、编辑、复制、停用及测试 ORM Action Definition，配置可信 Method、调用方式、参数及返回描述，并查看页面/Application 引用关系。Action 使用 Application 和业务 ORM 权限，不另建 Action 级用户组/公司权限系统。新增 Action Definition 不得要求修改 Registry 源码。 | 管理员可维护定义且复制后可独立编辑；页面只能调用已启用、由可信 Method 登记且被当前发布 Page 实际引用的 Action key。测试遵守当前用户 ORM 权限、Method 及目标环境校验；具有写入副作用的测试只能在授权非生产测试环境执行并回滚，不得从纯 UI 或模拟预览触发。 |

### 7.9 Runtime、绑定和预览模式

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| RUN-001 | Must | Runtime 加载与当前用户、Application 适用范围和已发布版本匹配的 App、菜单、页面 JSON。 | 草稿不会被 PDA 用户读取；不同 App 的版本不串用；未授权用户不能通过直接链接加载页面。 |
| RUN-002 | Must | Runtime 动态渲染组件 Registry 并响应 OWL 绑定变化。 | JSON 更新组件和属性后界面按同一绑定刷新；未知组件按明确错误处理。 |
| RUN-003 | Must | Runtime 至少提供通用变量空间 app、page、context、state、event、result 和组件输出绑定。 | 页面可读取/更新允许的变量路径；变量更新后绑定组件重新渲染，不依赖特定 WMS 领域字段。 |
| RUN-004 | Must | Runtime 支持页面加载、扫码/回车、输入、点击及已注册组件事件的配置化路由。 | 每类事件执行声明的 Validator、Condition、动作序列、结果绑定、消息和焦点操作。 |
| RUN-005 | Must | Runtime 支持条件分支、顺序异步动作、结果赋值、组件状态更新、异常和导航。 | Action 按配置顺序等待；条件分支命中规则正确；失败后 busy 状态/焦点复原且不泄漏内部堆栈。 |
| RUN-006 | Must | Runtime 支持多层页面/作业局部作用域的变量继承、重置和焦点恢复。 | 存在未确认输入时禁止切换作业对象；用户完成确认或主动清除后，才允许切换并重置下级临时上下文。已保存 Fact 不受影响；重新进入已有对象恢复服务器事实。 |
| RUN-007 | Must | Runtime 支持统一扫码入口并将识别优先级和分支路由交给 Registry、页面配置及 ORM 返回，不硬编码仓储对象类型。 | 新增 Parser/Action 或修改配置后可变更路由；Runtime 核心不加 location/package/product 业务分支。 |
| RUN-008 | Must | Runtime 将页面 UI 状态与业务状态机分离。 | UI 可显示 next step/message 并控制展示；最终允许写入、确认或库存变更由 ORM Method 判定。 |
| RUN-009 | Must | Designer 提供三类互相隔离的预览/测试模式：纯 UI 预览、模拟动作测试、授权环境的真实业务测试。 | 纯 UI 预览不运行写入/Validate；模拟测试只用样例或模拟返回；真实业务测试要求明确授权的非生产环境并显示环境提示。 |
| RUN-010 | Must | Page JSON 可视化与高级 JSON 编辑所执行的 Schema、插件及 Action 引用检查一致。 | 从任一入口绕过错误配置都不能发布或在 Runtime 触发未登记 Action。 |
| RUN-011 | Must | Runtime 不提供离线作业和离线写入承诺。 | 断网状态明确显示不可执行需要服务器确认的操作；不会把未确认数据伪装成已持久化事实。 |
| RUN-012 | Must | Builder Administrator 可使用页面调试视图检查变量、事件数据、ORM Action 参数、返回结果及 JS 错误。 | Builder Administrator 能在调试会话中查看上述运行上下文；普通用户不能访问；敏感值按既有规则隐藏；调试视图不绕过预览模式隔离、Application 使用授权或业务权限。 |
| RUN-013 | Must | PDA 用户可从其有权访问的 Application 中选择要进入的应用；当且仅当只有一个授权 Application 时，可直接进入该应用。 | 多个授权 App 时显示选择列表并只列出授权项；只有一个时直接打开；无授权 App 时提示无可用应用且不泄露其他应用。 |

### 7.10 WMS 作业适配需求

#### 7.10.1 适用作业

典型作业非穷尽且可组合：入库验收、托盘货物绑定、上架、拣货、出库检查、出库发运、盘点、库内移动、跨仓移库、报废、拆托、组托。作业模式可包括数据采集型、货物绑定型、空间转移型、货物提取型、交接确认型；该分类为复用指导，不是产品枚举。

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| WMS-001 | Must | 同一 Runtime 必须支持托盘管理和非托盘管理，不要求托盘码为所有作业必填对象。 | 托盘页可绑定托盘和明细；非托盘页只以产品/库存明细为对象，两者由 JSON 和业务 Method 选择。 |
| WMS-002 | Must | 作业可按配置形成单据→货位→可选托盘→产品→LOT/SN/数量等层次，且无固定线性扫描次序。 | 存在未确认输入时禁止切换作业对象；用户完成确认或主动清除后才允许切换，并重置下级临时上下文。已保存 Fact 不受影响。不同对象重扫可进入已有有效对象。 |
| WMS-003 | Must | 重复扫描已存在的货位、托盘、产品和 LOT 可按业务 Method 恢复相应上下文；恢复本身不得增加数量。 | 重入记录与服务器 Fact 一致；只有一次有效采集确认增加数量。 |
| WMS-004 | Must | 对 LOT 明细应恢复累计值，确认本次数量后按配置和业务 Method 累加。 | 两次确认累计准确；重复扫描或重入不重复写入。 |
| WMS-005 | Must | 对序列号管理产品，每条 SN 数量为 1；重复 SN 必须拒绝。仅当业务计划明确提供 SN 清单并要求一致性时，业务 Method 才拒绝计划外 SN。 | 服务端始终拒绝重复 SN 且不新增事实。没有明确 SN 计划清单时，合法的新 SN 不因“计划外”而被拒绝；存在明确清单并启用一致性时，计划外 SN 由业务 Method 拒绝。 |
| WMS-006 | Must | 存在未确认输入时禁止切换作业对象；完成确认或用户主动清除后才允许切换。 | 未确认输入下尝试切换被阻止且 Fact 不变；确认或主动清除后可切换，重置下级临时上下文并保留已保存 Fact。 |
| WMS-007 | Must | 同一产品的输入/焦点根据 Odoo tracking 联动；LOT/数量管理默认数值为空，页面可以显式设定默认值。 | serial=显示 SN/数量固定 1；lot=LOT+数量；none=仅数量；默认值只按配置或 tracking 规则生效。 |
| WMS-008 | Must | 有效 SN 扫描及 LOT/数量确认后应通过 ORM 即时保存对应 Fact。 | 请求成功后从 ORM 回读得到 Fact；刷新/重登录仍可恢复。 |
| WMS-009 | Must | 标签/条码支持普通码、GS1、复合二维码、货主自定义格式、分离产品/SN、一次包含多个 SN/产品的情况。 | 已配置 Parser 返回标准化输入；换标签格式通过配置或扩展实现，无需 Runtime 业务分支。 |
| WMS-010 | Must | 未知条码只可在当前产品适合追踪的上下文中作为 LOT/SN 候选；无当前产品或 tracking=none 时不得接受为 LOT/SN。 | 对无产品及数量管理产品输入未知码时服务端拒绝业务采集。 |
| WMS-011 | Must | 多 SN 标签批量保存必须整批全成全败；任一 SN 重复或不符合当前业务规则时整批拒绝。计划外 SN 仅在业务计划提供明确 SN 清单且要求一致性时才属于拒绝条件。 | 正常整批写入所有 SN；在批次含一个重复/非法 SN 时 ORM 查询确认没有批次部分写入。没有明确 SN 清单时不因 SN 未列入计划而拒绝；有清单且要求一致性时，计划外 SN 整批拒绝。 |
| WMS-012 | Must | Page 可配置 Plan、Fact、Compare 和 Validate，各自绑定对应业务 Action，不要求每作业都必须采用 Plan/Fact。 | 对有计划作业读取 Plan 与实际 Fact；无计划流程可直接调用自身业务 Method。典型入库验收以 inbound.order 为 Plan、stock.picking 为 Fact。 |
| WMS-013 | Must | Plan、Fact 可来自不同 Odoo 模型，字段、层级和明细粒度可不同；Compare 可按所配维度汇总并识别缺失/多余项。 | 多条 Fact 可映射一条 Plan；修改/删除后重新比较；显示汇总差异和原始明细。典型托盘货物绑定以 stock.picking 为 Plan、由业务 Method 重写的 stock.move.line 为 Fact。 |
| WMS-014 | Must | Plan / Fact 差异按比较结果醒目标示；需一致性确认的作业在存在差异时禁止 Validate。 | 客户端禁用只是反馈；直接调用 Validate 仍由服务器实时重查最新 Plan/Fact 并拒绝。允许差异完成的作业（如特定盘点）由该业务 Method 单独定义，不套用统一差异阻断。 |
| WMS-015 | Must | Fact 明细支持读取、修改、删除和数量累加，全部通过绑定 ORM Action。 | 更新/删除后 ORM 回读与 UI 一致；非法变更不改变事实；不由 JSON 页面拼接 stock.move.line CRUD。 |
| WMS-016 | Must | 已确认业务 Fact 以数据库真实业务记录为事实来源；前端状态只维护当前选择、展示及未确认输入。 | 刷新/恢复从 ORM 重建作业界面；前端本地状态不能覆盖服务器事实。 |
| WMS-017 | Must | 整票完成与整票取消为独立业务动作；Validate 是整票最终业务检查及确认，不是首次保存。 | 成功后状态、库存和锁由对应 Method 更新；失败保留可继续处理的数据；不支持部分完成作为平台通用状态。 |
| WMS-018 | Must | 作业单据需支持独占作业锁、正常退出释放、刷新/重新登录恢复及授权主管后台解锁。 | A 占锁时 B 被拒；正常退出后可再进入；后台解锁后旧 token 写入被拒且 Fact 不变；恢复时从 ORM 读取已保存数据。 |
| WMS-019 | Must | 失效会话不得继续写作业数据；并发累计和批量写入须保留服务器事务、幂等和业务约束。 | 旧 token、重复请求和并发冲突下无越权或重复事实；服务端拒绝结果可见且锁状态正确。 |
| WMS-020 | Must | 流畅连贯的 PDA 操作不能合并或跳过需要独立业务确认的仓储节点。 | 上架、拣货检查、离仓确认等业务节点仍按配置/业务流程分别由其 Method 确认；自动导航不等于业务完成。 |

#### 7.10.2 Plan / Fact 及作业边界

- Plan 与 Fact 不得由平台建立统一业务持久化表替换真实业务模型。
- **入库验收示例：** Plan = inbound.order；Fact = stock.picking。
- **托盘货物绑定示例：** Plan = stock.picking；Fact = 由业务 Method 重写的 stock.move.line。
- 上述是业务适配及验收实例，不是 Runtime 固定结构、统一模型继承关系或固定 Action 名称。具体业务 Method 负责数据关系、校验、持久化和事务。
- 不同货主、项目、Application 可为同一作业配置不同 Plan/Fact 字段、比较维度、标签 Parser 及 ORM Method。
- 比较至少支持产品汇总、LOT/SN 维度和事实明细查看；具体维度由配置或业务服务返回。
- 对比只用于交互反馈；最终 Validate 重新按当前数据库状态执行服务器规则。

### 7.11 权限、安全和审计

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| SEC-001 | Must | Builder 配置、审核、发布操作仅对可信 Builder Administrator 开放；PDA Runtime 按 Application 授权；业务数据继续遵循 Odoo 及业务 Method 的访问控制。 | Builder Administrator 可统一管理 Builder 配置；普通用户不能管理 Builder；管理员未获某 Application 使用授权时仍不能运行该 App。 |
| SEC-002 | Must | App/页面显示条件和客户端状态不是授权边界；服务器须验证当前用户对 Application 的使用授权，业务 Method 按当前 ORM 用户检查项目、仓库、单据和记录权限。 | 请求使用未授权 Application 或越权 record ID 时服务器拒绝，且不返回越权数据/不产生写入；Action 级角色矩阵不能替代或重复业务访问控制。 |
| SEC-003 | Must | ORM Action 只能调用管理员授权登记的模型/方法及参数模式。 | JSON 传递未知 Action key、任意 Model/Method 或超范围参数被拒绝。 |
| SEC-004 | Must | 自定义 JS 只能以受限 JSON 输入和有限上下文执行，且必须通过统一审查和执行策略。 | DOM、ORM、宿主网络能力不可直接访问；执行超时可中止；错误后 Runtime 可恢复。 |
| SEC-005 | Must | Published Application 的配置及其组件、插件、脚本依赖保持版本引用和隔离，不因草稿修改而漂移。 | 编辑/升级依赖前后，已发布运行版本保持稳定，除非发布者明确发布新版本。 |
| SEC-006 | Must | 高权限操作如发布、回滚、强制解锁、取消及Validate应记录可审计结果。 | 审计记录能定位对象、版本、人员、动作、时间和结果；敏感临时凭证不写入日志/报告。 |
| SEC-007 | Must | 遵守所有组件/依赖许可证。 | 未完成许可证核准的 OPL-1 eh_board 代码不进入 BeeSmart 交付包；第三方依赖附许可证清单。 |
| SEC-008 | Must | 数据库脚本仅允许授权人员创建/审核/发布；异常信息不得泄露服务器内部结构或机密参数。 | 未审核脚本不能发布；作业员只能看到安全的业务错误或关联追踪标识。 |

### 7.12 非功能需求

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| NFR-001 | Must | PDA 页应适应小屏竖屏为主的作业环境及流式滚动布局。 | 支持设备上无水平溢出；固定区域与输入控件可触达；具体最小分辨率作为设备基线确认项。 |
| NFR-002 | Must | 连续扫码和焦点管理不应要求作业员每次手动重新定位输入。 | 处理完扫码/错误后焦点按页面设置返回扫描入口；输入事件顺序稳定。 |
| NFR-003 | Must | 作业写入保持 ORM 事务完整性、业务数据一致性和异常可恢复性。 | 批量 SN 原子性、失败回滚、重复请求和锁失效验收通过；数据库是已确认事实唯一来源。 |
| NFR-004 | Must | App、页面、插件、脚本和 action 版本更新应避免无提示破坏已发布配置。 | 发布校验和版本引用发现不兼容并拒绝；存在恢复到基础发布版本能力。 |
| NFR-005 | Must | Designer 保存、发布、导入、导出、脚本审核和作业锁操作应有审计。 | 对每类操作抽样可查询到操作者/时间/对象/版本/结果；审计保留周期另确认。 |
| NFR-006 | Must | 日常运行异常应提供不丢失服务器已保存 Fact 的恢复能力。 | 重新登录/刷新后重新读取 Fact；失效锁按受权操作处理，禁止旧会话写入。 |
| NFR-007 | Must | 应用、配置及 ORM 返回不得把授权范围之外的数据载入前端。 | 越权测试确认不向浏览器返回明细或敏感动作元数据。 |
| NFR-008 | Should | Designer 应提供测试样例或模拟结果快速验证绑定、条件及动作参数。 | 模拟动作不写真实事实；测试输入可重复使用。 |
| NFR-009 | TBD | 设定扫描识别、普通页面加载、ORM 读写和应用启动响应时间/并发基线。 | 发布前需由产品/业务以目标硬件、网络和数据量确认数值，再形成性能验收项；本 SRS 不捏造 SLA。 |
| NFR-010 | TBD | 确认需正式支持的 PDA 型号、OS/浏览器、键盘扫码枪和摄像头方式。 | 发布前用经确认的设备矩阵完成真实硬件扫码、连续输入和焦点验收。 |

### 7.13 多语言

| 编号 | 优先级 | 需求 | 验收条件 |
|---|---|---|---|
| LOC-001 | Must | 菜单、标签、按钮和提示信息支持多语言；Builder Administrator 可维护这些页面文案的译文，并按当前用户语言显示。 | Builder Administrator 可维护菜单标题、组件标签、操作按钮和状态/错误提示的译文；用户切换已配置语言后显示对应文本；未提供译文时按配置的默认语言回退。 |

## 8. 端到端验收场景

以下场景组合用于正式产品验收；它们是产品验收，不新增 TV 阶段。

| 场景 | 主要验收 | 关联需求 |
|---|---|---|
| AT-01 Application 独立性 | 创建两个货主 App；分别配置项目/仓库/用户、主页菜单和页面；将成熟 App 复制为模板创建新 App；编辑草稿、独立发布、回滚；验证其他 App 不受影响及配置回滚不改变 addon 软件版本。 | APP-001..010、APP-012、MENU-001..005、SEC-001/005/006 |
| AT-02 同 JSON 编辑/预览 | 在可视 Designer 调整组件/布局/绑定/事件，再用高级 JSON 编辑同一定义；在纯 UI 和模拟动作预览中比对一致；非法 JSON/引用无法发布。 | PAGE-001..013、RUN-009/010 |
| AT-03 扩展发现 | 从独立 addon 注册标准组件、复合组件、Validator、Condition、Action、Parser、Merge/Compare Strategy 和自定义编辑器；由元数据自动显示并配置，且反馈组件可按配置发现和使用。 | GEN-004、COMP-001..006、COMP-009、PLUG-001..006 |
| AT-04 ORM Action | Builder Administrator 在后台创建、编辑、复制、测试和停用 Action，选择可信 Method、配置调用方式/参数/返回并查看引用；Designer 选择 Action、绑定参数及返回值；尝试未登记 Method、非法参数、未授权 Application 和业务 ORM 权限拒绝。 | ORM-001..008、SEC-002/003 |
| AT-05 托盘作业 | Plan=stock.picking；Fact=业务 Method 重写的 stock.move.line。验证多货位/托盘/产品切换和重入、tracking、LOT 累加、SN 防重、明细编辑删除、Fact 恢复及最终确认。未确认输入时尝试切换必须被阻止。 | WMS-001..008、WMS-012..019 |
| AT-06 非托盘作业 | 不使用 package 执行收货/拣货/盘点类选定业务；按产品、LOT/SN、数量采集并由 ORM 查询真实记录。 | WMS-001、WMS-007..019 |
| AT-07 复合标签与批量 SN | 至少测客户分离标签和复合多 SN 标签；含一个无效/重复 SN 的批次不得部分写入。 | WMS-009..011、PLUG-006 |
| AT-08 真实入库 | 入库验收 Plan=inbound.order，Fact=stock.picking；调用真实业务 Method 保存及 Validate；核对单据、状态、tracking、数量和相关库存记录。 | WMS-012..017、ORM-004..006 |
| AT-09 真实出库与多步节点 | 验证拣货下架、出库检查、离仓/发运之间的真实业务确认边界；不得仅靠 Runtime 页面跳转标记完成。 | WMS-017/020、ORM-004..006 |
| AT-10 作业锁恢复 | A 获取锁、B 被拒；正常退出后 B 进入；主管后台解锁后旧会话写入被拒；重新进入从 ORM 恢复。应用发布/回滚期间，进行中的作业和已确认 Fact 仍可继续或恢复。 | APP-011、WMS-018/019、SEC-006、NFR-003/006 |
| AT-11 JS 安全与恢复 | 验证内嵌脚本和 JS Library 正常返回、参数/复用、异常、超时、访问边界；脚本失败后 Runtime 仍可继续操作。 | JS-001..008、SEC-004/008 |
| AT-12 授权环境真实测试 | 纯 UI/模拟预览不会写库；授权测试环境真实业务验证需授权用户显式进入并看到环境；尝试从预览触发 Validate 应被拦截。 | RUN-009、SEC-001..004 |
| AT-13 应用选择与调试 | 多个授权 App 时用户选择其一，只有一个时直接进入；Builder Administrator 调试页面时能检查变量、事件、Action 参数/结果和 JS 错误，且不绕过权限/预览安全。 | RUN-012/013、SEC-001..004 |
| AT-14 多语言与设备反馈 | 切换支持语言后核对菜单、标签、按钮、提示译文；按页面配置验证声音、振动、视觉成功/警告/错误反馈及设备能力降级。 | LOC-001、COMP-009、NFR-001/002/010 |

## 9. TV 成果、限制及遗留验收项

### 9.1 TV-01 已验证

TV-01 的四项真实浏览器冒烟均通过：JSON 驱动渲染、Component Registry 动态组件、配置事件调用已登记 ORM Method、返回结果绑定和界面刷新。TV-01 后端回归 9 项通过。它没有验证物理 PDA 扫码枪、摄像头、真实库存动作或正式 Designer。

### 9.2 TV-02 已验证

TV-02 / 补充验证以同一 Runtime 运行托盘、非托盘和独立盘点 JSON；注册基础/复合组件、Validator、Condition、Local/ORM Action、Merge、Parser；作业 Fact 修改/删除、Plan/Fact 显示、Tracking 联动、多对象重入、锁/旧会话、数据库 JS 行为均按报告所述覆盖。最终后端 22 个实际测试方法 0 failure/0 error，Hoot 7/7。Runtime 冻结文件 SHA-256 未变化。

TV-02 数据是实验模型，不代表真实入库/出库/库存操作。JS 隔离不是浏览器进程级抗恶意沙箱，只能在受信脚本审核和授权边界下使用。

### 9.3 TV-03 已验证和未验证

TV-03 在 pda_tv01/8071 使用 WorldDepot 真实 inbound order、stock.picking、stock.move.line、stock.quant.package 和 stock.quant，完成两个货主的分离/复合标签入库、事实编辑保存、标准 button_validate、托盘绑定以及真实库存 ORM 核对；TV-01/02/03 合并后端回归报告为 27 个实际测试方法 0 failure/0 error，Runtime 冻结文件未变。

下列事项尚未通过真实验证，必须进入正式产品实现与验收：

- 真实出库订单、多步拣货/出库检查/离仓/发运流程。
- WorldDepot 真实单据级独占锁、失效会话、恢复和后台解锁。
- TV-03 浏览器删除 Fact 交互路径。
- TV-03 Parser Hoot 自动化用例；测试页未显示执行列表/结果。已有后端和浏览器主流程证据不能代替该用例。
- 指定实体 PDA、扫码枪、摄像头和现场焦点/连续扫描兼容。
- 正式 Application 独立发布、草稿/已发布隔离、版本回滚，以及真实 Visual Designer。
- Odoo 后台 ORM Action Definition 的管理、测试和引用查看。
- 多语言文案、授权页面调试、PDA 声音/振动/视觉反馈、用户 Application 选择及应用发布期间活动作业保护。

TV 遗留项通过此 SRS 的验收标准追踪，不新增 TV，不将未验证能力标为已通过。TV-03 使用 TV 实验 Action/页面不能等同正式生产 App、正式锁策略或正式业务 Method 完成。

## 10. 本期范围及明确排除项

**本期必须交付：** Application/Menu/Page Builder、共享 Page JSON、可视化及高级 JSON 编辑、元数据驱动扩展发现、OWL Runtime、组件和插件、内嵌/Library JS 管理、ORM Action 后台管理及可视化绑定、应用独立发布与配置回滚、多语言、页面调试和 PDA 操作反馈、授权安全、WMS 适配和本节定义的验收场景。

**明确排除：** BPMN/通用流程平台、离线写入和冲突合并、多人同票并行写入、100% 无代码、完整任意脚本运行平台、多计量单位采集、所有作业/标签格式穷举、前端直接维护库存事实。

不将 eh_board 的 OPL-1 源码、AMIS/React、Form Create/Vue 或 Epage/Vue 运行时引入正式产品。可参考其设计方式；实际扩展需遵守许可证和 BeeSmart Odoo/OWL 边界。

## 11. 待确认事项与 TDD 边界

以下不改变已确认的功能范围。仅明确数量基线或实现选择，不将既有决策再次列为待确认。

### 11.1 业务/产品需在发布基线前提供的量化值

- 正常网络下页面加载、扫码往返、Fact 保存和列表刷新响应时间目标。
- 指定 PDA 型号、OS、浏览器、屏幕最小尺寸，以及实体扫码枪/摄像头验收矩阵。
- 配置、脚本、发布和作业审计记录保留周期及导出要求。
- 组织内部由哪些可信人员持有统一 Builder Administrator 组；该设置使用 Odoo 标准用户组，不要求设计多层 Builder 角色矩阵。

### 11.2 留待 TDD / Implementation Plan 决定

- Application、Menu、Page、Version、脚本、Action 元数据由何种数据模型和 addon 持有。
- Page Definition 的实际 JSON Schema、metadata 字段、唯一 ID、版本兼容和迁移策略。
- Registry 的实现/发现方式、服务端描述接口、权限过滤和自定义属性编辑器 API。
- 页面草稿并发控制、发布事务、独立版本快照、依赖锁定、回滚和配置导入/导出格式。
- 预览中模拟数据/动作的隔离机制及真实业务测试允许环境的识别实现。
- JS 执行沙箱/CSP/超时和 Library 打包方式；须满足 JS-001..007，不能降低 TV-02 已确认安全边界。
- ORM Action 的参数/返回映射表达方式、错误归一化、幂等和审计上下文。
- ORM Action Definition 的持久化、可编辑元数据以及其与 Application 发布引用版本的绑定方式；但不得要求每新增 Action 都改 Registry 源码。
- Application 配置发布/回滚期间保护活跃作业和 Fact 的具体会话兼容策略；不得通过多版本代码 Runtime 实现。
- 真实出库、锁、恢复、跨作业 Plan/Fact 比较的具体业务 Method 和作业步骤映射。
- 物理 addon 拆分、源码组织、API 接口、开发顺序和资源估算。

这些实现问题不作为改变本 SRS 业务范围的前置批准流程；TDD/Implementation Plan 应提出可满足需求的实现并标明未决依赖。

## 12. 验收准则

产品验收须同时满足：

1. 本文所有 Must 需求在矩阵中有验收证据，且没有将未验证项仅凭源码审查或页面显示判为通过。
2. Visual Designer 与高级 JSON 模式保存同一 Page Definition；预览、校验和 Runtime 行为一致。
3. 两个货主 Application 可独立编辑、发布及回滚；草稿和已发布版本隔离。
4. 扩展组件/插件/ORM Action 元数据能够驱动发现、属性、事件、参数和变量编辑；加入扩展不修改 Runtime/Designer 核心。
5. ORM Action 权限、非法参数、跨货主/项目/单据访问及失效锁测试均由服务端拒绝。
6. 托盘和非托盘真实业务页面共享 OWL Runtime；选定入库、出库、多步节点、复合标签和独占锁场景均有浏览器操作与 ORM 事实核对。
7. JS 页面内嵌和 JS Library 都通过正常、异常、超时、权限、隔离和恢复验收；不宣称对抗任意恶意代码。
8. Pure UI Preview 和模拟动作测试不写真实业务数据或执行真实库存 Validate；真实测试环境必须显式授权。
9. 每项权限、发布、回滚、强制解锁和业务确认具有对应审计证据。
10. 所有 Source/Library/组件许可证已核准；OPL-1 eh_board 代码未未经授权复制。

逐条需求的源文档与 TV 证据见 [Requirement Traceability v1.1](BeeSmart_PDA_Builder_Requirement_Traceability_v1.1.md)。决策口径见 [Decision Log v1.1](BeeSmart_PDA_Builder_Decision_Log_v1.1.md)。

## 13. 参考资料

- [PDA WMS Builder 通用作业规范与技术设计基线 v1.0](../PDA_WMS_Builder_Design_Baseline_v1.0.md)
- [BeeSmart PDA WMS Builder Plan / Fact Design v1.1](../PDA_WMS_Builder_Plan_Fact_Design_v1.1.md)
- [PDA WMS TV Master Data v1.0](../PDA_WMS_TV_Master_Data_v1.0.md)
- [开源源码研究 v1.0](../BeeSmart_PDA_Builder_Open_Source_Research_v1.0.md)
- [SRS 输入建议 v1.0](../BeeSmart_PDA_Builder_SRS_Input_v1.0.md)；其研究建议以本轮评审决策为准
- [TV-01 最终报告](../../tv/docs/tv01_technical_validation_report.md)
- [TV-02 最终报告](../../tv/docs/tv02_technical_validation_report.md)；[TV-02 补充报告](../../tv/docs/tv02_supplementary_validation_report.md)
- [TV-03 来源分析](../../tv/docs/tv03_source_analysis_report.md)、[Method 映射](../../tv/docs/tv03_business_method_mapping.md)、[浏览器/ORM 记录](../../tv/docs/tv03_e2e_validation_record.md)、[TV-03 最终报告](../../tv/docs/tv03_technical_validation_report.md)
- [旧模块复用分析](../pda_wms_builder_reuse_analysis.md) 及外部项目固定版本索引（见开源研究报告）。

## 14. 需求优先级说明

- **Must**：本期正式产品必须实现并通过验收，包括本轮明确补充决策和继承的业务规则。
- **Should**：支持性能力，可纳入本期计划；若取舍必须通过评审记录，不得冒充已确认的 Must。
- **TBD**：只有量化指标/设备等明确输入尚缺时使用；不用于搁置已确定功能。
- **Future / Excluded**：不属于本期验收范围。
