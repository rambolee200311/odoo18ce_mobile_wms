# PDA WMS Builder — TV-01 技术验证方案

## 目标与边界

TV-01 使用一个业务无关的 OWL Runtime，从服务端获准的 JSON 页面定义渲染 PDA 页面，并通过服务端动作注册表调用 Odoo ORM。托盘查询和产品查询只由两份页面 JSON 决定；Runtime 不识别托盘、产品、批次、库位或仓库模式。

本验证在独立目录 `tv/pda_wms_builder_tv01` 和临时 Odoo 数据库中进行，不改动 `stock_barcode_lite`、`wd_barcode_lite_core` 等现有模块的业务代码。验证范围不包括真实收货、移位、拣货或库存过账。

## 结构与调用顺序

1. 菜单客户端动作携带 `page_key`，Runtime 调用 `pda.runtime.service.get_page_definition`。
2. 服务端只返回两个显式发布的 JSON 文件；页面 JSON 由 `Component Registry` 映射为已加载的通用 OWL 组件。
3. 页面事件产生 `event` 数据并解析 `$ref` 绑定，Runtime 调用 `pda.runtime.executor.execute_action(key, args, kwargs, record_ids)`。
4. Executor 从 `pda.runtime.action` 查找动作；页面不能传入模型名或方法名。服务端检查用户组、模型访问权、记录规则、参数形状和返回体大小，再调用已登记的公开 ORM 方法。
5. 响应绑定到 `result` 和 `state`，组件响应式刷新；Runtime 显示提示、恢复扫码焦点，或按白名单加载下一页面。

通用变量根为 `app`、`page`、`context`、`state`、`event`、`result`。绑定语法使用 `{"$ref":"state.quantity"}`；目标状态使用 `assign`；可见条件使用声明式 `visibleWhen` / `disabledWhen`，不执行任意表达式或 JavaScript。

## 业务动作

| 注册 key | 直接调用的 ORM 方法 | 类型 | TV-01 权限 / 校验 |
| --- | --- | --- | --- |
| `package.lookup` | `stock.quant.package.search_read` | 只读，模型方法 | Runtime User 组；限制 fields、domain 长度及最多 20 条结果 |
| `product.lookup` | `product.product.search_read` | 只读，模型方法 | Runtime User 组；限制 fields、domain 长度及最多 20 条结果 |
| `demo.record_scan` | 实验模型 `pda.runtime.demo.scan.action_record_scan` | 最小受控写入 | Runtime User 组；正数量、存在的产品、条码长度和数量上限 |
| `demo.mark_reviewed` | 实验模型记录集 `action_mark_reviewed` | record IDs 写入 | Runtime Admin 组；逐记录 ACL / record rule 检查 |

前两项直接注册 Odoo ORM `search_read`，不编写 Adapter。后两项是隔离验证用的最小实验方法，不修改或代替真实仓储业务校验。

## 组件及交互

统一组件类型：`PageHeader`、`ScanInput`、`TextInput`、`NumberInput`、`RecordCardList`、`StatusMessage`、`ActionButton`、`ActionBar`。通过 Odoo `registry.category("pda_runtime_components")` 注册，JSON 的 `type` 决定渲染组件。扫码输入支持实体扫码枪输入和页面输入框 Enter 提交；处理中扫码进入有界队列，结束后恢复焦点。连续扫码队列上限为 20，溢出提示用户稍候。

Runtime 使用实验模块内的 `BarcodeRuntimeBase`，从 `wd_barcode_lite_core.BaseBarcodePage` 抽取通用硬件输入监听、定时器清理、基础消息和错误格式化能力。实测 Odoo 会拒绝已安装模块加载未安装 addon 的静态资产，因此不直接引用未安装模块的 JS，也不要求安装带 Enterprise 依赖的 `wd_barcode_lite_core`。组件注册方式沿用 `eh_board` 使用 Odoo registry category 的模式；没有导入其看板编辑器或分析业务组件。

UI 使用 Mobile WMS 参考图的深色页头、浅色内容区、扫码卡片、记录卡片和固定底部操作栏。列表和页面数据均由配置驱动。

## 场景定义

- `data/pages/package_lookup.json`：扫描托盘/包裹条码（映射到 Odoo `stock.quant.package.name`），调用 `package.lookup`，显示包裹名、库位及包裹类型。
- `data/pages/product_lookup.json`：扫描产品条码，调用 `product.lookup`，显示产品及单位；录入数量后调用 `demo.record_scan` 保存实验记录。

两页使用同一个 `PdaRuntime`、同一份组件 Registry 和同一个 Action Executor。页面差异完全来自 JSON 的节点、绑定和动作 key。

## 自动化与浏览器验收

自动化测试覆盖直接 ORM 查询、最小受控写入、record IDs 调用、未注册动作、缺少动作权限、非法参数、查询上限及两个 JSON 配置的组件共享。测试运行命令在本机隔离环境为：

```bash
PYTHONPATH=../odoo-18.0 python3 ../odoo-18.0/odoo-bin \
  --addons-path=../odoo-18.0/addons,addons,tv \
  --db_host=127.0.0.1 --db_port=55432 --db_user=lijianqiang \
  --database=pda_tv01 --without-demo=all --update=pda_wms_builder_tv01 \
  --test-enable --test-tags=/pda_wms_builder_tv01 --stop-after-init
```

浏览器验收需使用临时数据库 `pda_tv01` 上的 Odoo Web 登录，打开 Package lookup 和 Product lookup 两页，完成实际 ORM 查询及实验写入，并保存页面截图。真实登录依赖用户手动完成认证。

## 完成进入真实仓库作业验证的条件

1. 在具备真实 `wd_barcode_lite_core` 及 Enterprise `stock_barcode` 的测试环境验证组合安装和 Web 资产兼容。
2. 将真实入库、出库、移位及盘点流程拆解为已存在且可注册的业务方法，逐一确认签名、返回结构、幂等性、权限和 record rules；有差异再添加 Adapter。
3. 对真实库存操作增加服务端权限、并发与重复扫描测试；Runtime 只负责交互状态，不复刻库存规则。
4. 完成 PDA 扫码枪/移动端浏览器实机验证后再评估视觉设计器与配置发布流程。
