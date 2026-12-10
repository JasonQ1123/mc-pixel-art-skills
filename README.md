# mc-pixel-art-skills

面向 Minecraft 模组道具、食物、方块与特殊美学风格贴图的像素绘画工作流与辅助工具集（Agent Skill）。

本项目从风格化 Blockbench 武器建模与 Minecraft 实时特效管线中抽离出通用的**像素美术规则、受控色板体系、结构化提示词骨架与 2×/4× 暗底验图脚本**，方便快速制作高辨识度、无毛边、契合体素世界观的 `16×16` / `32×32` 像素贴图。

## 目录结构

```text
mc-pixel-art-skills/
├── SKILL.md                          # Agent Skill 主指令与工作流
├── references/
│   ├── palette-and-shading.md        # 4 阶受控色板、描边与低频像素簇规范
│   └── prompt-skeleton.md            # AI 概念底稿提示词骨架
├── scripts/
│   └── pixel_art_helper.py           # 邻近缩放、色板量化、质检与 1x/2x/4x 预览脚本
├── LICENSE                           # MIT License
└── README.md
```

## 辅助脚本用法

依赖：Python 3.10+ 与 `Pillow`（`pip install pillow`）。

### 1. 邻近缩放与色板量化（`quantize`）

将 AI 生成的大图或高清底稿转换为干净的点对点像素贴图（支持自动剔除纯色背景与半透明毛边）：

```bash
python scripts/pixel_art_helper.py quantize input.png output_16x16.png --size 16 --colors 16 --bg-color #18181E
```

### 2. 贴图质检（`inspect`）

检查分辨率、色彩数量、半透明残留像素以及是否触边：

```bash
python scripts/pixel_art_helper.py inspect output_16x16.png
```

### 3. 生成 1×/2×/4× 暗底+亮底对比预览图（`preview`）

```bash
python scripts/pixel_art_helper.py preview output_16x16.png preview.png
```

## License

[MIT](LICENSE)
