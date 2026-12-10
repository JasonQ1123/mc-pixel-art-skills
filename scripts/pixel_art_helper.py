#!/usr/bin/env python3
"""Minecraft pixel art helper: quantize/downscale, alpha cleanup, inspect, and 2x/4x preview."""

import argparse
import sys
from pathlib import Path
from PIL import Image, ImageDraw


def parse_hex_color(hex_str: str) -> tuple[int, int, int]:
    s = hex_str.strip().lstrip("#")
    if len(s) != 6:
        raise ValueError(f"Invalid hex color: {hex_str}")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def quantize_image(
    input_path: Path,
    output_path: Path,
    size: int,
    colors: int,
    alpha_threshold: int,
    bg_color: str | None,
    bg_tolerance: int,
) -> None:
    img = Image.open(input_path).convert("RGBA")

    # Optional solid background removal before downscaling
    if bg_color:
        br, bg, bb = parse_hex_color(bg_color)
        px = img.load()
        w, h = img.size
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if abs(r - br) <= bg_tolerance and abs(g - bg) <= bg_tolerance and abs(b - bb) <= bg_tolerance:
                    px[x, y] = (0, 0, 0, 0)

    # Nearest-neighbor downscale to crisp pixel grid
    if img.size != (size, size):
        img = img.resize((size, size), Image.Resampling.NEAREST)

    # Clean semi-transparent fringes
    px = img.load()
    opaque_coords = []
    for y in range(size):
        for x in range(size):
            r, g, b, a = px[x, y]
            if a < alpha_threshold:
                px[x, y] = (0, 0, 0, 0)
            else:
                px[x, y] = (r, g, b, 255)
                opaque_coords.append((x, y))

    # Quantize opaque pixels only to preserve crisp alpha
    if colors > 0 and opaque_coords:
        rgb_img = Image.new("RGB", (size, size), (0, 0, 0))
        rgb_px = rgb_img.load()
        for x, y in opaque_coords:
            r, g, b, _ = px[x, y]
            rgb_px[x, y] = (r, g, b)

        quantized = rgb_img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
        q_px = quantized.load()
        for x, y in opaque_coords:
            r, g, b = q_px[x, y]
            px[x, y] = (r, g, b, 255)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG")
    print(f"Saved quantized {size}x{size} texture -> {output_path}")


def inspect_image(input_path: Path) -> None:
    img = Image.open(input_path).convert("RGBA")
    w, h = img.size
    px = img.load()

    opaque_colors = set()
    semi_alpha = 0
    transparent = 0
    edge_touches = 0

    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                transparent += 1
            elif a < 255:
                semi_alpha += 1
                opaque_colors.add((r, g, b))
            else:
                opaque_colors.add((r, g, b))
            if a > 0 and (x == 0 or y == 0 or x == w - 1 or y == h - 1):
                edge_touches += 1

    total = w * h
    print(f"File: {input_path}")
    print(f"Resolution: {w}x{h} ({total} px)")
    print(f"Unique RGB colors: {len(opaque_colors)}")
    print(f"Transparent px: {transparent} ({transparent / total * 100:.1f}%)")
    print(f"Semi-transparent px (0 < alpha < 255): {semi_alpha}")
    print(f"Opaque pixels touching border: {edge_touches}")
    if semi_alpha > 0:
        print("[WARN] Semi-transparent pixels detected; consider alpha cleanup if crisp edges are desired.")
    if len(opaque_colors) > 36:
        print("[WARN] High color count (>36); check for anti-aliasing noise or unintended gradients.")


def make_preview(input_path: Path, output_path: Path) -> None:
    src = Image.open(input_path).convert("RGBA")
    w, h = src.size

    # Build a dark-background + light-background 1x / 2x / 4x comparison sheet
    pad = 12
    s1 = src
    s2 = src.resize((w * 2, h * 2), Image.Resampling.NEAREST)
    s4 = src.resize((w * 4, h * 4), Image.Resampling.NEAREST)

    row_w = pad + w + pad + w * 2 + pad + w * 4 + pad
    row_h = pad + h * 4 + pad
    canvas = Image.new("RGBA", (row_w, row_h * 2), (24, 24, 30, 255))

    # Top row: Dark background (#18181E)
    # Bottom row: Light neutral background (#E6E8EC)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, row_h, row_w, row_h * 2], fill=(230, 232, 236, 255))

    for row_idx in range(2):
        y_base = row_idx * row_h
        x1 = pad
        x2 = x1 + w + pad
        x4 = x2 + w * 2 + pad
        canvas.alpha_composite(s1, (x1, y_base + (row_h - h) // 2))
        canvas.alpha_composite(s2, (x2, y_base + (row_h - h * 2) // 2))
        canvas.alpha_composite(s4, (x4, y_base + (row_h - h * 4) // 2))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="PNG")
    print(f"Saved 1x/2x/4x dark+light preview -> {output_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Minecraft Pixel Art Helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_q = sub.add_parser("quantize", help="Downscale, clean alpha, and quantize colors")
    p_q.add_argument("input", type=Path)
    p_q.add_argument("output", type=Path)
    p_q.add_argument("--size", type=int, default=16, help="Target square size (default: 16)")
    p_q.add_argument("--colors", type=int, default=16, help="Max palette colors, 0 to skip (default: 16)")
    p_q.add_argument("--alpha-threshold", type=int, default=128, help="Alpha cutoff 0-255 (default: 128)")
    p_q.add_argument("--bg-color", type=str, default=None, help="Hex color to remove as transparent, e.g. #FF00FF")
    p_q.add_argument("--bg-tolerance", type=int, default=24, help="RGB channel tolerance for --bg-color (default: 24)")

    p_i = sub.add_parser("inspect", help="Inspect resolution, palette count, and alpha cleanliness")
    p_i.add_argument("input", type=Path)

    p_p = sub.add_parser("preview", help="Generate 1x/2x/4x dark+light preview sheet")
    p_p.add_argument("input", type=Path)
    p_p.add_argument("output", type=Path)

    args = parser.parse_args()
    if args.cmd == "quantize":
        quantize_image(args.input, args.output, args.size, args.colors, args.alpha_threshold, args.bg_color, args.bg_tolerance)
    elif args.cmd == "inspect":
        inspect_image(args.input)
    elif args.cmd == "preview":
        make_preview(args.input, args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
