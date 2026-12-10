---
name: mc-pixel-art-skills
description: 整理 Minecraft Java 1.20.1+ 的 2D 像素贴图绘制与检查技巧，用于道具、食物、无缝平铺方块与状态变体的像素直绘、底稿量化、系列换色和验图。
---

# Minecraft Java 1.20.1+ 像素贴图绘画技巧

题材、造型和配色沿用用户设定或项目已有资产。绘制与修稿时关注这些设计在目标像素网格上的可读性。

## 动工前确认五项

1. **贴图类型与分辨率**　选定物品（Item，道具或食物）或方块（Block，无缝平铺表面）。默认 `16×16`，细节确需更高密度时选 `32×32`。
2. **色板与光向**　有参考贴图时，取样主体的亮面、暗面与相邻材质的交界，确认同组资产的明暗关系。
3. **透明边缘与状态变体**　透明背景与镂空默认使用 `cutout` 硬边（Alpha 仅取 0 或 255）。若需制作机器或功能贴图，提前列出运行、`_off`、`_overload` 或热力阶段变体。
4. **1× 可读性与轮廓**　找出原尺寸下一眼可辨的剪影和标志点。根据参考造型和视角判断对称的范围，按下表处理。方块看拼接走向，状态变体先锁定母版轮廓。
5. **技术路线**　复杂造型按路线 A「AI 底稿 + 脚本量化」落格。明确的 16 像素剪影或平铺结构按路线 B「纯像素网格直绘」逐格上色。

| 物品在当前视角的形态 | 画法与验收范围 |
| --- | --- |
| 整体外形对称，如正视的标准罐、模具压出的圆饼 | 定中轴，画顺半边外形再镜像。检查成品剪影；标签、纹理和高光照各自位置绘制。 |
| 只有主体对称，如带斜吸管的杯、单侧淋酱的甜筒 | 先画并检查杯身或筒身，再叠加装饰。允许装饰越出轮廓，成品按完整设计目视验收。 |
| 造型或投影原本不对称，如侧身鱼、咬过的饼、斜视的不规则果实 | 从头按参考画出姿态、长短边和缺口。沿各段轮廓修台阶，跳过镜像和中轴检查。 |

## 绘制与检查技巧

- **轮廓与明暗**　物品缩到 1× 时若相邻部件连成一片，先调整交界处的明度差。采用选择性外轮廓（Sel-Out）时，按既定光向调整各段边线的明度。
- **像素簇与转折**　先用单色检查剪影。放大沿罐肩、饼边等平滑弧的一个方向数台阶，移动造成意外凸刺或凹口的像素，再加明暗。回到 1× 检查曲面能否转过去。保留能说明材质的单点高光或铆钉。
- **像素粒度与透明边缘**　同系列贴图使用一致的逻辑网格。使用 `cutout` 时，瓶壁镂空等边缘的 Alpha 取 0 或 255。需要半透明过渡时，按目标材质保留相应 Alpha。
- **交付前验图**　每张贴图都运行 `inspect` 与 `preview`。在暗底、MC 物品栏灰底、亮底上读 1× 剪影，再用 2×/4× 查边缘。平铺方块必须加 `--tile`，目视跨边纹路与重复周期。

## 标准制作工作流

1. 按[轮廓、色阶与材质画法](references/palette-and-shading.md)在目标网格上定形。每种主材质先画固有色、亮面与暗面，需要表现圆度时再在转面处加过渡色。
2. 路线 A 套用[物品、方块与状态提示词](references/prompt-skeleton.md)，从正方形底稿采样。路线 B 在目标网格直接绘制 PNG。系列资产先完成一张结构母版，再按亮度阶序换色；机器或功能状态图先锁定外壳与轮廓，再局部修改指示灯、负载刻度或炉芯。

   ```bash
   python scripts/pixel_art_helper.py quantize bottle_draft.png bottle.png --size 16 --colors 12 --bg-color "#FF00FF"
   python scripts/pixel_art_helper.py recolor panel_iron.png panel_copper.png --palette copper
   ```

3. 在仓库根目录按贴图类型执行验收。在三底色预览中复查弧线和同一材质的明暗过渡，修正后再验。仅对上表选定的对称剪影加 `--symmetry-x` 逐行查左右边界。下例中的 `can.png` 是 16×16 居中正视罐。

   ```bash
   python scripts/pixel_art_helper.py inspect bottle.png --mode item
   python scripts/pixel_art_helper.py preview bottle.png bottle_preview.png
   python scripts/pixel_art_helper.py inspect can.png --mode item --symmetry-x 7.5
   python scripts/pixel_art_helper.py inspect panel_iron.png --mode block
   python scripts/pixel_art_helper.py preview panel_iron.png panel_preview.png --tile
   ```
