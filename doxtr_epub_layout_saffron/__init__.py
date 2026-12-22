"""Saffron editorial cookbook zero-JS EPUB3 layout theme."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from doxtr_epub_layout_core.cover import sample_png_corner_hex
from doxtr_epub_layout_core.tokens import resolve_epub_palettes
from doxtr_theme_core import register_layout

from .cover import has_custom_cover_background, render_saffron_cover_png

__version__ = "0.1.0"

THEME_DIR = Path(__file__).resolve().parent

register_layout(
    "epub",
    "saffron",
    "doxtr_epub_layout_saffron",
    html_theme_name="doxtr_epub_saffron",
    priority=100,
)


def _is_epub_builder(app: Any) -> bool:
    builder = getattr(app, "builder", None)
    if builder is None:
        return False
    name = str(getattr(builder, "name", "") or "").lower()
    return name.startswith("epub") or getattr(builder, "format", None) == "epub"


def _write_saffron_cover_if_owned(app: Any) -> None:
    if not _is_epub_builder(app):
        return
    theme_name = str(getattr(app.config, "epub_theme", "") or "").strip()
    if theme_name not in {"doxtr_epub_saffron", "doxtr_epub_layout_saffron"}:
        return
    if not getattr(app, "_doxtr_epub_owns_cover", False):
        return
    if not getattr(app.config, "doxtr_epub_auto_cover", True):
        return
    if has_custom_cover_background(app.config, confdir=getattr(app, "confdir", None)):
        return

    spec, light_pal, dark_pal, _wcag, _, scheme = resolve_epub_palettes(app.config)
    meta = dict(getattr(app.config, "doxtr_theme_saffron_cookbook_meta", None) or {})
    show_logo = bool(getattr(app.config, "doxtr_theme_saffron_show_logo", True))
    title = str(meta.get("title") or getattr(app.config, "project", "") or "Cookbook")
    subtitle = str(meta.get("subtitle") or "")
    kicker = str(meta.get("kicker") if "kicker" in meta else ("EDITORIAL COOKBOOK COLLECTION" if meta else ""))
    author = str(meta.get("author") or getattr(app.config, "author", "") or "")
    edition = str(meta.get("edition") or getattr(app.config, "release", "") or "")

    logo_light: Path | None = None
    logo_dark: Path | None = None
    if show_logo:
        custom_logo = getattr(app.config, "html_logo", None)
        if custom_logo and Path(str(custom_logo)).is_file():
            logo_light = Path(str(custom_logo))
            logo_dark = logo_light
        else:
            b = getattr(spec, "branding", None)
            if b and b.logo_light and Path(b.logo_light).is_file():
                logo_light = Path(b.logo_light)
            if b and b.logo_dark and Path(b.logo_dark).is_file():
                logo_dark = Path(b.logo_dark)

    use_dark = scheme == "dark"
    active_pal = dark_pal if use_dark else light_pal
    static_dir = Path(app.outdir) / "_static"
    static_dir.mkdir(parents=True, exist_ok=True)

    primary_png = render_saffron_cover_png(
        title=title,
        subtitle=subtitle,
        kicker=kicker,
        author=author,
        edition=edition,
        bg_hex=active_pal.get("page", "#171310" if use_dark else "#FCF9F4"),
        surface_hex=active_pal.get("surface", "#211B16" if use_dark else "#F4EFE6"),
        accent_hex=active_pal.get("primary", "#F08A5D" if use_dark else "#A83B1A"),
        secondary_hex=active_pal.get("secondary", "#8EC995" if use_dark else "#365B3B"),
        gold_hex=active_pal.get("accent", "#F2BE54" if use_dark else "#8C5300"),
        text_hex=active_pal.get("text", "#F5EFE6" if use_dark else "#241C15"),
        muted_hex=active_pal.get("text_muted", "#C4B6A4" if use_dark else "#594C3F"),
        border_hex=active_pal.get("border", "#44382E" if use_dark else "#D6CBB8"),
        show_logo=show_logo,
        logo_path=logo_dark if use_dark else logo_light,
        config=app.config,
        confdir=getattr(app, "confdir", None),
        spec=spec,
    )
    (static_dir / "doxtr-epub-cover.png").write_bytes(primary_png)
    app._doxtr_epub_cover_dims = (1200, 1800)
    app._doxtr_epub_cover_bg = sample_png_corner_hex(primary_png)

    dark_href: str | None = None
    dark_bg: str | None = None
    if scheme == "auto":
        dark_png = render_saffron_cover_png(
            title=title,
            subtitle=subtitle,
            kicker=kicker,
            author=author,
            edition=edition,
            bg_hex=dark_pal.get("page", "#171310"),
            surface_hex=dark_pal.get("surface", "#211B16"),
            accent_hex=dark_pal.get("primary", "#F08A5D"),
            secondary_hex=dark_pal.get("secondary", "#8EC995"),
            gold_hex=dark_pal.get("accent", "#F2BE54"),
            text_hex=dark_pal.get("text", "#F5EFE6"),
            muted_hex=dark_pal.get("text_muted", "#C4B6A4"),
            border_hex=dark_pal.get("border", "#44382E"),
            show_logo=show_logo,
            logo_path=logo_dark,
            config=app.config,
            confdir=getattr(app, "confdir", None),
            spec=spec,
        )
        (static_dir / "doxtr-epub-cover-dark.png").write_bytes(dark_png)
        dark_href = "_static/doxtr-epub-cover-dark.png"
        dark_bg = sample_png_corner_hex(dark_png)

    app._doxtr_epub_cover_dark_href = dark_href
    app._doxtr_epub_cover_dark_bg = dark_bg


def _copy_saffron_logos_for_epub(app: Any) -> None:
    if not _is_epub_builder(app):
        return
    if not bool(getattr(app.config, "doxtr_theme_saffron_show_logo", True)):
        return
    try:
        from doxtr_theme_saffron import ASSETS_DIR
    except Exception:
        return
    outdir = getattr(app, "outdir", None)
    if not outdir:
        return
    static_dir = Path(str(outdir)) / "_static"
    static_dir.mkdir(parents=True, exist_ok=True)
    for fname in ("saffron_logo_light.png", "saffron_logo_dark.png"):
        src = ASSETS_DIR / fname
        if src.is_file():
            dst = static_dir / fname
            if not dst.is_file():
                shutil.copy2(src, dst)


def _on_config_inited_saffron_epub(app: Any, config: Any) -> None:
    raw = getattr(config, "_raw_config", None) or {}
    current_theme = str(getattr(config, "epub_theme", "") or "").strip()
    if "epub_theme" not in raw and current_theme in {"", "epub", "doxtr_epub_core"}:
        config.epub_theme = "doxtr_epub_saffron"


def _on_builder_inited_saffron_epub_pre(app: Any) -> None:
    if not _is_epub_builder(app):
        return
    raw = getattr(app.config, "_raw_config", None) or {}
    current_theme = str(getattr(app.config, "epub_theme", "") or "").strip()
    if "epub_theme" not in raw and current_theme in {"", "epub", "doxtr_epub_core"}:
        app.config.epub_theme = "doxtr_epub_saffron"

    builder = app.builder
    if not getattr(builder, "_doxtr_epub_saffron_wrapped_finish", False):
        orig_handle_finish = builder.handle_finish

        def _wrapped_saffron_finish() -> Any:
            _copy_saffron_logos_for_epub(app)
            _write_saffron_cover_if_owned(app)
            return orig_handle_finish()

        builder.handle_finish = _wrapped_saffron_finish
        builder._doxtr_epub_saffron_wrapped_finish = True


def _on_builder_inited_saffron_epub_post(app: Any) -> None:
    _copy_saffron_logos_for_epub(app)
    _write_saffron_cover_if_owned(app)


def setup(app: Any) -> dict[str, Any]:
    """Sphinx extension entry point for ``doxtr_epub_layout_saffron``."""
    app.setup_extension("doxtr_theme_core")
    register_layout(
        "epub",
        "saffron",
        "doxtr_epub_layout_saffron",
        html_theme_name="doxtr_epub_saffron",
        priority=100,
    )
    app.connect("config-inited", _on_config_inited_saffron_epub, priority=400)
    app.connect("builder-inited", _on_builder_inited_saffron_epub_pre, priority=400)
    app.setup_extension("doxtr_epub_layout_core")
    app.connect("builder-inited", _on_builder_inited_saffron_epub_post, priority=600)

    app.add_html_theme("doxtr_epub_saffron", str(THEME_DIR))
    app.add_html_theme("doxtr_epub_layout_saffron", str(THEME_DIR))

    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
