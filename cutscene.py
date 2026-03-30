# cutscene.py
# Cutscene framework for Pimoroni Tufty RP2350
# Uses Pimoroni PicoGraphics + pngdec API
# Call init(display) once before using any other function.

import gc
import pngdec

try:
    from collections import namedtuple
    rect = namedtuple('rect', ['x', 'y', 'w', 'h'])
except ImportError:
    class rect:
        __slots__ = ('x', 'y', 'w', 'h')
        def __init__(self, x, y, w, h):
            self.x = x; self.y = y; self.w = w; self.h = h

# ── Canvas / display geometry ─────────────────────────────────────────────────
# All layout coordinates are in 160×120 "canvas" space.
# The canvas is centred on the 240×135 Tufty display.
CANVAS_W  = 160
CANVAS_H  = 120
DISPLAY_W = 240
DISPLAY_H = 135
OX = (DISPLAY_W - CANVAS_W) // 2   # 40 px — horizontal offset
OY = (DISPLAY_H - CANVAS_H) // 2   # 7  px — vertical offset

# ── Internal state (populated by init()) ─────────────────────────────────────
_display = None
_png     = None


def init(display):
    """Call once at startup with the PicoGraphics display object."""
    global _display, _png
    _display = display
    _png     = pngdec.PNG(display)


# ── Layout enum ───────────────────────────────────────────────────────────────
class CutsceneLayout:
    img_top   = 0
    img_btm   = 1
    img_left  = 2
    img_right = 3
    img_full  = 4


# (image_rect, text_rect) in canvas coords.  text_rect is None for img_full.
_LAYOUTS = {
    CutsceneLayout.img_top:   (rect(0,   0,  160,  60), rect(2,  62, 156,  55)),
    CutsceneLayout.img_btm:   (rect(0,  62,  160,  58), rect(2,   2, 156,  58)),
    CutsceneLayout.img_left:  (rect(0,   0,   78, 120), rect(80,  2,  78, 116)),
    CutsceneLayout.img_right: (rect(80,  0,   80, 120), rect(2,   2,  78, 116)),
    CutsceneLayout.img_full:  (rect(0,   0,  160, 120), None),
}

# Approximate line heights (px) at scale=1 for each PicoGraphics bitmap font
_LINE_HEIGHTS = {
    "bitmap6":          7,
    "bitmap8":          9,
    "bitmap14_outline": 15,
    "sans":             9,
}
_DEFAULT_LINE_H = 9


def _lh(font, scale=1):
    return _LINE_HEIGHTS.get(font, _DEFAULT_LINE_H) * scale


# ── Public helpers ────────────────────────────────────────────────────────────

def word_wrap(text, font, w, h):
    """
    Return a list of strings (one per rendered line) that fit within
    a bounding box of `w` × `h` pixels using `font` at scale=1.
    Newlines in `text` force paragraph breaks.
    """
    _display.set_font(font)
    line_h    = _lh(font)
    max_lines = max(1, h // line_h)
    lines     = []

    for para in text.split('\n'):
        if len(lines) >= max_lines:
            break
        if para == '':
            lines.append('')
            continue
        words = para.split(' ')
        cur   = ''
        for word in words:
            if len(lines) >= max_lines:
                break
            candidate = ((cur + ' ' + word).strip()) if cur else word
            try:
                fits = _display.measure_text(candidate, scale=1) <= w
            except Exception:
                fits = len(candidate) * 6 <= w
            if fits:
                cur = candidate
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur and len(lines) < max_lines:
            lines.append(cur)

    return lines


def draw_wrapped_text(text, font, area, color=None, scale=1):
    """
    Draw word-wrapped text inside `area` (a rect in canvas coords).
    Newlines are treated as paragraph breaks.
    `color` is a PicoGraphics pen value; defaults to white if omitted.
    """
    _display.set_font(font)
    if color is None:
        color = _display.create_pen(255, 255, 255)
    _display.set_pen(color)

    line_h  = _lh(font, scale)
    abs_x   = area.x + OX
    abs_y0  = area.y + OY
    abs_ymax = abs_y0 + area.h
    cur_y   = abs_y0

    try:
        _display.set_clip(abs_x, abs_y0, area.w, area.h)
    except Exception:
        pass

    for para in text.split('\n'):
        if cur_y >= abs_ymax:
            break
        if para == '':
            cur_y += line_h
            continue
        words = para.split(' ')
        cur   = ''
        for word in words:
            if cur_y >= abs_ymax:
                break
            candidate = ((cur + ' ' + word).strip()) if cur else word
            try:
                fits = _display.measure_text(candidate, scale=scale) <= area.w
            except Exception:
                fits = len(candidate) * 6 * scale <= area.w
            if fits:
                cur = candidate
            else:
                if cur:
                    _display.text(cur, abs_x, cur_y, wordwrap=-1, scale=scale)
                    cur_y += line_h
                cur = word
        if cur and cur_y < abs_ymax:
            _display.text(cur, abs_x, cur_y, wordwrap=-1, scale=scale)
            cur_y += line_h

    try:
        _display.remove_clip()
    except Exception:
        pass


# ── CutsceneScreen ────────────────────────────────────────────────────────────

class CutsceneScreen:
    """One cutscene card: an image + text in a given layout."""

    def __init__(self, image, text, layout=CutsceneLayout.img_top, font="bitmap8"):
        self.image  = image
        self.text   = text
        self.layout = layout
        self.font   = font

    def draw(self):
        img_rect, txt_rect = _LAYOUTS[self.layout]
        ix = OX + img_rect.x
        iy = OY + img_rect.y

        # ── image ──────────────────────────────────────────────────────────
        try:
            _display.set_clip(ix, iy, img_rect.w, img_rect.h)
            _png.open_file("assets/" + self.image + ".png")
            _png.decode(ix, iy)
            _display.remove_clip()
        except MemoryError:
            try:
                _display.remove_clip()
            except Exception:
                pass
            _display.set_pen(_display.create_pen(40, 40, 80))
            _display.rectangle(ix, iy, img_rect.w, img_rect.h)
            _display.set_pen(_display.create_pen(255, 255, 255))
            _display.set_font("bitmap8")
            _display.text("MEM ERR", ix + 2, iy + 2, wordwrap=-1, scale=1)
        except Exception:
            try:
                _display.remove_clip()
            except Exception:
                pass
            _display.set_pen(_display.create_pen(40, 40, 80))
            _display.rectangle(ix, iy, img_rect.w, img_rect.h)

        # ── text ───────────────────────────────────────────────────────────
        if txt_rect and self.text:
            white = _display.create_pen(255, 255, 255)
            draw_wrapped_text(self.text, self.font, txt_rect, white)

        gc.collect()


# ── Cutscene ──────────────────────────────────────────────────────────────────

class Cutscene:
    """Manages an ordered list of CutsceneScreen objects."""

    def __init__(self, screens):
        self.screens = list(screens)
        self.index   = 0

    def reset(self):
        self.index = 0

    def advance(self):
        """Move to the next screen. Returns False when past the last screen."""
        self.index += 1
        return self.index < len(self.screens)

    def draw(self):
        """Draw the current screen (no display.update() call — caller's job)."""
        if 0 <= self.index < len(self.screens):
            self.screens[self.index].draw()
