# TV-02 Runtime 核心差异检查报告

## 结论

独立插件与盘点页面补充实现期间，TV-01 Runtime 冻结文件没有改动。工作区没有 Git 仓库元数据，不能提供提交 SHA 或可信的 `git diff`；本报告以 TV-01 冻结时记录的 SHA-256 清单作为基线核验。

复核命令：

```bash
shasum -a 256 -c tv/docs/runtime_core_freeze_baseline.sha256
```

复核结果：清单内 **7 个文件全部 OK**。本次独立扩展入口修复仅修改 `pda_wms_builder_tv02_extension` addon：`cycle_count_components.js` 显式导入同 addon 的 Registry 插件模块，且 Hoot 测试改为只导入该复合组件，以验证插件能经独立 addon 入口实际注册。没有修改 TV-01 运行时、核心组件、核心动作执行器、基础条码解析器或服务端 Action Registry。

## 冻结文件核验

| 冻结文件 | SHA-256 | 结果 |
| --- | --- | --- |
| `pda_wms_builder_tv01/static/src/js/barcode_runtime_base.js` | `a146ecf79226bf8978c2c65a334d9a66db13e82f77e557c99b3a2312bb4e3d65` | OK |
| `pda_wms_builder_tv01/static/src/js/components.js` | `53b01d2c634bc9d4f93997d471924778dffc928725d36f4d8ff7cf18a0959527` | OK |
| `pda_wms_builder_tv01/static/src/js/runtime.js` | `e5bdfd9d64e4cb473fc7dfb9de3dbe11848a421738f8b061b959911c69572066` | OK |
| `pda_wms_builder_tv01/static/src/js/main.js` | `58a080574b33e441eff3a8251e40344ab50129540c952f9039fc8c5512911e7d` | OK |
| `pda_wms_builder_tv01/static/src/js/actions.js` | `f0e183984f29a61224aee4ad19384743449755a543554563adcae8aeaddd9260` | OK |
| `pda_wms_builder_tv01/static/src/xml/runtime.xml` | `049a234772b007987a6e6f3ec0107147db7ffda54808f3612c67f475d08c205d` | OK |
| `pda_wms_builder_tv01/models/action_registry.py` | `22dbf9d6d6b22e872a4b20d579ceb74321e1ade51f39f65a34e8e9bbe1c28b11` | OK |

## 实际代码变更边界

- **未修改**：TV-01 Runtime 冻结清单中的 JS、XML、Python 文件。
- **修改**：独立扩展 addon 的 `static/src/js/cycle_count_components.js`、`static/tests/cycle_count_runtime.test.js`，用于建立组件入口到插件注册的显式依赖并验证它。
- **修改**：独立扩展 addon 的 `data/pages/cycle_count.json` 使用新注册的 `tv02_isolated_js` 校验器。
- **无 Git diff 的限制**：目录不是 Git checkout。可复核的证据为冻结哈希校验、文件路径审查、独立 addon 测试和真实浏览器保存链，不将其描述为 Git diff clean。
