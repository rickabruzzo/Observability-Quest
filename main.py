# main.py — "Observe or Perish"
# A Honeycomb Choose-Your-Own-Adventure for Pimoroni Tufty RP2350
#
# Controls:
#   Button A (far left)  — Honeycomb choice / advance
#   Button E (far right) — Competitor choice / advance
#   B / C / D            — advance narrative screens only

import gc
import time
import pngdec
from machine import Pin

from picographics import PicoGraphics, DISPLAY_TUFTY2040
import tufty2040

from cutscene import (
    init as cutscene_init,
    CutsceneScreen, CutsceneLayout,
    draw_wrapped_text, rect,
    OX, OY, CANVAS_W, CANVAS_H,
)

# ── Display ───────────────────────────────────────────────────────────────────
display = PicoGraphics(display=DISPLAY_TUFTY2040)

# Backlight on
try:
    display.set_backlight(1.0)
except Exception:
    try:
        _bl = Pin(tufty2040.BACKLIGHT, Pin.OUT)
        _bl.on()
    except Exception:
        pass

cutscene_init(display)
_png = pngdec.PNG(display)

# ── Colour palette ────────────────────────────────────────────────────────────
C_BG     = display.create_pen(10,  10,  30)
C_BLACK  = display.create_pen(0,   0,   0)
C_WHITE  = display.create_pen(255, 255, 255)
C_YELLOW = display.create_pen(255, 215,   0)
C_GREEN  = display.create_pen(0,   210,  80)
C_RED    = display.create_pen(220,  40,  40)
C_LGBG   = display.create_pen(0,    35,  18)   # left (Honeycomb) panel bg
C_RGBG   = display.create_pen(38,    8,   8)   # right (Competitor) panel bg
C_GRAY   = display.create_pen(70,   70,  70)

# ── Buttons ───────────────────────────────────────────────────────────────────
# BadgeOS v4.03: buttons are read via the `io` module, not machine.Pin.
# io.pressed is a set of currently-pressed button constants.
# BUTTON_D does not exist in this firmware version — never reference it directly.
import io

_DEBOUNCE_MS   = 200
_last_press_ms = 0


def _debounced():
    return time.ticks_diff(time.ticks_ms(), _last_press_ms) >= _DEBOUNCE_MS


def _stamp():
    global _last_press_ms
    _last_press_ms = time.ticks_ms()


def any_button():
    if not _debounced():
        return False
    if bool(io.pressed):
        _stamp()
        return True
    return False


def honeycomb_pressed():
    """True only on Button A (Honeycomb / left choice)."""
    if not _debounced():
        return False
    btn = getattr(io, "BUTTON_A", None)
    if btn is not None and btn in io.pressed:
        _stamp()
        return True
    return False


def competitor_pressed():
    """True only on Button E (Competitor / right choice)."""
    if not _debounced():
        return False
    btn = getattr(io, "BUTTON_E", None)
    if btn is not None and btn in io.pressed:
        _stamp()
        return True
    return False


# ── Low-level image loader ────────────────────────────────────────────────────
def _blit(name, x, y, clip_w=None, clip_h=None):
    """Decode a PNG from assets/ at display position (x, y), with optional clip."""
    clipping = clip_w is not None and clip_h is not None
    try:
        if clipping:
            display.set_clip(x, y, clip_w, clip_h)
        _png.open_file("assets/" + name + ".png")
        _png.decode(x, y)
        if clipping:
            display.remove_clip()
    except MemoryError:
        if clipping:
            try: display.remove_clip()
            except Exception: pass
        w = clip_w or CANVAS_W
        h = clip_h or CANVAS_H
        display.set_pen(C_GRAY)
        display.rectangle(x, y, w, h)
        display.set_pen(C_WHITE)
        display.set_font("bitmap8")
        display.text("MEM ERR", x + 2, y + 2, wordwrap=-1, scale=1)
    except Exception:
        if clipping:
            try: display.remove_clip()
            except Exception: pass
        display.set_pen(C_GRAY)
        display.rectangle(x, y, clip_w or 80, clip_h or 40)
    finally:
        gc.collect()


def _clear():
    display.set_pen(C_BG)
    display.clear()


# ── Panel text helper (absolute display coords, no canvas offset) ─────────────
def _panel_text(text, x, y, max_w, max_h, color, scale=1):
    display.set_font("bitmap8")
    display.set_pen(color)
    lh    = 9 * scale
    cur_y = y
    for line in text.split('\n'):
        if cur_y + lh > y + max_h:
            break
        if line == '':
            cur_y += lh
            continue
        words = line.split(' ')
        cur   = ''
        for word in words:
            candidate = ((cur + ' ' + word).strip()) if cur else word
            try:
                fits = display.measure_text(candidate, scale=scale) <= max_w
            except Exception:
                fits = len(candidate) * 6 * scale <= max_w
            if fits:
                cur = candidate
            else:
                if cur:
                    display.text(cur, x, cur_y, wordwrap=-1, scale=scale)
                    cur_y += lh
                    if cur_y + lh > y + max_h:
                        break
                cur = word
        if cur and cur_y < y + max_h:
            display.text(cur, x, cur_y, wordwrap=-1, scale=scale)
            cur_y += lh


# ── Scenario data ─────────────────────────────────────────────────────────────
SCENARIOS = [

    # 1 — LLM Observability (Intercom / Fin AI)
    {
        "image": "s1_llm",
        "intro": [
            {"text": "LEAD ENGINEER\nCUSTOMER SERVICE PLATFORM\n\nYour team just connected 12 different LLMs to power your AI chatbot. It looked great in staging.\n\nNow it's 3am and you've had your fourth outage this week."},
            {"text": "The system is slow and unstable. SLO burn is accelerating. Your on-call rotation is already exhausted.\n\nYou need to find the root cause -- fast.\n\nHOW DO YOU WANT TO INVESTIGATE?"},
        ],
        "choice_a": "USE HONEYCOMB\nLLM OBSERVABILITY",
        "choice_b": "USE SPLUNK\nON DEBUG LOGS",
        "win_text":  "NICE WORK.\n\nWith Honeycomb's LLM observability, you traced every request across all 12 models in minutes.\n\nYou found a load-bearing nightly cron job was quietly starving threads at peak hours. Fixed before customers noticed.\n\nSLO: RECOVERED.",
        "lose_text": "BAD CALL.\n\nYou opened Splunk and started grepping logs at 3am.\n\nTwo hours later you've read 40,000 lines of JSON and found nothing. Your customers are tweeting. Your CEO is awake.\n\nCongratulations. The incident is now your personality.",
    },

    # 2 — Distributed Tracing (Nubank / Digital Banking)
    {
        "image": "s2_microservices",
        "intro": [
            {"text": "CTO\nFINTECH COMPANY\n\nYou just completed a 2-year migration. Your on-prem monolith is gone. You now run on 350 cloud microservices.\n\nIt is beautiful. It is also completely opaque."},
            {"text": "Customer transactions are taking a mysterious path through your new architecture. Support tickets are climbing.\n\nYou need to understand the complete customer journey through your platform.\n\nWHAT IS YOUR OBSERVABILITY STRATEGY?"},
        ],
        "choice_a": "USE HONEYCOMB\n+ DISTRIBUTED TRACING",
        "choice_b": "NEW RELIC DASHBOARD\nPER MICROSERVICE",
        "win_text":  "EXCELLENT.\n\nWith Honeycomb's high-cardinality spans, you tagged every event with User ID and Trace ID.\n\nNow you can follow any customer's exact journey through all 350 services in a single query.\n\nYou found the broken service in 4 minutes. RCA done.",
        "lose_text": "BOLD CHOICE.\n\nYou now have 350 New Relic dashboards. Each one shows a green checkmark.\n\nMeanwhile, customer transactions are silently failing between services. Metrics have no context.\n\nYour dashboards are fine. Your customers are not.",
    },

    # 3 — Frontend Observability (Fender)
    {
        "image": "s3_ecommerce",
        "intro": [
            {"text": "DIRECTOR OF PLATFORM ENGINEERING\nMUSIC INSTRUMENT BRAND\n\nYour e-commerce site sells guitars. Your learning app teaches people to play them.\n\nBoth apps are slow for some users. You just don't know which users, which browsers, or why."},
            {"text": "Leadership is watching conversion rates drop. Someone mentions 'Core Web Vitals.' Your existing RUM tool shows a single average page load time.\n\nAverage is a lie. You need the outliers.\n\nWHAT DO YOU DO?"},
        ],
        "choice_a": "HONEYCOMB FRONTEND\nOBSERVABILITY",
        "choice_b": "KEEP THE EXISTING\nRUM TOOL",
        "win_text":  "GOOD INSTINCTS.\n\nWith Honeycomb's frontend observability, you tagged traces with User ID and browser context.\n\nYou found a specific Chrome version was causing 14-second load times for 8% of users -- hidden inside your averages.\n\nFixed. Conversions up. Guitars sold.",
        "lose_text": "MOMENT OF SILENCE.\n\nYour RUM dashboard shows average page load: 2.1 seconds. Looks fine.\n\nSomewhere, 8% of your users are watching a spinner. They're buying from a competitor.\n\nYour aggregate metrics are a beautiful lie and you will never know it.",
    },

    # 4 — Tooling Consolidation (Duolingo)
    {
        "image": "s4_spaghetti",
        "intro": [
            {"text": "STAFF SITE RELIABILITY ENGINEER\nLANGUAGE LEARNING PLATFORM\n\nYou run a 99.99% reliability initiative. Your service graph looks like a plate of spaghetti.\n\nYou have: a log platform, an APM tool, a metrics system, a separate tracing tool, and a SIEM."},
            {"text": "When incidents happen, engineers spend hours pivoting between 5 different platforms trying to stitch together a narrative.\n\nLicensing costs are ballooning. Morale is suffering.\n\nHOW DO YOU FIX YOUR OBSERVABILITY STACK?"},
        ],
        "choice_a": "CONSOLIDATE INTO\nHONEYCOMB",
        "choice_b": "ADD A SIXTH TOOL\nTO CORRELATE THE OTHERS",
        "win_text":  "GENIUS MOVE.\n\nYou sunsetted 3 tools and migrated everything into Honeycomb.\n\nLogs, traces, and metrics -- unified. Engineers stop pivoting between platforms. Incident narrative: instant.\n\nTooling costs down 16%. On-call burnout: measurably lower. Your team sleeps again.",
        "lose_text": "A BOLD VISION.\n\nYou bought a sixth tool to correlate the other five.\n\nIt requires its own oncall rotation, has a 40-page setup guide, and costs more than the five tools combined.\n\nThe spaghetti now has a sixth noodle. Bon appetit.",
    },

    # 5 — High-Cardinality Tracing (Moov / Payments)
    {
        "image": "s5_payments",
        "intro": [
            {"text": "CTO\nPAYMENTS PLATFORM\n\nYour platform moves money through a complex chain: your app, 3 payment processors, a card issuer, and a bank.\n\nA transaction just failed. A client is on the phone. You have no idea where the money stopped."},
            {"text": "Your platform processes thousands of transactions a minute. Each one touches 6 external providers.\n\nThe risk and fraud team also needs visibility. So does product.\n\nYou need ONE tool everyone can use to trace a single dollar from start to finish.\n\nWHAT DO YOU CHOOSE?"},
        ],
        "choice_a": "HONEYCOMB\nHIGH-CARDINALITY TRACING",
        "choice_b": "GRAFANA DASHBOARDS\nON AGGREGATE METRICS",
        "win_text":  "PERFECT.\n\nWith Honeycomb, you trace any individual transaction through all 6 hops in seconds.\n\nYour engineering team, product team, AND risk/fraud team all query the same data. No more silos.\n\nThe failed transaction: found in 90 seconds. Client satisfied. You slept fine.",
        "lose_text": "INTERESTING CHOICE.\n\nYour Grafana dashboard shows: transactions per second: normal. Error rate: 0.02%.\n\nThat 0.02% is your client's $40,000 wire transfer, frozen somewhere between provider 3 and provider 4.\n\nYou will be on this call for four hours. The dashboard stays green the whole time.",
    },
]


# ── Screen draw functions ─────────────────────────────────────────────────────

def draw_title():
    _clear()
    _blit("title_screen", OX, OY)
    display.update()


def draw_intro(scenario, idx):
    _clear()
    CutsceneScreen(
        image  = scenario["image"],
        text   = scenario["intro"][idx]["text"],
        layout = CutsceneLayout.img_top,
    ).draw()
    display.update()
    gc.collect()


def draw_choice(scenario):
    _clear()

    # Header image — top 30 px of canvas
    _blit("choice_header", OX, OY, CANVAS_W, 30)

    # Two side-by-side panels below the header
    panel_top = OY + 32
    panel_h   = CANVAS_H - 34      # 86 px
    panel_w   = (CANVAS_W - 2) // 2  # 79 px each, 2 px gap

    lx = OX              # left panel absolute x
    rx = OX + panel_w + 2  # right panel absolute x

    # Panel backgrounds
    display.set_pen(C_LGBG)
    display.rectangle(lx, panel_top, panel_w, panel_h)
    display.set_pen(C_RGBG)
    display.rectangle(rx, panel_top, panel_w, panel_h)

    # Key hints
    display.set_font("bitmap8")
    display.set_pen(C_GREEN)
    display.text("[ A ]", lx + 2, panel_top + 2, wordwrap=-1, scale=1)
    display.set_pen(C_RED)
    display.text("[ E ]", rx + 2, panel_top + 2, wordwrap=-1, scale=1)

    # Choice copy (below key hints, word-wrapped per panel)
    label_top = panel_top + 13
    label_h   = panel_h  - 13

    _panel_text(scenario["choice_a"], lx + 2, label_top, panel_w - 4, label_h, C_GREEN)
    _panel_text(scenario["choice_b"], rx + 2, label_top, panel_w - 4, label_h, C_RED)

    gc.collect()
    display.update()


def draw_win(scenario):
    _clear()
    CutsceneScreen(
        image  = "success",
        text   = scenario["win_text"],
        layout = CutsceneLayout.img_top,
    ).draw()
    display.update()
    gc.collect()


def draw_lose(scenario):
    _clear()
    CutsceneScreen(
        image  = "failure",
        text   = scenario["lose_text"],
        layout = CutsceneLayout.img_top,
    ).draw()
    display.update()
    gc.collect()


def draw_transition():
    _clear()
    _blit("hex_transition", OX, OY)
    display.update()


def draw_final(score):
    _clear()
    _blit("final_score", OX, OY)

    # Dynamic score — large yellow text at canvas coord (~58, 66)
    display.set_pen(C_YELLOW)
    display.set_font("bitmap8")
    display.text(str(score) + " / 5", OX + 58, OY + 66, wordwrap=-1, scale=3)

    # Verdict line
    if   score == 5: verdict = "PRODUCTION READY. YOU'RE HIRED."
    elif score == 4: verdict = "STRONG. ONE BAD CALL BUT YOU LIVED."
    elif score == 3: verdict = "RESPECTABLE. ROOM TO GROW."
    elif score == 2: verdict = "ROUGH. YOUR ON-CALL HATES YOU."
    else:            verdict = "PLEASE CALL HONEYCOMB IMMEDIATELY."

    display.set_pen(C_WHITE)
    display.text(verdict, OX + 2, OY + 94, wordwrap=CANVAS_W - 4, scale=1)

    display.update()
    gc.collect()


# ── Transition helper ─────────────────────────────────────────────────────────

def _transition():
    """Flash the hex screen for 500 ms, then reset debounce."""
    draw_transition()
    time.sleep_ms(500)
    _stamp()   # reset debounce so held buttons don't bleed into next screen


# ── Main game loop ────────────────────────────────────────────────────────────

def run():
    state     = "TITLE"
    score     = 0
    scene_idx = 0
    intro_idx = 0

    draw_title()

    while True:
        time.sleep_ms(20)

        # ── TITLE ──────────────────────────────────────────────────────────
        if state == "TITLE":
            if any_button():
                score     = 0
                scene_idx = 0
                intro_idx = 0
                state     = "INTRO"
                draw_intro(SCENARIOS[scene_idx], intro_idx)

        # ── INTRO (1 or 2 setup screens per scenario) ──────────────────────
        elif state == "INTRO":
            if any_button():
                intro_idx += 1
                if intro_idx >= len(SCENARIOS[scene_idx]["intro"]):
                    intro_idx = 0
                    state     = "CHOICE"
                    draw_choice(SCENARIOS[scene_idx])
                else:
                    draw_intro(SCENARIOS[scene_idx], intro_idx)

        # ── CHOICE (A = Honeycomb, E = Competitor) ─────────────────────────
        elif state == "CHOICE":
            if honeycomb_pressed():
                score += 1
                state  = "WIN"
                draw_win(SCENARIOS[scene_idx])
            elif competitor_pressed():
                state  = "LOSE"
                draw_lose(SCENARIOS[scene_idx])

        # ── WIN outcome ────────────────────────────────────────────────────
        elif state == "WIN":
            if any_button():
                _transition()
                scene_idx += 1
                if scene_idx >= len(SCENARIOS):
                    state = "FINAL"
                    draw_final(score)
                else:
                    state     = "INTRO"
                    intro_idx = 0
                    draw_intro(SCENARIOS[scene_idx], intro_idx)

        # ── LOSE outcome ───────────────────────────────────────────────────
        elif state == "LOSE":
            if any_button():
                _transition()
                scene_idx += 1
                if scene_idx >= len(SCENARIOS):
                    state = "FINAL"
                    draw_final(score)
                else:
                    state     = "INTRO"
                    intro_idx = 0
                    draw_intro(SCENARIOS[scene_idx], intro_idx)

        # ── FINAL SCORE ────────────────────────────────────────────────────
        elif state == "FINAL":
            if any_button():
                score     = 0
                scene_idx = 0
                intro_idx = 0
                state     = "TITLE"
                draw_title()


run()
