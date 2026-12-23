"""Tests for ``doxtr_epub_layout_saffron`` EPUB3 theme, covers, fonts, zero-JS, and valid XML."""

from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest
from PIL import Image
from sphinx.application import Sphinx

import doxtr_epub_layout_saffron  # noqa: F401
from doxtr_theme_core import get_layout


def test_epub_layout_saffron_registered() -> None:
    reg = get_layout("epub", "saffron")
    assert reg is not None
    assert reg.extension_name == "doxtr_epub_layout_saffron"
    assert reg.html_theme_name == "doxtr_epub_saffron"


def test_epub_saffron_zero_js_valid_xml_covers_and_fonts(tmp_path: Path) -> None:
    pytest.importorskip("doxtr_theme_saffron")
    src = tmp_path / "src"
    out = tmp_path / "epub_out"
    src.mkdir()
    Image.new("RGB", (400, 300), (180, 90, 45)).save(src / "torte.png")

    (src / "conf.py").write_text(
        """
project = "Saffron Cookbook"
author = "Test Baker"
release = "1.0"
extensions = ["doxtr_theme_saffron"]
epub_basename = "saffron_test"
epub_title = project
epub_author = author
doxtr_color_scheme = "auto"
""",
        encoding="utf-8",
    )
    (src / "index.rst").write_text(
        """
Saffron Cookbook
================

.. recipe-index::

.. toctree::
   torte
""",
        encoding="utf-8",
    )
    (src / "torte.rst").write_text(
        """
Chocolate Olive Oil Torte
=========================

.. recipe:: Dark Chocolate Olive Oil Torte
   :servings: 8 slices
   :total: 55 min
   :course: Desserts
   :diet: gluten-free
   :image: torte.png

   .. ingredients::
      200 g | dark chocolate (70%)
      150 ml | extra-virgin olive oil
      4 | large eggs

   .. steps::
      Melt chocolate, whisk in oil and eggs, bake :timer:`35 min`.

   .. nutrition::
      :per: per slice
      :serving-weight: 100 g

      Calories | 430 kcal
      Protein | 6 g
""",
        encoding="utf-8",
    )
    Sphinx(src, src, out, tmp_path / "dt", buildername="epub").build(force_all=True)
    epub_path = out / "saffron_test.epub"
    assert epub_path.is_file()

    with zipfile.ZipFile(epub_path) as zf:
        names = set(zf.namelist())
        assert any(n.endswith("doxtr-epub-saffron.css") for n in names)
        assert any(n.endswith("doxtr-epub-cover.png") for n in names)
        assert any(n.endswith("doxtr-epub-cover-dark.png") for n in names)
        assert not any(
            n.endswith(
                (
                    "doxtr-core.js",
                    "doxtr-recipe-calc.js",
                    "doxtr-kitchen-timers.js",
                    "doxtr-nutrition-mix.js",
                    "doxtr-saffron-sw.js",
                    "doxtr-recipe-finder.js",
                )
            )
            for n in names
        )

        light_bytes = next(zf.read(n) for n in names if n.endswith("doxtr-epub-cover.png"))
        dark_bytes = next(zf.read(n) for n in names if n.endswith("doxtr-epub-cover-dark.png"))
        assert light_bytes != dark_bytes

        font_entries = [n for n in names if n.lower().endswith(".ttf")]
        assert len(font_entries) >= 15

        assert any(n.endswith("_static/saffron_logo_light.png") for n in names)
        assert any(n.endswith("_static/saffron_logo_dark.png") for n in names)
        opf_txt = next(zf.read(n).decode("utf-8") for n in names if n.endswith("content.opf"))
        assert "saffron_logo_light.png" in opf_txt
        assert "saffron_logo_dark.png" in opf_txt

        for n in names:
            if n.endswith((".xhtml", ".svg", ".opf", ".xml", ".ncx")):
                ET.fromstring(zf.read(n))

        torte_xhtml = next(zf.read(n).decode("utf-8") for n in names if n.endswith("torte.xhtml"))
        assert "saffron-epub-recipe" in torte_xhtml
        assert "Per 100 g (mixed)" in torte_xhtml
        assert "430 kcal" in torte_xhtml
        assert "<input" not in torte_xhtml
        assert "<button" not in torte_xhtml
        assert "application/ld+json" not in torte_xhtml

        # Verify no CSS4 light-dark/color-mix leaked into EPUB CSS
        css_txt = next(zf.read(n).decode("utf-8") for n in names if n.endswith("doxtr-epub-saffron.css"))
        assert "light-dark(" not in css_txt
        assert "color-mix(" not in css_txt
