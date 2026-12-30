# PDA WMS Builder — TV-02 浏览器 E2E 记录

## 执行环境

- Odoo：18.0 Community，真实 Odoo 浏览器页面。
- 数据库：隔离非生产库 `pda_tv01`，HTTP `127.0.0.1:8071`。
- 页面：托盘 `tv02_pallet_operation` / `TV-OP-P01`；非托盘 `tv02_nonpallet_operation` / `TV-OP-N01`。
- 作业模式：浏览器扫码输入框键入测试码并按 Enter；未连接实体扫码枪或摄像头。
- E2E 时点：2026-12-29。项目目录已保存盘点差异完成图和失效会话拒写图，见本文件末尾。

## 托盘作业：TV-OP-P01

| 步骤 | 浏览器操作 | 结果 |
| --- | --- | --- |
| 货位和托盘切换 | 扫描 A01、P001/P002，再切换 A02、P003/P004 | 两个货位、每个货位两个托盘均完成作业。 |
| 产品追踪 | 对 SN、LOT、数量管理产品扫描并采集 | 同一托盘上采集多种产品；serial 固定数量 1，Lot 和 none 数量输入联动。 |
| LOT 恢复累加 | 在 P001 下对 TV-LA-01 先采集 5，再次进入该 Lot 并采集 10 | Fact 合并为 15；重复进入对象本身未增加数量。 |
| SN 批量二维码 | 成功提交 SNA-01/02；随后提交 SNA-03 + 已存在 SNA-01 | 第二批被拒，服务端提示重复序列号且不保存 SNA-03；之后单独采集 SNA-03/04/05。 |
| 未确认输入保护 | Lot 输入未确认时扫描另一个对象 | UI 阻止切换并提示先确认或清除当前输入。 |
| Plan / Fact 差异 | 将 TV-LA-01 Fact 从 15 改为 14 | 差异标红、差异计数为 1、Validate 禁用；恢复为 15 后差异消失。 |
| 恢复与最终确认 | 退出释放锁后刷新页面，查看 Fact 后执行整票 Validate | 数据恢复，Plan=136、Fact=136、0 差异；单据状态变为 `done`。 |

最终状态截图工具输出中显示 `TV-OP-P01 / done / Plan 136 / Fact 136 / 0 differences`。中间态截图显示差异高亮和 Validate 禁用。这两张 TV-OP 页面截图仅保留在会话输出中，未导出到项目；下方列出的两张盘点补充验证截图已实际保存到项目目录。

## 非托盘作业：TV-OP-N01

| 步骤 | 浏览器操作 | 结果 |
| --- | --- | --- |
| 货位 | 扫描 B01、B02，未扫描托盘码 | 两个货位作业成功，页面不需要 package 节点。 |
| LOT / GS1 | 扫描 `(01)09506000134352(10)TV-LA-03`，并扫描批次 TV-LA-04、TV-LB-03 | GS1 GTIN 映射到 TV-LOT01，AI(10) 批次被识别并按数量保存；普通 Lot 同样可识别。 |
| 数量管理未知码 | 选中 tracking=`none` 产品后扫描 `NOT-LOT-SHOULD-NOT-ACCEPT` | 未接受为 Lot/SN，Fact 保持不变。 |
| SN 与数量 | 扫描两个序列产品的 SN，录入 LOT 和数量产品 | Fact 即时写入；Plan/Fact 汇总为 94/94。 |
| 整票取消 | 点击 `Cancel entire operation` | 状态为 `cancelled`，数据库保留实验 Fact 作为本次验证记录；真实库存未改变。 |

最终状态截图工具输出中显示 `TV-OP-N01 / cancelled / Plan 94 / Fact 94 / 0 differences`。页面显示两个货位、多条 LOT/SN/数量 Fact 和整票取消消息。

## ORM 只读核对

最终浏览器操作后执行 Odoo shell 查询并断言：

| 单据 | 状态 | Plan 行 / 数量 | Fact 行 / 数量 | 活跃锁 |
| --- | --- | ---: | ---: | --- |
| TV-OP-P01 | `done` | 22 / 136 | 22 / 136 | 否 |
| TV-OP-N01 | `cancelled` | 17 / 94 | 17 / 94 | 否 |

六个 TV 测试产品对应 `stock.quant` 数量为 **0**。模块自动化测试另外断言 Fact 写入不改变库存 quant。

## 补充浏览器 E2E

补充任务又完成了以下真实浏览器操作：

- A 进入 `TV-CC-01` 后 B 被活动锁拒绝；A 正常退出后 B 进入并恢复 Fact。
- 管理员强制解锁后，B 的旧 session token 提交被服务端拒绝，Fact 未变化；A 重新进入后恢复已有 Fact 并继续作业。
- 在盘点页面删除一条可恢复的 Fact，页面列表刷新且 Fact 移除；重新采集后可继续累计。
- 新增页面 `TV-CC-02` 以 22 行、Plan 136 的盘点票作实际扩展校验：A 扫描货位、托盘、LOT 产品、LOT 并输入数量 2。第一次保存暴露 `tv02_isolated_js` 未注册，未写 Fact；修复扩展组件入口后重进同票，JSON Validator 通过并显示 `Count fact saved`。ORM 确认 1 行 Fact、数量 2、锁已释放、`stock.quant` 为 0。
- Hoot 在真实 Odoo 浏览器运行 `@pda_wms_builder_tv02_extension`，最终 7/7 通过。四个 JS 用例验证参数/返回/跨页复用、异常恢复、无限循环超时以及 DOM/host Runtime/网络隔离边界。

补充步骤详情见 [TV-02 补充浏览器 E2E 记录](tv02_supplementary_e2e_record.md)。

关键截图已保存：

- [盘点完成与差异高亮](screenshots/cycle_count_confirmed_variance.jpg)
- [失效会话写入被拒绝](screenshots/cycle_count_stale_rejected.jpg)

## 尚未由浏览器 E2E 覆盖

- 未用物理扫码设备验证字符输入节奏、硬件焦点行为或摄像头。
- 未对浏览器/Worker 实现做安全漏洞或操作系统进程级隔离测试；当前结论只适用于管理员审核的可信脚本。
- 当前任务不验证真实 WMS 库存 Method，也不改变真实库存。
