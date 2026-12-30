# BeeSmart PDA WMS Builder — 作业数据与 Plan / Fact 配置设计

版本：v1.1 | 日期：2026-12-29 | 状态：设计讨论基线

## 1. 建设目标

通过低代码配置实现多货主、多项目、多作业类型的 PDA 页面，共享 Runtime、组件库、插件库及 ORM Action 执行机制。低代码负责业务交互，现有 Odoo 业务方法负责业务规则及数据持久化。

## 2. 作业覆盖范围

| 作业 | 主要交互 |
|---|---|
| 入库验收 | 产品、LOT/SN、数量采集及核对 |
| 托盘货物绑定 | 托盘与货物明细绑定 |
| 上架 | 货物及目标货位确认 |
| 拣货 | 源货位、托盘、产品及数量采集 |
| 出库检查 | 实际货物与计划核对 |
| 出库发运 | 发运货物及离仓确认 |
| 盘点 | 货位、托盘、产品及实际数量采集 |
| 库内移动 | 源对象与目标货位确认 |
| 移库 | 源仓库、目标仓库及货物确认 |
| 报废 | 报废对象及数量确认 |
| 拆托 | 源托盘、拆出货物及数量 |
| 组托 | 来源货物与目标托盘绑定 |

上述作业均可复用扫码、对象选择、追踪采集、明细编辑、条件校验及动作执行能力。具体业务方法的可用性仍需源码审查及真实业务验证。


### 2.1 五类作业模式

| 作业模式 | 覆盖作业 | 通用交互路径 |
|---|---|---|
| 数据采集型 | 入库验收、出库检查、盘点 | 选择作业 → 扫描对象 → 采集明细 → 核对确认 |
| 货物绑定型 | 托盘货物绑定、组托 | 选择目标托盘 → 扫描来源货物 → 保存绑定 → 确认 |
| 空间转移型 | 上架、库内移动、移库 | 识别源对象 → 选择目标位置 → 保存明细 → 确认转移 |
| 货物提取型 | 拣货、拆托、报废 | 识别来源 → 选择货物 → 采集数量 → 确认 |
| 交接确认型 | 出库发运 | 选择单据 → 扫描待发货物 → 核对 → 离仓确认 |

分类用于预制页面模板和组件复用，不是固定状态机。实际扫码顺序、对象层级、Plan/Fact、业务动作均可按作业和项目配置。移库在此示例中指跨仓库转移，具体业务定义以现有系统为准。

## 3. 核心设计原则

1. Plan / Fact 是作业交互概念，不是统一数据库模型。
2. 不同作业的 Plan 来源、Fact 来源、持久化方式及 Validate 方法可以不同。
3. 同一作业在不同货主或项目下也可以使用不同的数据契约和业务方法。
4. Plan、Fact、Compare 的维度可以不同，不要求明细一一对应。
5. 取 Plan、读 Fact、写 Fact、Validate 分别绑定对应的 ORM model.method。
6. 不强制统一业务模型、方法名称、返回字段、作业状态机或持久化结构。
7. Runtime 不感知具体仓储作业，也不必感知 Plan / Fact；Plan / Fact 是 WMS 组件库的可选能力。
8. 前端校验和比较用于即时反馈，后端 Method 是业务确认与库存事务的最终权威。

## 4. 不同作业的数据契约

以下两个数据来源及持久化方向为本次讨论明确的业务示例。

| 项目 | 入库验收 | 托盘货物绑定 |
|---|---|---|
| Plan 来源 | inbound.order | stock.picking |
| Fact 持久化 | stock.picking 及其业务明细 | 重写 stock.move.line |
| 写入方式 | 验收明细采集 | 按托盘重新组织货物明细 |
| Validate | 对应验收 Method | 对应绑定 Method |

托盘绑定的明细重构由后端业务方法负责，包括数量守恒、LOT/SN 保留、预留关系及事务完整性。不得由 Builder 直接拼装通用 CRUD 替代业务方法。具体可重写状态、取消恢复机制及实际方法签名待源码确认。

## 5. 同一作业的货主差异

以下为入库验收的假设配置示例，并非现有货主的实际规则。

| 配置 | 货主 A | 货主 B | 货主 C | 货主 D |
|---|---|---|---|---|
| Plan 来源 | 入库订单 | 入库订单 | ASN 托盘明细 | 入库订单 |
| Plan 粒度 | 产品 | 产品+LOT | 托盘+产品 | 产品+SN |
| Fact 粒度 | 产品+数量 | 产品+LOT+数量 | 托盘+产品+LOT | 产品+SN |
| 扫码 | 产品 | 产品及批次 | 托盘及产品 | 多 SN 二维码 |
| 写 Fact | 对应 Method | 对应 Method | 对应 Method | 对应 Method |
| Validate | 对应 Method | 对应 Method | 对应 Method | 对应 Method |

建议支持作业类型的默认配置及项目专用配置，结合现有 wd_project_profile 选择配置。具体匹配优先级及默认回退规则待正式 SRS 确认。不得为货主差异建立 Runtime 代码分支。

## 6. ORM Action 配置

| 动作 | 职责 |
|---|---|
| Get Plan | 读取计划数据 |
| Get Fact | 读取已持久化的实际数据 |
| Save Fact | 保存或累加作业明细 |
| Update Fact | 修正作业明细 |
| Delete Fact | 删除错误采集明细 |
| Validate | 整票检查及业务确认 |
| Cancel | 整票取消 |
| Lock / Unlock | 作业锁获取与释放 |
| Resume | 恢复作业上下文 |
| Identify Barcode | 条码识别及结果返回 |

每个 ORM Action 可配置 Model、Method、Record IDs、Args、Kwargs、Result Mapping。动作名称是配置语义，不要求后端使用同名方法。通过统一 Action Registry / ORM Executor 执行，遵守方法授权、当前用户权限和业务约束。

不需要专门建立 Plan Provider 或 Fact Provider 执行引擎；二者本质上都是普通 ORM Action。现有方法可直接复用，只有接口不兼容或缺少业务能力时才新增适配方法。

## 7. Plan / Fact 异构维度

### 7.1 示例

Plan：

| 产品 | 计划数量 |
|---|---:|
| SKU001 | 100 |
| SKU002 | 200 |

Fact：

| 货位 | 托盘 | 产品 | 实际数量 |
|---|---|---|---:|
| A01 | P001 | SKU001 | 30 |
| A01 | P002 | SKU001 | 40 |
| A02 | P003 | SKU001 | 30 |
| A02 | P004 | SKU002 | 100 |
| A03 | P005 | SKU002 | 90 |

按产品汇总比较：

| 产品 | Plan | Fact | 差异（Fact − Plan） |
|---|---:|---:|---:|
| SKU001 | 100 | 100 | 0 |
| SKU002 | 200 | 190 | -10 |

Plan Dimension = Product；Fact Dimension = Location + Package + Product；Compare Dimension = Product。实际明细保留原始粒度，汇总比较不得改变持久化结构。

### 7.2 其他维度组合示例

| 场景 | Plan | Fact | Compare |
|---|---|---|---|
| 普通入库 | 产品 | 货位+托盘+产品 | 产品 |
| 批次入库 | 产品+LOT | 货位+托盘+产品+LOT | 产品+LOT |
| SN 数量验收 | 产品 | 托盘+产品+SN | 产品 |
| 指定 SN 出库 | 产品+SN | 货位+托盘+产品+SN | 产品+SN |
| 指定托盘出库 | 托盘+产品 | 货位+托盘+产品 | 托盘+产品 |
| 货位盘点 | 货位+产品 | 货位+托盘+产品+LOT | 货位+产品 |

### 7.3 比较策略（建议设计）

支持字段映射、分组汇总、数量比较、SN/托盘集合比较、缺失及额外对象识别。可通过 Compare Strategy 插件、自定义受控 JS 或 ORM Method 实现；不要求新增独立执行引擎，可复用现有插件及动作机制。

```json
{
  "compare": {
    "strategy": "group_sum",
    "plan_keys": ["product_id"],
    "fact_keys": ["product_id"],
    "plan_value": "planned_qty",
    "fact_value": "actual_qty"
  }
}
```

示例 JSON 仅表达配置意图，不是已确认的 Runtime Schema。比较需覆盖双方键集合，识别计划缺失、实际缺失及额外对象。比较结果用于展示；Validate 必须依据后端最新数据重新检查。

## 8. 组件与事件编排

### 8.1 基础组件库

| 组件 | 功能 |
|---|---|
| PageHeader / ContextBar | 标题、返回、当前作业上下文 |
| ScanInput | 扫码输入、回车事件、焦点管理 |
| TextInput / NumberInput | 文本及数量输入、默认值、校验绑定 |
| SelectInput | 对象或选项选择 |
| RecordCardList | 记录卡片列表、字段映射、行事件 |
| StatusMessage | 成功、错误、警告及状态提示 |
| ActionButton / ActionBar | 动作触发、条件启用、底部操作区 |
| Container / Section | 布局、分组及条件显示 |

### 8.2 通用作业与 WMS 复合组件库

| 组件 | 功能及配置边界 |
|---|---|
| OperationSelector | 作业单选择；数据源及选择事件可配置 |
| OperationSummary | 单据摘要、状态、进度 |
| UniversalScanner | 统一扫码入口、解析插件、ORM 识别及事件路由 |
| LocationSelector | 货位识别与选择 |
| PackageSelector | 托盘识别与选择 |
| ProductSelector | 产品识别与选择 |
| ProductTrackingInput | serial/lot/none 联动、数量默认值、确认及焦点事件 |
| PlanFactBoard | 异构数据映射、比较结果及差异显示 |
| OperationDetailEditor | 明细查看、修改、删除；绑定对应 ORM Action |
| SourceTargetSelector | 源/目标对象选择；支持多个来源或目标 |
| PackageContentViewer | 托盘货物明细展示；查询方法可配置 |
| OperationActionBar | Validate、Cancel、Exit 等动作及状态绑定 |

组件统一通过 Registry 注册，公开属性、事件、输入输出及配置元数据。复合组件可封装通用交互规则，但不得写死具体货主、业务模型或库存事务。TV-02 已有 OperationSummary、ProductTrackingInput、PlanFactBoard 的实验实现；其余为建议组件资产，不代表已完成开发。

### 8.3 插件库

| 插件类别 | 典型能力 |
|---|---|
| Validator | 必填、正数、负数、整数、范围、格式、重复、集合成员及比较校验 |
| Condition | 可见、启用、必填、事件分支及上下文判断 |
| Local Action | 设置变量、集合操作、焦点、消息、导航 |
| ORM Action | 授权方法调用、参数绑定、结果映射 |
| Barcode Parser | 普通条码、GS1、客户复合条码、多 SN 二维码 |
| Merge Strategy | 恢复已有对象、累加、替换、追加、拒绝、自定义 |
| Compare Strategy | 分组汇总、数量比较、集合比较、额外及缺失对象识别 |
| Custom JS | 受控的自定义校验或纯数据处理；隔离、超时及权限边界须验证 |

所有扩展应通过注册机制接入，不为单个作业或货主修改 Runtime。前端插件不得替代后端业务事务及权限校验。

### 8.4 作业与组件复用矩阵

● 表示典型使用，○ 表示按货主或业务配置选用，— 表示通常不需要。矩阵是设计建议，不是强制配置。统一扫码、作业摘要、明细编辑、操作栏等公共组件按需共享。

| 作业 | 货位选择 | 托盘选择 | 产品选择 | TrackingInput | PlanFactBoard | SourceTarget | 托盘内容 |
|---|---|---|---|---|---|---|---|
| 入库验收 | ○ | ○ | ● | ● | ● | — | ○ |
| 托盘货物绑定 | ○ | ● | ● | ● | ● | ○ | ● |
| 上架 | ● | ○ | ○ | ○ | ○ | ● | ○ |
| 拣货 | ● | ○ | ● | ● | ● | ○ | ○ |
| 出库检查 | ○ | ○ | ● | ● | ● | — | ○ |
| 出库发运 | ○ | ○ | ○ | ○ | ○ | ○ | ○ |
| 盘点 | ● | ○ | ● | ● | ○ | — | ○ |
| 库内移动 | ● | ○ | ○ | ○ | ○ | ● | ○ |
| 移库 | ● | ○ | ○ | ○ | ○ | ● | ○ |
| 报废 | ● | ○ | ● | ● | ○ | ○ | ○ |
| 拆托 | ○ | ● | ● | ● | ○ | ● | ● |
| 组托 | ○ | ● | ● | ● | ○ | ● | ● |

### 8.5 拆托与组托复用示例

| 配置项 | 拆托 | 组托 |
|---|---|---|
| 来源 | P001，100 件 | P003，40 件；P004，60 件 |
| 目标 | P002，转入 30 件；P001 保留 70 件 | P005，合计 100 件 |
| 对象关系 | 一个来源、一个或多个目标 | 一个或多个来源、一个目标 |
| 共享组件 | SourceTargetSelector、PackageSelector、ProductTrackingInput、PackageContentViewer、OperationDetailEditor | 同左 |
| 保存与确认 | 拆托对应 model.method | 组托对应 model.method |

示例仅说明组件复用；实际托盘生命周期、数量守恒、LOT/SN、预留及库存事务由各自业务 Method 处理。Runtime 不判断当前是拆托还是组托。

### 8.6 事件编排与 Plan / Fact 组件

PlanFactBoard 支持独立 Plan/Fact 数据绑定、字段映射、比较策略、显示列、明细操作及刷新动作，不写死 product_id、package_id、lot_id 等业务字段。

| 页面事件 | 动作编排示例 |
|---|---|
| 进入作业 | Lock → Get Plan → Get Fact |
| 扫描条码 | Identify Barcode → 条件路由 → 更新上下文 |
| 确认采集 | 前端校验 → Save Fact → Get Fact → 重新比较 |
| 修改或删除 | 对应 Method → Get Fact → 重新比较 |
| Validate | 后端 Validate → 根据结果提示或退出 |
| 退出 | Unlock |
| 恢复 | 获取有效作业锁 → 重新读取持久化数据 |

## 9. 已讨论的通用 PDA 作业约束

- 支持托盘管理和非托盘管理；支持货位、托盘、产品、LOT/SN 多层对象切换及重复扫描后恢复已有对象。
- SN 管理显示追踪输入、数量默认 1；LOT 管理显示批次及数量；仅数量管理隐藏追踪输入。LOT/普通数量默认空，可配置。
- 已确认的作业明细立即持久化，Validate 是整票检查及确认，不是首次保存。
- 支持明细查看、修改、删除；未完成当前产品输入不得切换对象。
- Plan 与 Fact 不一致时标红；需要一致的作业不得带差异确认，具体规则由业务 Method 决定，不能将此规则强加给所有盘点等作业。
- 同一票独占作业，退出解锁，异常由授权后台人员解锁；退出、刷新、重新登录后可恢复。
- 支持 GS1 复合条码及多 SN 二维码；批量 SN 中一个重复则整批拒绝，由后端保证原子性。
- 仅整票完成或取消，不考虑部分完成、多计量单位及额外效期、重量、照片等采集需求。

## 10. 架构边界

```text
PDA 页面配置（按作业/项目选择）
    ↓
通用 Runtime：Component / Variable / Event / Condition / Validator / Action
    ↓
WMS 可复用组件及插件（含可选 Plan / Fact 比较）
    ↓
Action Registry / ORM Executor
    ↓
各业务 model.method
    ↓
现有 Odoo 业务模型及库存事务
```

统一的是交互机制、组件契约、插件机制和动作执行机制，而不是业务数据模型。前端不直接承担库存事务、托盘归属、预留关系或 SN 唯一性的最终判断。

## 11. 后续技术验证建议

TV-02 已提供复杂交互的初步实验依据，但不能据此认定全部真实 WMS 作业已验证。后续 TV 应重点验证：

1. 入库验收以 inbound.order 为 Plan 来源，Fact 由对应 Method 持久化到 stock.picking。
2. 托盘绑定以 stock.picking 为 Plan 来源，由对应 Method 重构 stock.move.line。
3. 同一作业两个货主或项目使用不同 Plan/Fact 数据契约，共享 Runtime 和组件。
4. Plan 产品数量与 Fact 货位+托盘+产品数量异构粒度比较，覆盖多对一、额外对象、修改删除后重新汇总。
5. Validate 独立读取后端数据并执行实际业务规则，验证事务完整性和异常处理。
6. 不为适配业务修改 Runtime 核心或建立统一 Plan/Fact 持久化模型；必要的通用缺陷修复应记录并回归验证。

不建议为十二种作业分别开展十二轮 Runtime TV。代表性验证通过后，其余作业在正式实施中完成业务适配和验收。

## 12. 结论

PDA Builder 采用通用低代码 Runtime + WMS 组件插件库 + 可配置 ORM Action。Plan、Fact、Compare、Validate 四项独立配置，允许不同作业、不同货主及不同数据粒度。具体方法签名、项目配置解析规则、真实库存事务及取消恢复行为仍需后续 SRS 与源码验证。

## 13. 版本变更记录

- v1.0：作业数据、货主差异、ORM Action 与异构 Plan/Fact 设计。
- v1.1：补充五类作业模式、基础与复合组件库、插件库、十二种作业复用矩阵及拆托/组托示例；保留 v1.0 其余设计。
