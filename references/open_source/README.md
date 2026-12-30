# 开源 Builder 源码研究参考集

本目录仅存放源码研究用的浅克隆或稀疏检出，不属于 BeeSmart PDA Builder addon，也不应加入正式产品运行时。检出时间：2026-12-30。没有安装依赖或启动这些项目。

| 项目 | 上游仓库 | 分支 / Commit | 源码或包版本 | 声明许可证 | 本地范围 |
|---|---|---|---|---|---|
| eh_board | https://github.com/rambolee200311/odoo18ce_dashboard | main / f1679f5d5e857f5e1c629577264fa688b75f1926 | Odoo addon 18.0.7.2.0 | OPL-1 | odoo18ce_dashboard 仓库，仅 eh_board 子目录；与 addons/eh_board 的 registry.js、grid.js 已比对一致 |
| AMIS | https://github.com/baidu/amis | master / b07b9e53a69eacb5dc179b17f28fe8b7e86092c5 | amis、amis-core、amis-editor、amis-editor-core 6.13.0 | 仓库根 Apache-2.0；amis-editor 与 amis-editor-core package.json 声明 ISC | 稀疏检出 packages/amis、amis-core、amis-ui、amis-editor、amis-editor-core；amis-editor 源码实际在主仓库 |
| Form Create Designer | https://github.com/xaboy/form-create-designer | next / d5ef39661ee516d2e82400ecc8f679bffe1fa6a9 | @form-create/vant-designer 3.6.0 | MIT | 仓库源码；核心检查 packages/vant |
| Form Create Runtime | https://github.com/xaboy/form-create | next / ac09bcc7e841a0dd129c5d93093a8d9fbbbc90c5 | @form-create/vant 3.3.8 | MIT | 仓库源码；用于验证 Designer 的 Rule / Renderer / 动态联动配套关系 |
| Epage Designer | https://github.com/didi/epage | master / 0c9dc523a6ff35c50f1deb81111524bea3467725 | epage 0.7.4 | MIT | 仓库源码 |
| Epage Mobile Renderer | https://github.com/epage-team/epage-vant | dev / dc1a4d17a9ce327f6ffd9ecd4d9958a78006de80 | epage-vant 0.6.1 | MIT | 仓库源码；用于检查移动组件渲染和 Designer / Renderer 边界 |
| Epage Core | https://github.com/epage-team/epage-core | dev / e80068593524db8b6ea1b6ee224d4c2b5a7bccf9 | epage-core 0.5.6 | MIT | epage 与 epage-vant 的实际依赖源码 |

## 仓库可用性与范围说明

- 请求的独立地址 https://github.com/baidu/amis-editor 未能作为 Git 仓库访问；Designer 源码已在 baidu/amis 主仓库的 packages/amis-editor 与 packages/amis-editor-core 找到，因此研究基于实际存在的 monorepo 包，不依赖失效地址。
- https://github.com/didi/epage-core 不存在；epage/package.json 指向 epage-team/epage-core，故按实际依赖检出后者。
- AMIS 主仓库根许可证是 Apache-2.0，但两个 Editor 包的 package.json 将包许可证写为 ISC。分发或复制时需进一步核对该版本的许可证文件、包源和依赖许可证；本研究不作法律结论。
- eh_board 声明 OPL-1，不按 OSI 开源许可证处理。它在这里仅作为 Odoo/OWL 技术参考；复制、修改或分发其代码之前必须完成许可证授权审查。工作区现有 addons/eh_board 与参考检出中的 registry.js、grid.js 相同，但报告结论不等于复制许可。
- 参考项目的 GitHub URL 使用对应 Commit 的源码锚点，以便在分支继续变动时仍可定位所研究源码。

## 本地源码目录

- eh_board：odoo18ce_dashboard/eh_board
- AMIS：amis/packages
- Form Create Designer：form-create-designer/packages/vant
- Form Create Runtime：form-create/packages/core、form-create/packages/vant
- Epage：epage/src
- Epage Core：epage-core/src
- Epage Vant：epage-vant/src

这些目录仅用于读源码和建立可复查的本地索引。
