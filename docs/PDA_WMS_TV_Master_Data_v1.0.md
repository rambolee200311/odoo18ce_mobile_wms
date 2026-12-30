# PDA WMS Builder — 技术验证主数据 v1.0

- 日期：2026-12-29
- 用途：TV-02 连续采集、TV-03 真实托盘作业、TV-04 真实非托盘作业
- 环境：独立非生产 Odoo 18 测试数据库
- 数据性质：全部为虚构测试数据，不使用真实客户库存。

## 1. 设计原则

- 两种管理场景共用产品、联系人及仓库主数据；使用不同库位及测试单据隔离作业。
- 覆盖 SN、LOT、仅数量三种追踪方式；每个产品仅使用一个计量单位 Units。
- 货位、托盘、产品条码互不冲突；产品内部编号与条码均可识别。
- 批次及 SN 必须关联对应产品及公司；主数据存在不代表已有库存或已采集。
- 以下模型为 Odoo 标准模型；客户、项目与仓库的实际业务关联按现有模块源码确认，不新增管理模式字段。

## 2. 联系人（res.partner）

| 测试键 | 名称 | 类型/用途 | 国家 | 城市 | 邮编 |
|---|---|---|---|---|---|
| TV-C001 | TV Pallet Customer | 托盘管理货主 | NL | Rotterdam | 3089 AA |
| TV-C002 | TV Non-Pallet Customer | 非托盘管理货主 | NL | Rotterdam | 3089 AB |
| TV-S001 | TV Supplier | 入库供应商 | NL | Rotterdam | 3089 AC |
| TV-D001 | TV Delivery Customer | 出库收货方 | NL | Utrecht | 3542 AA |

以上地址仅为测试占位，不用于实际配送。使用当前测试公司，不额外创建公司；如需项目档案，按现有模型分别建立 TV-PALLET、TV-NONPALLET，并关联对应货主。

## 3. 产品（product.template / product.product）

全部为可跟踪库存的 Goods（Odoo 18 中启用 Track Inventory），计量单位 Units，禁止多计量单位换算测试。

| 内部编号 default_code | 产品名称 | barcode | tracking | 用途 |
|---|---|---|---|---|
| TV-SN01 | TV Serial Product A | TV-BC-SN01 | serial | 单 SN、批量 SN、重复 SN |
| TV-SN02 | TV Serial Product B | TV-BC-SN02 | serial | 产品切换、SN 产品归属 |
| TV-LOT01 | TV Lot Product A | TV-BC-LOT01 | lot | 多批次、重复批次累加 |
| TV-LOT02 | TV Lot Product B | TV-BC-LOT02 | lot | 产品切换、批次归属 |
| TV-QTY01 | TV Quantity Product A | TV-BC-QTY01 | none | 数量录入、修改、累加 |
| TV-QTY02 | TV Quantity Product B | TV-BC-QTY02 | none | 多产品及数量差异 |

## 4. 仓库（stock.warehouse）

| 仓库名称 | code | 用途 |
|---|---|---|
| TV Rotterdam Warehouse | TVRT | 托盘及非托盘连续作业 |
| TV Backup Warehouse | TVBK | 跨仓货位/托盘归属异常测试 |

仓库由 ORM 创建，复用自动生成的 view_location_id、lot_stock_id 及作业类型，不手工重复创建标准 Stock 根货位。

## 5. 货位（stock.location）

均为 internal 类型，父级为对应仓库的 lot_stock_id。

| 货位名称 | barcode | 仓库 | 用途 |
|---|---|---|---|
| PAL-A01 | TV-LOC-A01 | TVRT | 托盘作业货位 A |
| PAL-A02 | TV-LOC-A02 | TVRT | 托盘作业货位 B |
| NON-B01 | TV-LOC-B01 | TVRT | 非托盘作业货位 A |
| NON-B02 | TV-LOC-B02 | TVRT | 非托盘作业货位 B |
| EX-C01 | TV-LOC-C01 | TVBK | 跨仓异常 |

## 6. 托盘（stock.quant.package）

托盘码使用 name；实际识别字段以现有 ORM Method 为准。

| 托盘码 | 预期作业货位 | 用途 |
|---|---|---|
| TV-P001 | TV-LOC-A01 | 混合产品、重复进入 |
| TV-P002 | TV-LOC-A01 | 同货位第二托盘 |
| TV-P003 | TV-LOC-A02 | 切换货位 |
| TV-P004 | TV-LOC-A02 | 同货位第二托盘 |
| TV-P005 | TV-LOC-C01 | 跨仓/货位归属异常 |

注意：标准 Odoo package 的实际库位由库存 quant 等事实决定，不能把上表的预期货位直接当作已存在的库存归属。TV-02 可通过实验作业数据建立关联；真实库存 TV 使用标准库存业务方法建立实际归属。非托盘场景不使用 package。

## 7. 序列号（stock.lot，产品 tracking=serial）

下表范围按两位数字展开，每个 SN 独立创建一条记录。

| 产品 | SN 范围（含首尾） | 数量 | 用途 |
|---|---|---:|---|
| TV-SN01 | TV-SNA-01 至 TV-SNA-12 | 12 | 托盘场景 |
| TV-SN01 | TV-SNA-21 至 TV-SNA-28 | 8 | 非托盘场景 |
| TV-SN02 | TV-SNB-01 至 TV-SNB-08 | 8 | 托盘场景 |
| TV-SN02 | TV-SNB-21 至 TV-SNB-24 | 4 | 非托盘场景 |

合计 32 条。每个 SN 对应一件产品；不因创建 stock.lot 而产生库存。

## 8. 批次（stock.lot，产品 tracking=lot）

| 产品 | 批次名称 name | 用途 |
|---|---|---|
| TV-LOT01 | TV-LA-01 | 首次采集及重复累加 |
| TV-LOT01 | TV-LA-02 | 同产品第二批次 |
| TV-LOT01 | TV-LA-03 | 非托盘场景 |
| TV-LOT01 | TV-LA-04 | 非托盘第二批次 |
| TV-LOT02 | TV-LB-01 | 第二产品批次 |
| TV-LOT02 | TV-LB-02 | 第二产品第二批次 |
| TV-LOT02 | TV-LB-03 | 非托盘场景 |

合计 7 条；不配置生产日期、保质期等附加采集字段。

## 9. 建议配套作业计划（非主数据）

以下是 TV-02 实验作业的目标 Plan，初始 Fact 均为 0。不是库存初始化，也不是正式业务单据模型定义。

### 9.1 托盘场景 TV-OP-P01

| 货位 | 托盘 | 产品 | LOT/SN | Plan |
|---|---|---|---|---:|
| A01 | P001 | TV-SN01 | TV-SNA-01 至 05 | 5 |
| A01 | P001 | TV-LOT01 | TV-LA-01 | 15 |
| A01 | P001 | TV-LOT01 | TV-LA-02 | 20 |
| A01 | P001 | TV-QTY01 | — | 30 |
| A01 | P002 | TV-SN01 | TV-SNA-06 至 08 | 3 |
| A01 | P002 | TV-LOT02 | TV-LB-01 | 12 |
| A02 | P003 | TV-SN02 | TV-SNB-01 至 04 | 4 |
| A02 | P003 | TV-QTY02 | — | 25 |
| A02 | P004 | TV-SN01 | TV-SNA-09 至 12 | 4 |
| A02 | P004 | TV-LOT02 | TV-LB-02 | 18 |

合计 136 件。表中 A01/P001 等为对应完整测试码的简写；SN 范围同样使用完整前缀展开。

### 9.2 非托盘场景 TV-OP-N01

| 货位 | 产品 | LOT/SN | Plan |
|---|---|---|---:|
| B01 | TV-SN01 | TV-SNA-21 至 24 | 4 |
| B01 | TV-LOT01 | TV-LA-03 | 15 |
| B01 | TV-LOT01 | TV-LA-04 | 10 |
| B01 | TV-QTY01 | — | 20 |
| B02 | TV-SN01 | TV-SNA-25 至 28 | 4 |
| B02 | TV-SN02 | TV-SNB-21 至 24 | 4 |
| B02 | TV-LOT02 | TV-LB-03 | 12 |
| B02 | TV-QTY02 | — | 25 |

合计 94 件。无托盘字段依赖。

## 10. 复合条码测试数据

### 10.1 客户自定义多 SN 二维码

以下为测试专用 JSON payload，不声称是 GS1 标准格式。可通过可插拔 Parser 解析；先用文本模拟扫码，再用真实二维码设备验证。

```json
{"product":"TV-BC-SN01","sns":["TV-SNA-01","TV-SNA-02","TV-SNA-03"]}
```

首次扫描：全部保存，Fact +3。

```json
{"product":"TV-BC-SN01","sns":["TV-SNA-03","TV-SNA-04","TV-SNA-05"]}
```

在首次扫描成功后执行：已有 SN 重复，整批拒绝，Fact 不变，04/05 不保存。

```json
{"product":"TV-BC-SN01","sns":["TV-SNA-04","TV-SNA-04"]}
```

二维码内部重复：整批拒绝。

```json
{"product":"TV-BC-SN01","sns":["TV-SNA-04","TV-SNB-01"]}
```

产品归属异常：由业务 Method 校验；本测试建议整批拒绝。

### 10.2 GS1 测试样本

使用独立测试 GTIN `09506000134352` 映射 TV-LOT01（测试映射，不替换主条码）。人可读示例 `(01)09506000134352(10)TV-LA-01`；实际扫码字符串由符合 GS1 规则的编码器生成，验证 AI(01)、AI(10) 及必要的分隔符处理。多 SN JSON 与 GS1 解析器分别验证，不混淆两种格式。

## 11. 测试账号及验收要点

建议创建两个非管理员 PDA 操作账号 TV-OPERATOR-A、TV-OPERATOR-B，以及一个具有后台解锁权限的测试管理账号 TV-SUPERVISOR。权限组复用现有授权机制；不在文档中写入密码。

| 验证项 | 数据及预期 |
|---|---|
| 统一扫码 | A01→P001→TV-BC-LOT01→TV-LA-01，输入 10 后确认，再次进入输入 5，Fact=15 |
| 输入完成控制 | LOT 已输入但数量未确认，扫描 P002，不允许切换 |
| SN 自动保存 | TV-SNA-01 有效采集立即保存，下一次可扫任意合法对象 |
| 批量 SN | 使用第 10 节样本，验证全成全败；与单 SN 用例独立重置或使用独立单据 |
| 产品联动 | 分别扫描 SN01、LOT01、QTY01，验证输入框及默认值 |
| 数量修正 | QTY01 Plan=30，Fact=31 标红且 Validate 拒绝；修改为 30 后恢复一致 |
| 作业恢复 | 采集后退出、刷新或重新登录，已保存 Fact 不丢失 |
| 独占锁 | A 获取锁后 B 被拒；A 正常退出或后台解锁后 B 可进入，旧会话不可继续写入 |
| 归属校验 | 当前 A01 扫 P005，由注册 Method 决定允许或拒绝；分别验证配置的两种策略 |
| 非托盘 | B01/B02 直接扫描产品，无 package 依赖 |
| 最终确认 | 全部 Plan/Fact 一致后整票 Validate；存在差异时等待后台处理 |
| 整票取消 | 使用独立测试单据验证，不允许部分取消；具体库存影响由真实业务 Method 决定 |

## 12. 数据准备及复用要求

1. 使用 ORM 按公司、测试键或实际唯一键幂等创建主数据，发现冲突时报告，不覆盖真实记录。
2. 顺序：联系人及项目（如需要）→ 产品 → 仓库 → 货位 → 托盘 → LOT/SN → 测试账号 → 实验作业计划。
3. 输出实际创建的模型、ID、编码及失败项；核对条码识别方法支持内部编号、主条码及解析后的标识。
4. TV-02 不创建真实库存；TV-03/04 根据具体收货、移位、拣货或盘点场景另行准备库存和正式业务单据，不能直接写 quant 代替正常业务流程。
5. 测试数据应支持独立重置或新建作业单据，避免重复 SN、作业锁及历史 Fact 污染其他用例。
6. 本文是数据设计，不代表已创建数据库记录；现有自定义模型、项目字段及方法签名须由源码确认。
