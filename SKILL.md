---
name: mc-pixel-art-skills
description: 为 Minecraft Java 1.20.1+ 制作或检查 Modern Vanilla+ 2D 像素贴图（道具、食物、无缝平铺方块与状态变体）。用于像素直绘、AI 底稿量化、系列换色以及三底色和平铺验图，也支持在原版像素秩序上叠加特殊美学风格。
---

# Minecraft 现代精修原版 2D 像素美术

## 动工前确认五项

1. **贴图类型与分辨率**　选定物品（Item，道具或食物）或方块（Block，无缝平铺表面）。默认 `16×16`，细节确需更高密度时选 `32×32`。
2. **美学定位**　以现代精修原版主义（Modern Vanilla+）为基准。需要哥特、霓虹、和风或腐化主题时，先定材质、2～3 个主色与 1 个点缀色。
3. **透明边缘与状态变体**　透明背景与镂空默认使用 `cutout` 硬边（Alpha 仅取 0 或 255）。若需制作机器或功能贴图，提前列出运行、`_off`、`_overload` 或热力阶段变体。
4. **1× 可读性与轮廓**　找出原尺寸下一眼可辨的剪影和标志点。方块改看拼接后的砖缝或纹理走向。状态变体先锁定母版轮廓。
5. **技术路线**　复杂造型按路线 A「AI 底稿 + 脚本量化」落格。明确的 16 像素剪影或平铺结构按路线 B「纯像素网格直绘」逐格上色。

## 像素美术铁律

- **选择性外轮廓（Sel-Out）与色相偏移（Hue Shifting）**　左上受光边提亮并贴近主色，右下背光边压暗并向冷色偏转。内部交界用相邻色块的明度与色相塑形。禁止纯黑 `#000000` 噪点边、沿轮廓同心排色的枕头阴影（Pillow Shading）和大面积混白洗淡。
- **平面同色，曲面分阶**　先铺低频大像素簇，平直面保持整洁。只在弧面转折安排离散色阶。清除无意义的 1 px 孤点，保留能说明材质的高光或铆钉。
- **统一像素粒度与硬边镂空**　同一张贴图与同系列资产保持统一像素网格粒度（避免混素感）。瓶壁、杯口与玻璃食饮优先用 `cutout` 硬边空窗和清晰的高光点表达通透感，常规底色图的 Alpha 只取 0 或 255。
- **交付前验图**　每张贴图都运行 `inspect` 与 `preview`。在暗底、MC 物品栏灰底、亮底上读 1× 剪影，再用 2×/4× 查边缘。平铺方块必须加 `--tile`，目视跨边纹路与重复周期。

## 标准制作工作流

1. 从[色板与明暗规范](references/palette-and-shading.md)选择色数预算与材质阶梯。先安排主体、承托和点缀的位置，固定光源与轮廓。
2. 路线 A 套用[物品、方块与状态提示词](references/prompt-skeleton.md)，从正方形底稿采样。路线 B 在目标网格直接绘制 PNG。系列资产先完成一张结构母版，再按亮度阶序换色；机器或功能状态图先锁定外壳与轮廓，再局部修改指示灯、负载刻度或炉芯。

   ```bash
   python scripts/pixel_art_helper.py quantize bottle_draft.png bottle.png --size 16 --colors 12 --bg-color "#FF00FF"
   python scripts/pixel_art_helper.py recolor panel_iron.png panel_copper.png --palette copper
   ```

3. 在仓库根目录按贴图类型执行验收，发现杂点、轮廓或接缝问题后修正并重验，直至通过。

   ```bash
   python scripts/pixel_art_helper.py inspect bottle.png --mode item
   python scripts/pixel_art_helper.py preview bottle.png bottle_preview.png
   python scripts/pixel_art_helper.py inspect panel_iron.png --mode block
   python scripts/pixel_art_helper.py preview panel_iron.png panel_preview.png --tile
   ```
