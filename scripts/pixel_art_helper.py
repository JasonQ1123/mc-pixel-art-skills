#!/usr/bin/env python3
"""制作与检查 Minecraft 2D 像素贴图，支持有限色板、母色板替换、轮廓与平铺质检。"""

import argparse
import math
import re
from bisect import bisect_left
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL import Image, ImageDraw


RGB = tuple[int, int, int]
PRESETS = {
    "stone": "363746,484857,575968,696b77,7e8086,93958f,a8aaa0,c3c3b8",
    "iron": "353645,484d60,596477,708190,8e9a9f,aab4b3,c8cec4,e6e6d7",
    "copper": "452f3f,61394a,804753,9f5952,b97055,ce8c66,dfaa7c,f1cb9c",
    "wood": "392d37,50383b,65443e,805740,986b49,ae8358,c79e6d,dfbf89",
    "amethyst": "302742,443459,5b436f,77568b,9372a5,b293bf,d0b4d4,eedae5",
}
BACKGROUNDS = ("#18181E", "#8B8B8B", "#E6E8EC")
NEIGHBORS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def parse_hex_color(hex_str: str) -> RGB:
    code = hex_str.strip().removeprefix("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", code):
        raise ValueError(f"需要六位 Hex 颜色，收到 {hex_str!r}")
    return int(code[:2], 16), int(code[2:4], 16), int(code[4:], 16)


def read_rgba(path: Path) -> Image.Image:
    with Image.open(path) as source:
        return source.convert("RGBA")


def save_png(img: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # 写完再替换，允许输入与输出同名。
    stream = NamedTemporaryFile(dir=path.parent, delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            img.save(stream, format="PNG")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def load_palette(spec: str) -> list[RGB]:
    spec = spec.strip()
    values = PRESETS.get(spec.lower(), spec)
    if re.fullmatch(r"#?[0-9a-fA-F]{6}(?:\s*,\s*#?[0-9a-fA-F]{6})*", values):
        return list(dict.fromkeys(parse_hex_color(value) for value in values.split(",")))

    path = Path(spec)
    if path.suffix.lower() != ".png" and not path.is_file():
        raise ValueError(f"色板需要 Hex 列表、PNG 路径或预设（{', '.join(PRESETS)}），收到 {spec!r}")
    with Image.open(path) as source:
        if source.format != "PNG":
            raise ValueError(f"色板参考图需要 PNG 格式，收到 {spec!r}")
        img = source.convert("RGBA")
    px = img.load()
    colors = dict.fromkeys(
        px[x, y][:3] for y in range(img.height) for x in range(img.width) if px[x, y][3] > 0
    )
    if not colors:
        raise ValueError(f"参考 PNG 中没有非透明颜色，文件为 {spec!r}")
    return list(colors)


def redmean_distance(a: RGB, b: RGB) -> int:
    # 将 Redmean 平方距离放大 512 倍，比较最近色时可全程使用整数。
    red_sum = a[0] + b[0]
    return (
        (1024 + red_sum) * (a[0] - b[0]) ** 2
        + 2048 * (a[1] - b[1]) ** 2
        + (1534 - red_sum) * (a[2] - b[2]) ** 2
    )


def luminance(rgb: RGB) -> float:
    # 将 sRGB 线性化后计算相对亮度。
    normalized = (channel / 255 for channel in rgb)
    r, g, b = (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in normalized)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def apply_color_map(img: Image.Image, mapping: dict[RGB, RGB]) -> None:
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = (*mapping[r, g, b], a)


def neighbor_pixels(px, size: tuple[int, int], x: int, y: int, offsets=NEIGHBORS):
    w, h = size
    for dx, dy in offsets:
        nx, ny = x + dx, y + dy
        if 0 <= nx < w and 0 <= ny < h:
            yield px[nx, ny]


def clean_isolated(img: Image.Image) -> Image.Image:
    # 整轮只读取原图，让替换结果与扫描顺序无关。
    result = img.copy()
    src, dst = img.load(), result.load()
    diagonals = ((-1, -1), (1, -1), (-1, 1), (1, 1))
    for y in range(img.height):
        for x in range(img.width):
            pixel = src[x, y]
            if pixel[3] != 255:
                continue
            neighbors = [p for p in neighbor_pixels(src, img.size, x, y) if p[3] == 255]
            if len(neighbors) < 3 or pixel in neighbors:
                continue
            # 斜向同色可能属于阶梯细线。平票时也保留原笔触。
            if pixel in neighbor_pixels(src, img.size, x, y, diagonals):
                continue
            ranked = Counter(neighbors).most_common(2)
            if len(ranked) == 1 or ranked[0][1] > ranked[1][1]:
                dst[x, y] = ranked[0][0]
    return result


def quantize_image(
    input_path: Path,
    output_path: Path,
    size: int,
    colors: int,
    alpha_threshold: int,
    bg_color: str | None,
    bg_tolerance: int,
    palette: str | None = None,
    preserve_alpha: bool = False,
    remove_isolated: bool = False,
) -> None:
    if size < 1 or not 0 <= colors <= 256:
        raise ValueError("--size 必须为正整数，--colors 范围为 0 至 256")
    if not 0 <= alpha_threshold <= 255 or not 0 <= bg_tolerance <= 255:
        raise ValueError("--alpha-threshold 与 --bg-tolerance 的范围均为 0 至 255")
    target = load_palette(palette) if palette is not None else None
    background = parse_hex_color(bg_color) if bg_color else None
    img = read_rgba(input_path)
    # NEAREST 选取单个源像素，在采样点抠底等价于先抠底再缩放。
    if img.size != (size, size):
        img = img.resize((size, size), Image.Resampling.NEAREST)
    px = img.load()
    visible = []
    for y in range(size):
        for x in range(size):
            r, g, b, a = px[x, y]
            rgb = (r, g, b)
            if a == 0 or a < alpha_threshold or (
                background is not None and all(abs(v - ref) <= bg_tolerance for v, ref in zip(rgb, background))
            ):
                px[x, y] = (0, 0, 0, 0)
            else:
                px[x, y] = (*rgb, a if preserve_alpha else 255)
                visible.append(rgb)

    unique = set(visible)
    if target is not None:
        mapping = {color: color for color in target}
        for rgb in unique.difference(mapping):
            mapping[rgb] = min(target, key=lambda candidate: redmean_distance(rgb, candidate))
        apply_color_map(img, mapping)
    elif colors and len(unique) > colors:
        # 只送入有覆盖的采样点，保留原频数，透明底不会占用色板。
        samples = Image.new("RGB", (len(visible), 1))
        samples.putdata(visible)
        reduced = samples.quantize(
            colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
        ).convert("RGB")
        reduced_px = reduced.load()
        apply_color_map(img, {rgb: reduced_px[i, 0] for i, rgb in enumerate(visible)})

    if remove_isolated:
        img = clean_isolated(img)
    save_png(img, output_path)
    print(f"已保存量化贴图 {size}x{size} -> {output_path}")


def recolor_image(input_path: Path, output_path: Path, palette: str) -> None:
    target = sorted(load_palette(palette), key=lambda c: (luminance(c), c))
    img = read_rgba(input_path)
    px = img.load()
    opaque, partial = set(), set()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 255:
                opaque.add((r, g, b))
            elif a:
                partial.add((r, g, b))

    source = sorted(opaque or partial, key=lambda c: (luminance(c), c))
    if len(source) == 1:
        source_level = luminance(source[0])
        mapping = {source[0]: min(target, key=lambda c: abs(luminance(c) - source_level))}
    else:
        # 按秩等距取目标索引，保留两端，不生成色板以外的插值 RGB。
        mapping = {
            c: target[round(i * (len(target) - 1) / (len(source) - 1))]
            for i, c in enumerate(source)
        }
    # 半透明边色跟随最近的母版亮度，不挤占实色的阶序。
    levels = [luminance(c) for c in source]
    for c in partial.difference(source):
        value = luminance(c)
        i = bisect_left(levels, value)
        if i == len(levels) or (i and value - levels[i - 1] <= levels[i] - value):
            i -= 1
        mapping[c] = mapping[source[i]]
    apply_color_map(img, mapping)
    save_png(img, output_path)
    print(f"已保存换色贴图 -> {output_path}")


def inspect_outline(img: Image.Image) -> None:
    # 从画布外四连通填充，排除封闭镂空的内壁。
    w, h = img.size
    mask = Image.new("L", (w + 2, h + 2))
    mask.paste(img.getchannel("A").point(lambda a: 255 if a else 0), (1, 1))
    ImageDraw.floodfill(mask, (0, 0), 128)
    boundary, px = mask.load(), img.load()
    outline, top_left, bottom_right = [], [], []
    for y in range(h):
        for x in range(w):
            if not px[x, y][3]:
                continue
            tl = boundary[x, y + 1] == 128 or boundary[x + 1, y] == 128
            br = boundary[x + 2, y + 1] == 128 or boundary[x + 1, y + 2] == 128
            if tl or br:
                value = max(px[x, y][:3]) / 255
                outline.append(value)
                if tl:
                    top_left.append(value)
                if br:
                    bottom_right.append(value)

    if not outline:
        print("Sel-Out 外轮廓平均明度 V: N/A\nSel-Out TL - BR: N/A（无可见轮廓）")
        return
    mean = sum(outline) / len(outline)
    delta = sum(top_left) / len(top_left) - sum(bottom_right) / len(bottom_right)
    print(f"Sel-Out 外轮廓平均明度 V: {mean:.3f}")
    print(f"Sel-Out TL - BR: {delta:+.3f}")
    if mean < 0.25:
        print("[提示] 轮廓偏暗，检查暗底上的受光边能否辨认。")


def inspect_seams(img: Image.Image) -> None:
    w, h = img.size
    px = img.load()
    horizontal = sum(math.dist(px[0, y][:3], px[w - 1, y][:3]) for y in range(h)) / h
    vertical = sum(math.dist(px[x, 0][:3], px[x, h - 1][:3]) for x in range(w)) / w
    print(f"左右接缝平均 RGB 距离: {horizontal:.2f}")
    print(f"上下接缝平均 RGB 距离: {vertical:.2f}")
    if max(horizontal, vertical) == 0:
        print("对边 RGB 完全相接，用 --tile 查看重复图案。")
    elif max(horizontal, vertical) > 36:
        print("[提示] 对边色差明显，用 --tile 核对砖缝、纹理走向与周期。")
    else:
        print("对边色差较小，用 --tile 核对跨界纹理。")


def inspect_horizontal_extents(img: Image.Image, axis_x: float) -> None:
    alpha = img.getchannel("A")
    axis_twice = round(2 * axis_x)
    occupied_rows = 0
    mismatches = []
    for y in range(img.height):
        bounds = alpha.crop((0, y, img.width, y + 1)).getbbox()
        if bounds is None:
            continue
        occupied_rows += 1
        left, right = bounds[0], bounds[2] - 1
        if left + right != axis_twice:
            mismatches.append(f"y={y} (x={left}..{right})")

    if not occupied_rows:
        print("左右外缘对称: N/A（无可见像素）")
        return
    print(f"左右外缘对称 x={axis_x:g}: {len(mismatches)}/{occupied_rows} 个可见行偏离中轴")
    if mismatches:
        print("需核对的行: " + ", ".join(mismatches))


def inspect_image(input_path: Path, mode: str = "item", symmetry_x: float | None = None) -> None:
    img = read_rgba(input_path)
    w, h = img.size
    if symmetry_x is not None:
        if mode != "item":
            raise ValueError("--symmetry-x 仅适用于 --mode item")
        if not 0 <= symmetry_x <= w - 1 or 2 * symmetry_x != round(2 * symmetry_x):
            raise ValueError(f"--symmetry-x 须为 0 至 {w - 1} 之间的整数或半整数列坐标")
    px = img.load()
    colors = set()
    transparent = semi = border = black = isolated = 0
    for y in range(h):
        for x in range(w):
            pixel = px[x, y]
            a = pixel[3]
            if a == 0:
                transparent += 1
                continue
            colors.add(pixel[:3])
            black += pixel[:3] == (0, 0, 0)
            border += x == 0 or y == 0 or x == w - 1 or y == h - 1
            if a < 255:
                semi += 1
            elif pixel not in neighbor_pixels(px, img.size, x, y):
                isolated += 1

    total = w * h
    opaque = total - transparent - semi
    # 延用旧版通用字段，其中 RGB 与触边统计使用 A > 0 的口径。
    print(f"File: {input_path}")
    print(f"Resolution: {w}x{h} ({total} px)")
    print(f"Unique RGB colors: {len(colors)}")
    print(f"Transparent px: {transparent} ({transparent / total:.1%})")
    print(f"Semi-transparent px (0 < alpha < 255): {semi}")
    print(f"Opaque pixels touching border: {border}")
    print(f"纯黑像素 (#000000): {black}")
    fraction = isolated / opaque if opaque else 0
    print(f"孤立不透明像素: {isolated}/{opaque} ({fraction:.1%})")

    if semi:
        print("[WARN] 存在半透明像素，检查材质是否使用 cutout。")
    palette_target = 16 if mode == "block" else 8
    if len(colors) > palette_target:
        print(f"[提示] 可见色多于建议的 {palette_target} 色，可先合并原尺寸下难以区分的近似色。")
    if mode == "block":
        inspect_seams(img)
    else:
        inspect_outline(img)
        if symmetry_x is not None:
            inspect_horizontal_extents(img, symmetry_x)


def make_preview(input_path: Path, output_path: Path, tile: bool = False) -> None:
    src = read_rgba(input_path)
    w, h = src.size
    pad = 12
    row_w, row_h = 7 * w + 4 * pad, 4 * h + 2 * pad
    tile_w = 6 * w + 2 * pad if tile else 0
    canvas = Image.new("RGBA", (row_w + tile_w, 3 * row_h), BACKGROUNDS[1])
    scaled = [
        src,
        src.resize((2 * w, 2 * h), Image.Resampling.NEAREST),
        src.resize((4 * w, 4 * h), Image.Resampling.NEAREST),
    ]

    for row, color in enumerate(BACKGROUNDS):
        top = row * row_h
        canvas.paste(color, (0, top, row_w, top + row_h))
        x = pad
        for sample in scaled:
            canvas.alpha_composite(sample, (x, top + (row_h - sample.height) // 2))
            x += sample.width + pad
    if tile:
        tile_top = (canvas.height - 6 * h) // 2
        for y in range(3):
            for x in range(3):
                canvas.alpha_composite(scaled[1], (row_w + pad + 2 * w * x, tile_top + 2 * h * y))

    save_png(canvas, output_path)
    print(f"已保存三底色 1x/2x/4x 预览 -> {output_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Minecraft 像素贴图绘制与检查工具")
    sub = parser.add_subparsers(dest="cmd", required=True)
    palette_help = f"逗号分隔的 Hex 色值、参考 PNG 路径或预设（{', '.join(PRESETS)}）"

    p_q = sub.add_parser("quantize", help="邻近缩放、清理 Alpha 并量化色板")
    p_q.add_argument("input", type=Path)
    p_q.add_argument("output", type=Path)
    p_q.add_argument("--size", type=int, default=16, help="目标正方形边长，默认 16")
    p_q.add_argument("--colors", type=int, default=16, help="自动色数上限，默认 16，0 跳过自动量化")
    p_q.add_argument("--alpha-threshold", type=int, default=128, help="剔除低于此值的像素，默认 128")
    p_q.add_argument("--bg-color", help="抠除的六位 Hex 背景色")
    p_q.add_argument("--bg-tolerance", type=int, default=24, help="抠底时每个 RGB 通道的容差，默认 24")
    p_q.add_argument("--palette", help=palette_help + "，优先于 --colors")
    p_q.add_argument("--preserve-alpha", action="store_true", help="保留通过阈值的原始 Alpha")
    p_q.add_argument("--remove-isolated", action="store_true", help="温和清理一轮孤立实色像素")

    p_i = sub.add_parser("inspect", help="检查色数、轮廓与平铺接缝")
    p_i.add_argument("input", type=Path)
    p_i.add_argument("--mode", choices=("item", "block"), default="item", help="默认 item")
    p_i.add_argument("--symmetry-x", type=float, metavar="X", help="按指定中轴检查物品每行左右外缘，例如居中 16×16 罐身用 7.5")

    p_p = sub.add_parser("preview", help="生成三底色 1x/2x/4x 预览")
    p_p.add_argument("input", type=Path)
    p_p.add_argument("output", type=Path)
    p_p.add_argument("--tile", action="store_true", help="在右侧追加 2x 的 3x3 连续平铺")

    p_r = sub.add_parser("recolor", help="按母版亮度阶序替换色板，保留 Alpha")
    p_r.add_argument("input", type=Path)
    p_r.add_argument("output", type=Path)
    p_r.add_argument("--palette", required=True, help=palette_help)

    args = parser.parse_args()
    try:
        if args.cmd == "quantize":
            quantize_image(
                args.input, args.output, args.size, args.colors, args.alpha_threshold,
                args.bg_color, args.bg_tolerance, args.palette, args.preserve_alpha, args.remove_isolated,
            )
        elif args.cmd == "inspect":
            inspect_image(args.input, args.mode, args.symmetry_x)
        elif args.cmd == "preview":
            make_preview(args.input, args.output, args.tile)
        elif args.cmd == "recolor":
            recolor_image(args.input, args.output, args.palette)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
