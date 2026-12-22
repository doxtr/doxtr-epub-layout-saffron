"""Programmatic editorial cookbook EPUB3 cover PNG generator for Saffron."""

from __future__ import annotations

import io
import textwrap
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from doxtr_theme_core import collect_theme_fonts


def _hex_to_rgb(hex_color: str, fallback: str = "#FFFFFF") -> tuple[int, int, int]:
    clean = str(hex_color or fallback).strip().lstrip("#")
    if len(clean) != 6:
        clean = fallback.lstrip("#")
    return (int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))


def _load_font(config: Any, confdir: Any, spec: Any, *, family_hint: str, bold: bool, size: int) -> Any:
    try:
        entries = collect_theme_fonts(config, confdir=confdir, spec=spec)
        for entry in entries:
            if family_hint in str(entry.get("name", "")).lower():
                fdir = entry.get("fonts_dir")
                if not fdir:
                    continue
                fname = entry.get("bold" if bold else "upright") or entry.get("upright")
                if fname and (Path(str(fdir)) / str(fname)).is_file():
                    return ImageFont.truetype(str(Path(str(fdir)) / str(fname)), size=size)
    except Exception:
        pass
    # Fallback to bundled saffron fonts if present
    try:
        from doxtr_theme_saffron import FONTS_DIR

        if family_hint == "crimson":
            cand = FONTS_DIR / ("CrimsonText-Bold.ttf" if bold else "CrimsonText-Regular.ttf")
        else:
            cand = FONTS_DIR / ("Lato-Bold.ttf" if bold else "Lato-Regular.ttf")
        if cand.is_file():
            return ImageFont.truetype(str(cand), size=size)
    except Exception:
        pass
    for p in (
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    ):
        if Path(p).is_file():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def has_custom_cover_background(config: Any, confdir: Any = None) -> bool:
    style = dict(getattr(config, "doxtr_epub_cover_style", None) or {})
    bg = style.get("background_image")
    if not bg:
        return False
    p = Path(str(bg))
    if p.is_file():
        return True
    if confdir and (Path(str(confdir)) / p).is_file():
        return True
    return False


def _draw_crocus_emblem(draw: ImageDraw.ImageDraw, cx: float, cy: float, s: float, petal, stigma, stem) -> None:
    draw.line([(cx, cy + s * 0.25), (cx, cy + s * 0.85)], fill=stem, width=max(3, int(s * 0.08)))
    draw.polygon([
        (cx - s * 0.03, cy + s * 0.72),
        (cx - s * 0.42, cy + s * 0.35),
        (cx - s * 0.28, cy + s * 0.56),
        (cx - s * 0.02, cy + s * 0.80),
    ], fill=stem)
    draw.polygon([
        (cx + s * 0.03, cy + s * 0.72),
        (cx + s * 0.42, cy + s * 0.35),
        (cx + s * 0.28, cy + s * 0.56),
        (cx + s * 0.02, cy + s * 0.80),
    ], fill=stem)
    draw.polygon([
        (cx, cy + s * 0.32),
        (cx - s * 0.52, cy - s * 0.02),
        (cx - s * 0.42, cy - s * 0.42),
        (cx - s * 0.14, cy - s * 0.16),
    ], fill=petal)
    draw.polygon([
        (cx, cy + s * 0.32),
        (cx + s * 0.52, cy - s * 0.02),
        (cx + s * 0.42, cy - s * 0.42),
        (cx + s * 0.14, cy - s * 0.16),
    ], fill=petal)
    draw.ellipse([cx - s * 0.26, cy - s * 0.50, cx + s * 0.26, cy + s * 0.32], fill=petal)
    for dx, dy in [(-0.22, -0.78), (0.0, -0.88), (0.22, -0.78)]:
        mid_x = cx + dx * s * 0.45
        mid_y = cy - s * 0.36
        tip_x = cx + dx * s * 1.15
        tip_y = cy + dy * s
        draw.line([(cx, cy - s * 0.04), (mid_x, mid_y), (tip_x, tip_y)], fill=stigma, width=max(3, int(s * 0.075)))
        r = s * 0.075
        draw.ellipse([tip_x - r, tip_y - r, tip_x + r, tip_y + r], fill=stigma)


def render_saffron_cover_png(
    *,
    title: str,
    subtitle: str,
    kicker: str = "",
    author: str,
    edition: str,
    bg_hex: str,
    surface_hex: str,
    accent_hex: str,
    secondary_hex: str,
    gold_hex: str,
    text_hex: str,
    muted_hex: str,
    border_hex: str,
    show_logo: bool,
    logo_path: Path | None,
    config: Any = None,
    confdir: Any = None,
    spec: Any = None,
    width: int = 1200,
    height: int = 1800,
) -> bytes:
    """Render a 1200×1800 warm editorial cookbook EPUB3 cover PNG."""
    img = Image.new("RGB", (width, height), _hex_to_rgb(bg_hex))
    draw = ImageDraw.Draw(img)

    primary = _hex_to_rgb(accent_hex, "#A83B1A")
    secondary = _hex_to_rgb(secondary_hex, "#365B3B")
    gold = _hex_to_rgb(gold_hex, "#8C5300")
    ink = _hex_to_rgb(text_hex, "#241C15")
    muted = _hex_to_rgb(muted_hex, "#594C3F")
    border = _hex_to_rgb(border_hex, "#D6CBB8")
    surface = _hex_to_rgb(surface_hex, "#F4EFE6")

    # Top terracotta band
    draw.rectangle([0, 0, width, 44], fill=primary)
    # Subtle soft lower panel
    draw.rectangle([80, height - 340, width - 80, height - 110], fill=surface)
    # Double editorial border frame
    draw.rectangle([58, 92, width - 58, height - 70], outline=border, width=4)
    draw.rectangle([76, 110, width - 76, height - 88], outline=gold, width=2)

    # Logo or botanical saffron crocus emblem
    cy = 340
    if show_logo and logo_path and logo_path.is_file():
        try:
            logo = Image.open(logo_path).convert("RGBA")
            target_h = 110
            ratio = target_h / max(1, logo.height)
            logo_r = logo.resize((int(logo.width * ratio), target_h), Image.Resampling.LANCZOS)
            img.paste(logo_r, ((width - logo_r.width) // 2, 230), logo_r)
            cy = 430
        except Exception:
            _draw_crocus_emblem(draw, width / 2, cy, 88, gold, primary, secondary)
            cy = 500
    else:
        _draw_crocus_emblem(draw, width / 2, cy, 88, gold, primary, secondary)
        cy = 500

    f_kicker = _load_font(config, confdir, spec, family_hint="lato", bold=True, size=26)
    f_title = _load_font(config, confdir, spec, family_hint="crimson", bold=True, size=94)
    f_sub = _load_font(config, confdir, spec, family_hint="crimson", bold=False, size=42)
    f_author = _load_font(config, confdir, spec, family_hint="lato", bold=True, size=36)
    f_meta = _load_font(config, confdir, spec, family_hint="lato", bold=False, size=26)

    def draw_centered(y_pos: int, txt: str, font: Any, fill: tuple[int, int, int]) -> int:
        bbox = draw.textbbox((0, 0), txt, font=font, features=["-liga"])
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text(((width - tw) // 2, y_pos), txt, font=font, fill=fill, features=["-liga"])
        return th

    if kicker:
        draw_centered(cy + 30, kicker.upper(), f_kicker, primary)
        draw.rectangle([width // 2 - 120, cy + 92, width // 2 + 120, cy + 98], fill=gold)
        ty = cy + 165
    else:
        draw.rectangle([width // 2 - 120, cy + 52, width // 2 + 120, cy + 58], fill=gold)
        ty = cy + 125
    for line in textwrap.wrap(title, width=18)[:5]:
        h = draw_centered(ty, line, f_title, ink)
        ty += max(h + 22, 108)

    if subtitle:
        ty += 40
        for line in textwrap.wrap(subtitle, width=38)[:4]:
            h = draw_centered(ty, line, f_sub, muted)
            ty += max(h + 16, 56)

    # Ornamental divider
    oy = height - 430
    draw.line([(width // 2 - 180, oy), (width // 2 - 30, oy)], fill=primary, width=3)
    draw.polygon([(width // 2, oy - 12), (width // 2 + 12, oy), (width // 2, oy + 12), (width // 2 - 12, oy)], fill=gold)
    draw.line([(width // 2 + 30, oy), (width // 2 + 180, oy)], fill=primary, width=3)

    fy = height - 290
    if author:
        draw_centered(fy, author, f_author, ink)
        fy += 60
    if edition:
        draw_centered(fy, f"EDITION {edition.upper()}", f_meta, muted)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
