# PDA WMS Builder — TV-01 最终验证报告

## 结论

TV-01 按最新调整仅作为 Runtime 基础能力冒烟测试，**四项浏览器验收通过**：JSON 页面渲染、Component Registry 动态组件渲染、配置事件调用 ORM Method、ORM 返回结果绑定并刷新界面。验证在隔离 Odoo 18 Community 数据库 `pda_tv01` 完成。

扫码 `TV01-PACKAGE-001` 后，浏览器网络请求调用已注册动作 `package.lookup`；ORM 返回包裹记录，页面出现 `Package found` 和 `TV01-PACKAGE-001` 记录卡片。初次请求确实触发了 ORM，但页面没有更新；原因是组件 prop 对象引用未变化，OWL 保留旧的子组件。修复后通过绑定版本 prop 触发动态组件重渲染，浏览器复测通过。

TV-01 到此结束，不再扩展 Package Lookup 或 Product Lookup 功能。TV-02 将按独立的技术验证方案推进。

## 验收结果

| 验收项 | 结果 | 证据 |
| --- | --- | --- |
| JSON 页面定义驱动页面渲染 | 通过 | `package_lookup.json` 返回组件定义，页面显示扫码区、状态及记录列表。 |
| Component Registry 动态加载 | 通过 | Runtime 依据 JSON 的 `type` 从 `pda_runtime_components` 解析并渲染 PageHeader、ScanInput、StatusMessage、RecordCardList、ActionBar 等组件。 |
| 配置事件调用 ORM Method | 通过 | 扫描事件调用已注册 key `package.lookup`，服务端执行 `stock.quant.package.search_read`。浏览器网络响应包含 `TV01-PACKAGE-001`。 |
| ORM 结果绑定及界面刷新 | 通过 | 绑定到 `state.records`、`state.selected`，消息更新为 `Package found`，显示相应包裹卡片。 |
| 自动化回归 | 通过 | Odoo post-tests：9 项，0 failures、0 errors。日志：`/private/tmp/pda_tv01_final_test.log`。 |

本轮使用浏览器输入模拟扫描并按 Enter；未验证实际 PDA 扫码枪或摄像头。

## 实现与复用

- 一个 `PdaRuntime` 和通用 OWL 模板解析 JSON，不按业务场景建立专用页面 JS/XML。
- `static/src/js/components.js` 使用 Odoo `registry.category("pda_runtime_components")` 注册组件。
- `models/action_registry.py` 中的服务端 Registry / Executor 以登记的 model.method 为目标，限制动作 key、权限、调用类型、参数及返回大小。
- `package.lookup` 直接注册调用 `stock.quant.package.search_read`；本次冒烟未增加 Adapter，也没有修改库存。
- UI 绑定刷新修复位于 `static/src/js/runtime.js`、`static/src/xml/runtime.xml`、`static/src/js/components.js`：事件完成后递增通用绑定版本并传给组件。

## 依赖边界

TV-01 manifest 依赖仅为 `web`、`stock`。隔离数据库中 `wd_barcode_lite_core` 状态为未安装；官方 `stock_barcode` 在当前 Community 环境为不可安装。TV-01 没有通过依赖或资产路径要求安装它们，也没有修改这两个模块。

## 自动化测试

在临时数据库执行更新与测试：

```bash
PYTHONPATH=../odoo-18.0 python3 ../odoo-18.0/odoo-bin \
  --addons-path=../odoo-18.0/addons,addons,tv \
  --db_host=127.0.0.1 --db_port=55432 --db_user=lijianqiang \
  --database=pda_tv01 --without-demo=all \
  --update=pda_wms_builder_tv01 --test-enable \
  --test-tags=/pda_wms_builder_tv01 --stop-after-init --no-http \
  --logfile=/private/tmp/pda_tv01_final_test.log
```

| 检查 | 结果 |
| --- | --- |
| ORM 查询与结果形状 | 通过 |
| 受控实验写入与 record IDs 调用 | 通过 |
| 未注册动作、无权限用户及非法参数拒绝 | 通过 |
| 查询限制和两个 JSON 定义的公共组件 | 通过 |
| 汇总 | **9 tests，0 failed，0 errors** |

## 未覆盖范围

TV-01 不证明完整仓库作业、Product Lookup 浏览器流程、真实库存动作、离线使用、硬件扫码、复杂作用域、Plan / Fact、作业锁或可视化设计器。上述事项归入 TV-02 方案或之后的真实业务验证，不把 TV-01 冒烟结果视为仓储业务验收。
