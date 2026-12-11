# mc-pixel-art-skills

为 Minecraft Java 1.20.1+ 绘制、修改和评审 2D 像素贴图。绘画入口是 [SKILL.md](SKILL.md)。以现代原版为目标时，先在目标网格上读清大形和明暗，再把贴图放回物品栏、连续铺面或模型上检查。

| 要做的事 | 阅读位置 |
| --- | --- |
| 校准 JAPPA 观感，排查轮廓折痕、扁平明暗、颗粒与过度柔化 | [通用绘画方法](references/palette-and-shading.md) |
| 检查图标、连续或连接面、实体 UV、变体和动画 | [按贴图用途绘制与验收](references/variants-and-surfaces.md) |
| 用生成底稿探索造型，再落到目标网格 | [底稿提示词](references/prompt-skeleton.md) |
| 查特定物品或材料的画法 | [题材索引](references/item-guides/index.md) |

## 贴图工具

在含有 `SKILL.md` 的目录运行下面的命令，用实际文件路径替换示例名。需要 Python 3.10+ 和 Pillow 9.1+。输出 PNG 的父目录会自动创建。

```bash
python -m pip install "Pillow>=9.1"
python scripts/pixel_art_helper.py --help
```

### quantize · 将方形底稿落到网格

```bash
python scripts/pixel_art_helper.py quantize draft.png icon.png --size 16 --colors 8
python scripts/pixel_art_helper.py quantize draft.png icon.png --colors 8 --bg-color "#FF00FF" --bg-tolerance 8
python scripts/pixel_art_helper.py quantize draft.png surface.png --palette reference.png --preserve-alpha --alpha-threshold 1
```

| 选项 | 行为 |
| --- | --- |
| `--size N` | 最近邻缩放成 N×N，默认 16。长图会被缩成正方形，图集与帧条须先分格。 |
| `--colors N` | 对可见像素自适应限色，默认 16。1～256 指定上限，0 跳过自动量化。 |
| `--palette SPEC` | 指定后优先于 `--colors`。支持逗号分隔的六位 Hex、参考 PNG 的可见 RGB，或预设 `stone`、`iron`、`copper`、`wood`、`amethyst`。按 Redmean 色距取最近色。 |
| `--bg-color` / `--bg-tolerance` | 按 R、G、B 各通道分别比较，清除命中颜色，默认容差 24。主体内的同色像素也会清除。 |
| `--alpha-threshold` / `--preserve-alpha` | 原 Alpha 为 0 或低于阈值的像素清零，默认阈值 128。其余默认置为 255，加保留开关则维持原值。需保留所有可见透明度时用 `--preserve-alpha --alpha-threshold 1`。 |
| `--remove-isolated` | 四邻中至少有三个实色邻点、中心与它们均不同、对角也无同色时，用四邻唯一众数替换。只执行一轮，需目视复核有意义的单格细节。 |

### inspect · 读像素数据

```bash
python scripts/pixel_art_helper.py inspect icon.png --mode item
python scripts/pixel_art_helper.py inspect symmetric.png --mode item --symmetry-x 7.5
python scripts/pixel_art_helper.py inspect surface.png --mode block
```

通用读数包括尺寸、可见 RGB 色数、全透明与半透明像素数、可见触边与纯黑像素数。孤点占比以全部实色像素为分母，分子为四邻中没有同色实点的像素数。脚本提示用于定位待目检的位置；色数、孤点占比或亮度差都不能单独判定风格。

- `item`（默认）取与画布外部四连通的可见外缘，按 `V = max(R,G,B)/255` 比较朝上或左、朝下或右的平均明度。转角可计入两组。`TL − BR` 为正表示左上侧平均较亮。内部孔洞边缘不计入该读数。
- `--symmetry-x X` 逐行比较可见区域的左右端点。X 可为整数或半整数，对应列坐标或两列之间的中轴。仅在设计对称的图层上使用。
- `block` 分别给出左右、上下两条对边逐点 RGB 距离的平均值。读数忽略 Alpha。用平铺预览复核跨边方向、纹宽与重复周期。

### preview · 看原尺寸、背景与平铺

```bash
python scripts/pixel_art_helper.py preview icon.png icon_preview.png
python scripts/pixel_art_helper.py preview surface.png surface_preview.png --tile
```

暗底 `#18181E`、槽位灰 `#8B8B8B` 和亮底 `#E6E8EC` 各显示一行 1×、2×、4× 最近邻预览。`--tile` 在右侧追加以 2× 显示的 3×3 无间隔平铺。

### recolor · 按母版色阶换色

```bash
python scripts/pixel_art_helper.py recolor master.png variant.png --palette copper
python scripts/pixel_art_helper.py recolor master.png variant.png --palette "#2a1f3d,#6e528a,#b99bd6,#f2e8ff"
python scripts/pixel_art_helper.py recolor master.png variant.png --palette reference.png
```

输入色与目标色按线性 sRGB 相对亮度排序，再按阶序取目标色。目标阶数较少会合并相邻层级，较多则跨阶取色；单色母版取亮度最近的目标色。半透明专有色跟随最近的母版亮度，整图没有实色时用可见色建阶。输出保留画布、像素位置、完整 Alpha 通道及全透明像素的隐藏 RGB。

## 许可

[MIT License](LICENSE)
