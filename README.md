# mc-pixel-art-skills

面向 Minecraft Java 1.20.1+ 的 2D 像素贴图绘画技巧集，用于绘制和检查 16×16 或 32×32 道具、食物、无缝方块与状态变体贴图。题材、造型与配色由项目决定，skill 说明如何在有限像素内画清轮廓、表现材质、衔接纹理和对齐变体。

## 目录结构

| 文件 | 用途 |
| --- | --- |
| [SKILL.md](SKILL.md) | Agent 入口、动工前五项确认与交付流程 |
| [references/palette-and-shading.md](references/palette-and-shading.md) | 色数预算、轮廓明暗、材质画法与母色板换色 |
| [references/variants-and-surfaces.md](references/variants-and-surfaces.md) | 从两包原图学习口味、熟度、开关、切片与堆叠，检查平铺、连接块和流体帧 |
| [references/prompt-skeleton.md](references/prompt-skeleton.md) | 物品、平铺方块与系列变体的 AI 底稿提示词 |
| [scripts/pixel_art_helper.py](scripts/pixel_art_helper.py) | 量化、质检、预览与母色板替换 |
| [LICENSE](LICENSE) | MIT 许可证 |

## 使用工具

使用 Python 3.10+，在仓库根目录运行。示例里的素材名可替换为自己的路径，输出父目录会自动建立。

```bash
python -m pip install "Pillow>=9.1"
python scripts/pixel_art_helper.py --help
```

### quantize · 缩放、抠底与量化

```bash
python scripts/pixel_art_helper.py quantize draft.png item.png
python scripts/pixel_art_helper.py quantize draft.png item32.png --size 32 --colors 24 --bg-color "#FF00FF" --bg-tolerance 8
python scripts/pixel_art_helper.py quantize panel.png block.png --palette stone --remove-isolated
python scripts/pixel_art_helper.py quantize gem.png gem_icon.png --palette "#2a1f3d,#6e528a,#b99bd6,#f2e8ff"
python scripts/pixel_art_helper.py quantize drink.png glass.png --palette "palettes/drink.png" --preserve-alpha --alpha-threshold 8
```

| 参数 | 行为 |
| --- | --- |
| `--size N` | NEAREST 邻近采样到 N×N，默认 16。 |
| `--colors N` | 可见像素自适应量化至最多 N 色，支持 1～256，默认 16，另可取 0 跳过自动量化。 |
| `--bg-color HEX`、`--bg-tolerance N` | 移除指定底色。R、G、B 分别比较容差，默认 24。含 `#` 的值加引号。 |
| `--palette SPEC` | 支持六位 Hex 列表、内置 `stone` / `iron` / `copper` / `wood` / `amethyst`、参考 PNG 路径。PNG 取 Alpha > 0 的去重 RGB。指定时优先于 `--colors`，以 Redmean 感知色距吸附到目标色。 |
| `--alpha-threshold N`、`--preserve-alpha` | Alpha 低于阈值时清零，等于阈值时保留。阈值默认 128，原本全透明的像素始终透明。通过阈值的像素默认置 255，开启保留开关则维持原 Alpha。需要保留所有半透明级别时设阈值为 1。 |
| `--remove-isolated` | 量化后清理一轮。实色点四邻无同色、至少三个实色邻点且存在唯一众数时才换色，保留对角相连的细线与平票位置。 |

### inspect · 检查轮廓与平铺接缝

```bash
python scripts/pixel_art_helper.py inspect item.png
python scripts/pixel_art_helper.py inspect can.png --mode item --symmetry-x 7.5
python scripts/pixel_art_helper.py inspect block.png --mode block
```

通用字段给出分辨率、可见唯一 RGB、Alpha=0 与半透明数量、可见触边像素数、可见纯黑像素数。孤点占比的分母为全部实色像素（Alpha=255），分子为四邻没有同色实点的数量。

正视的对称主体可加 `--symmetry-x X`。列坐标从 0 起，16×16 居中罐的轴为 7.5，32×32 为 15.5。工具按每行 Alpha > 0 的最左、最右像素核对中轴，列出偏移行与端点坐标。内部孔洞、上色和线条流畅度另行目视检查。带单侧配件时可对独立的罐身图层使用这项检查。

| 模式 | 专项读数 |
| --- | --- |
| `item`（默认） | 外轮廓平均明度 V = max(R,G,B)/255。只计与画布外部四连通的边缘，忽略封闭孔洞内壁。朝上或朝左的边缘归入 TL，朝下或朝右的归入 BR，转角可同时计入两组。差值 TL − BR 为正表示左上侧平均较亮，为负表示右下侧平均较亮，可与设计光向对照。 |
| `block` | 左右、上下对边对应像素的平均 RGB 欧氏距离。对边完全相同得 0。砖缝等周期纹理可有合理色差，需结合平铺预览判断。 |

### preview · 三底色与平铺验图

```bash
python scripts/pixel_art_helper.py preview item.png item_preview.png
python scripts/pixel_art_helper.py preview block.png block_preview.png --tile
```

从上到下为暗底 `#18181E`、MC 物品栏槽位灰底 `#8B8B8B`、亮底 `#E6E8EC`。每行从左到右展示 1×、2×、4×，缩放全程使用 NEAREST。`--tile` 在右侧追加以 2× 显示、无间隔的 3×3 平铺，可观察跨边纹理与重复节奏。

### recolor · 母色板替换（Palette Swapping）

```bash
python scripts/pixel_art_helper.py recolor panel_gray.png panel_copper.png --palette copper
python scripts/pixel_art_helper.py recolor panel_gray.png panel_violet.png --palette "#2a1f3d,#6e528a,#b99bd6,#f2e8ff"
python scripts/pixel_art_helper.py recolor panel_gray.png panel_wood.png --palette "palettes/wood.png"
```

`--palette` 为必填参数，接受与 `quantize` 相同的三种输入。源图的唯一实色和目标色按线性 sRGB 相对亮度排序，按阶序等距取目标索引。目标色阶较少时合并相邻层级，较多时跨阶取色。单色母版取亮度最接近的目标色。半透明专有色跟随最近的母版亮度，整张图都没有实色时用可见色建阶。输出的可见像素全部落在目标色板内，尺寸、像素位置、完整 Alpha 通道及透明像素的隐藏 RGB 均保留。
