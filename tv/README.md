# PDA WMS Builder 技术验证目录

此目录放置 PDA WMS Builder TV-01/TV-02 实验模块、主数据脚本和对应验证文档，不与现有仓库业务模块混放。

```text
tv/
├── pda_wms_builder_tv01/   # 通用 Runtime 和基础组件
├── pda_wms_builder_tv02/   # WMS 复合组件、插件、模拟作业 ORM
├── scripts/                # 可重复执行的 TV-02 主数据初始化
└── docs/                   # TV-01 / TV-02 方案、E2E 记录和报告
```

从仓库根目录运行 Odoo 时，把 `tv` 增加到 addons path：

```bash
--addons-path=../odoo-18.0/addons,addons,tv
```

安装模块名分别为 `pda_wms_builder_tv01`、`pda_wms_builder_tv02`；TV-02 依赖 TV-01 和标准 `stock`，不依赖 `stock_barcode` 或 `wd_barcode_lite_core`。已有正式模块路径和业务代码保持原位。
