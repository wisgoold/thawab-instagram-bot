"""Classic minimalist 1080x1080 Arabic quote renderer for @thawab."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, Tuple

from PIL import Image, ImageDraw, ImageFont, features

# Design tokens matching the approved warm-ivory classic template
CANVAS_SIZE: Tuple[int, int] = (1080, 1080)
BG_COLOR = (248, 245, 238)         # #F8F5EE warm ivory-cream
BORDER_COLOR = (205, 184, 140)     # muted warm gold frame
ACCENT_COLOR = (139, 38, 53)       # #8B2635 deep burgundy divider
TEXT_COLOR = (30, 30, 30)          # #1E1E1E charcoal
META_COLOR = (110, 102, 92)        # muted gray-brown citation
ACCOUNT_LABEL = "ثواب"
BOOK_LABEL = "أفي السنة شك؟"

FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)

BOLD_FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)


def _has_raqm() -> bool:
    try:
        return bool(features.check("raqm"))
    except Exception:
        return False


def _shape_arabic(text: str) -> str:
    """Use native HarfBuzz via raqm when available; fallback otherwise."""
    if _has_raqm():
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display

        return get_display(arabic_reshaper.reshape(text))
    except ImportError:
        return text


def _normalize_citation(text: str) -> str:
    """Replace glyphs missing from Noto Naskh Arabic ((), bullet) with clean Arabic-safe punctuation."""
    cleaned = text.replace(" • ", " — ").replace("•", "—")
    cleaned = cleaned.replace(" (", ": ").replace("(", "").replace(")", "")
    cleaned = cleaned.replace(" :", ":").replace("  ", " ").strip()
    return cleaned


def _load_font(candidates: Iterable[str], size: int) -> ImageFont.FreeTypeFont:
    custom = os.environ.get("ARABIC_FONT_PATH")
    if custom and Path(custom).is_file():
        return ImageFont.truetype(custom, size=size)
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    raise FileNotFoundError(
        "لم يتم العثور على خط عربي مناسب. ثبّت حزمة fonts-noto-core أو حدّد ARABIC_FONT_PATH."
    )


def _measure_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
) -> Tuple[int, int]:
    kwargs = {"direction": "rtl"} if _has_raqm() else {}
    bbox = draw.textbbox((0, 0), _shape_arabic(text), font=font, **kwargs)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip() if current else word
        width, _ = _measure_text(draw, candidate, font)
        if width <= max_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _wrap_balanced(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    """Reflow wrapped lines to eliminate orphan single-word trailing lines."""
    initial = _wrap_text(draw, text, font, max_width)
    target_lines = len(initial)
    if target_lines <= 1:
        return initial

    # Binary search the tightest width that still fits in `target_lines`
    low = max_width // 2
    high = max_width
    best = initial
    while low <= high:
        mid = (low + high) // 2
        candidate = _wrap_text(draw, text, font, mid)
        if len(candidate) <= target_lines:
            best = candidate
            high = mid - 10
        else:
            low = mid + 10
    return best


def _pick_quote_layout(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_width: int,
    max_height: int,
) -> Tuple[ImageFont.FreeTypeFont, list[str], int]:
    """Scale Arabic font cleanly so any quote fits comfortably centered."""
    for size in (58, 52, 48, 44, 40, 36):
        font = _load_font(BOLD_FONT_CANDIDATES, size)
        lines = _wrap_balanced(draw, text, font, max_width)
        line_height = int(size * 1.75)
        total_height = line_height * len(lines)
        if total_height <= max_height and len(lines) <= 6:
            return font, lines, line_height
    font = _load_font(BOLD_FONT_CANDIDATES, 34)
    lines = _wrap_balanced(draw, text, font, max_width)
    return font, lines, int(34 * 1.75)


def render_quote_card(
    text: str,
    source: str,
    output_path: str | Path,
    account_name: str = ACCOUNT_LABEL,
    book_name: str = BOOK_LABEL,
) -> Path:
    """Render a 1080x1080 PNG card matching the approved Thawab Instagram layout."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    width, height = CANVAS_SIZE
    img = Image.new("RGB", CANVAS_SIZE, BG_COLOR)
    draw = ImageDraw.Draw(img)

    # Outer muted-gold rectangular border frame
    margin = 104
    draw.rectangle(
        [margin, margin, width - margin, height - margin],
        outline=BORDER_COLOR,
        width=3,
    )

    rtl_kwargs = {"direction": "rtl"} if _has_raqm() else {}

    # Top labels inside frame: account on top-right, book title on top-left
    header_font = _load_font(FONT_CANDIDATES, 32)
    header_y = margin + 46
    side_pad = margin + 48

    draw.text(
        (width - side_pad, header_y),
        _shape_arabic(account_name),
        font=header_font,
        fill=TEXT_COLOR,
        anchor="ra",
        **rtl_kwargs,
    )
    draw.text(
        (side_pad, header_y),
        _shape_arabic(book_name),
        font=header_font,
        fill=TEXT_COLOR,
        anchor="la",
        **rtl_kwargs,
    )

    # Centered quote block
    max_text_width = width - (margin + 72) * 2
    max_text_height = 460
    quote_font, lines, line_height = _pick_quote_layout(
        draw, text, max_text_width, max_text_height
    )

    total_height = line_height * len(lines)
    # Slightly above dead-center so divider + source balance the frame harmoniously
    start_y = int((height - total_height) / 2) - 20

    for idx, line in enumerate(lines):
        y = start_y + idx * line_height
        draw.text(
            (width // 2, y),
            _shape_arabic(line),
            font=quote_font,
            fill=TEXT_COLOR,
            anchor="ma",
            **rtl_kwargs,
        )

    # Subtle deep-burgundy horizontal divider line
    divider_y = height - margin - 132
    half_line = 58
    draw.line(
        [(width // 2 - half_line, divider_y), (width // 2 + half_line, divider_y)],
        fill=ACCENT_COLOR,
        width=3,
    )

    # Source / citation underneath divider (normalized for complete Noto glyph coverage)
    source_font = _load_font(FONT_CANDIDATES, 26)
    draw.text(
        (width // 2, divider_y + 34),
        _shape_arabic(_normalize_citation(source)),
        font=source_font,
        fill=META_COLOR,
        anchor="ma",
        **rtl_kwargs,
    )

    img.save(out, format="PNG", optimize=True)
    return out
