# TV-03 Runtime 核心冻结差异报告

TV-03 扩展实现和浏览器验收前后，TV-01 Runtime 冻结清单中 7 个文件的 SHA-256 与冻结基线完全一致。工作目录没有 Git 仓库元数据，因此用受控文件哈希验证，不声称存在可用的 Git diff 或提交号。

核对命令：

```bash
python3 - <<'PY'
import hashlib
from pathlib import Path
for line in Path('tv/docs/runtime_core_freeze_baseline.sha256').read_text().splitlines():
    expected, relative_path = line.split(maxsplit=1)
    actual = hashlib.sha256(Path(relative_path.strip()).read_bytes()).hexdigest()
    print('MATCH' if expected == actual else 'MISMATCH', relative_path.strip(), actual)
PY
```

| 冻结文件 | SHA-256 | 结果 |
| --- | --- | --- |
| `pda_wms_builder_tv01/static/src/js/barcode_runtime_base.js` | `a146ecf79226bf8978c2c65a334d9a66db13e82f77e557c99b3a2312bb4e3d65` | MATCH |
| `pda_wms_builder_tv01/static/src/js/components.js` | `53b01d2c634bc9d4f93997d471924778dffc928725d36f4d8ff7cf18a0959527` | MATCH |
| `pda_wms_builder_tv01/static/src/js/runtime.js` | `e5bdfd9d64e4cb473fc7dfb9de3dbe11848a421738f8b061b959911c69572066` | MATCH |
| `pda_wms_builder_tv01/static/src/js/main.js` | `58a080574b33e441eff3a8251e40344ab50129540c952f9039fc8c5512911e7d` | MATCH |
| `pda_wms_builder_tv01/static/src/js/actions.js` | `f0e183984f29a61224aee4ad19384743449755a543554563adcae8aeaddd9260` | MATCH |
| `pda_wms_builder_tv01/static/src/xml/runtime.xml` | `049a234772b007987a6e6f3ec0107147db7ffda54808f3612c67f475d08c205d` | MATCH |
| `pda_wms_builder_tv01/models/action_registry.py` | `22dbf9d6d6b22e872a4b20d579ceb74321e1ade51f39f65a34e8e9bbe1c28b11` | MATCH |

结论：新增业务调用、差异比较、真实 move line 保存/修改/删除、托盘 package 绑定及两份业务页面 JSON 都在独立 `pda_wms_builder_tv03_extension` addon 内实现；Runtime 没有加入 WorldDepot、产品、LOT/SN 或仓库专用分支。
