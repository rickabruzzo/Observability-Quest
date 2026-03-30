import sys
import os
import gc
import time

sys.path.insert(0, "/system/apps/observability_quest")
os.chdir("/system/apps/observability_quest")

from badgeware import run

mode(HIRES)

# ── fonts ─────────────────────────────────────────────────────────────────────
large_font = rom_font.ziplock
small_font  = rom_font.nope

# ── preload images ────────────────────────────────────────────────────────────
IMG_TITLE    = image.load("assets/title_screen.png")
IMG_LOGO     = image.load("assets/hc_logo_white.png")  # 192×48 full logo
IMG_LOGOMARK = image.load("assets/hc_logomark.png")  # 48×48 logomark
IMG_S1    = image.load("assets/s1_llm.png")
IMG_S2    = image.load("assets/s2_microservices.png")
IMG_S3    = image.load("assets/s3_ecommerce.png")
IMG_S4    = image.load("assets/s4_spaghetti.png")
IMG_S5    = image.load("assets/s5_payments.png")
SCENE_IMGS = [None, IMG_S1, IMG_S2, IMG_S3, IMG_S4, IMG_S5]
hex_img   = image.load("assets/hex_transition.png")

# ── typewriter state ──────────────────────────────────────────────────────────
_type_chars   = [0]
_type_ticks   = [0]
_type_page    = [0]
_type_done    = [False]
_type_pause   = [0]
_full_text    = [""]
_page_texts   = [[], []]
_type_header  = ["", ""]    # [role, company] — stripped from intro before typewriter

# ── game state ────────────────────────────────────────────────────────────────
class GS:
    TITLE      = 0
    INTRO      = 1
    CHOICE     = 2
    WIN        = 3
    LOSE       = 4
    TRANSITION = 5
    FINAL      = 6

state             = GS.TITLE
score             = 0
scenario_idx      = 0
intro_idx         = 0
transition_start  = 0
scored_this_round = False
_choice_sel       = [0]

# ── scenario data ─────────────────────────────────────────────────────────────
SCENARIOS = [
    {   # 1 — LLM Observability (Intercom / Fin AI)
        "image": "s1_llm",
        "intro": [
            {"text": "LEAD ENGINEER\nCUSTOMER SERVICE PLATFORM\n\nYour team just wired 12 different LLMs into your AI chatbot. It looked great in staging.\n\nNow it is 3am and you have had your fourth outage this week."},
            {"text": "The system is slow and unstable. SLO burn is accelerating. Your on-call rotation is already fried.\n\nYou need to find the root cause fast.\n\nHOW DO YOU INVESTIGATE?"},
        ],
        "choice_a": "HONEYCOMB\nTrace every LLM request",
        "choice_b": "SPLUNK\nGrep 40k lines of JSON",
        "win_text":  "NICE WORK.\n\nWith Honeycomb LLM observability you traced every request across all 12 models in minutes.\n\nYou found a nightly cron job quietly starving threads at peak hours. Fixed before customers noticed. SLO: RECOVERED.",
        "lose_text": "BAD CALL.\n\nYou opened Splunk and started grepping logs at 3am.\n\nTwo hours later you have read 40000 lines of JSON and found nothing. Your customers are tweeting. Your CEO is awake.\n\nCongratulations. The incident is now your personality.",
    },
    {   # 2 — Distributed Tracing (Nubank)
        "image": "s2_microservices",
        "intro": [
            {"text": "CTO\nFINTECH COMPANY\n\nYou just completed a 2-year migration. Your on-prem monolith is gone. You now run 350 cloud microservices.\n\nIt is beautiful. It is also completely opaque."},
            {"text": "Customer transactions are taking a mysterious path through your new architecture. Support tickets are climbing.\n\nYou need to understand the full customer journey.\n\nWHAT IS YOUR STRATEGY?"},
        ],
        "choice_a": "HONEYCOMB\nFollow any user, 350 svcs",
        "choice_b": "NEW RELIC\n350 green dashboards",
        "win_text":  "EXCELLENT.\n\nWith Honeycomb high-cardinality spans you tagged every event with User ID and Trace ID.\n\nYou followed any customer across all 350 services in a single query. Root cause found in 4 minutes. RCA done.",
        "lose_text": "BOLD CHOICE.\n\nYou now have 350 New Relic dashboards. Each one shows a green checkmark.\n\nMeanwhile customer transactions are silently failing between services. Metrics have no context.\n\nDashboards are fine. Customers are not.",
    },
    {   # 3 — Frontend Observability (Fender)
        "image": "s3_ecommerce",
        "intro": [
            {"text": "DIRECTOR OF PLATFORM ENGINEERING\nMUSIC INSTRUMENT BRAND\n\nYour e-commerce site sells guitars. Your learning app teaches people to play them.\n\nBoth are slow for some users. You just do not know which users or why."},
            {"text": "Conversion rates are dropping. Someone mentions Core Web Vitals. Your existing RUM tool shows a single average page load time.\n\nAverage is a lie. You need the outliers.\n\nWHAT DO YOU DO?"},
        ],
        "choice_a": "HONEYCOMB\nFind the 8% with bad loads",
        "choice_b": "KEEP THE RUM TOOL\nAvg load: 2.1s. Looks fine.",
        "win_text":  "GOOD CALL.\n\nWith Honeycomb frontend observability you tagged traces with User ID and browser context.\n\nYou found a specific Chrome version causing 14-second loads for 8% of users hidden inside your averages. Fixed. Conversions up. Guitars sold.",
        "lose_text": "MOMENT OF SILENCE.\n\nYour RUM dashboard shows average page load: 2.1 seconds. Looks fine.\n\nSomewhere 8% of your users are watching a spinner and buying from a competitor.\n\nYour aggregate metrics are a beautiful lie and you will never know it.",
    },
    {   # 4 — Tool Consolidation (Duolingo)
        "image": "s4_spaghetti",
        "intro": [
            {"text": "STAFF SITE RELIABILITY ENGINEER\nLANGUAGE LEARNING PLATFORM\n\nYou run a 99.99 percent reliability initiative. Your service graph looks like a plate of spaghetti.\n\nYou have a log tool, an APM, a metrics system, a tracing tool, and a SIEM."},
            {"text": "When incidents happen engineers spend hours pivoting between 5 platforms trying to stitch together a narrative.\n\nLicensing costs are ballooning. Morale is suffering.\n\nHOW DO YOU FIX THIS?"},
        ],
        "choice_a": "HONEYCOMB\nUnify logs, traces, metrics",
        "choice_b": "ADD A SIXTH TOOL\nCorrelate the other five",
        "win_text":  "GENIUS.\n\nYou sunsetted 3 tools and moved everything into Honeycomb.\n\nLogs, traces, and metrics unified. Engineers stop pivoting between platforms. Tooling costs down 16 percent. Your team sleeps again.",
        "lose_text": "A BOLD VISION.\n\nYou bought a sixth tool to correlate the other five.\n\nIt requires its own oncall rotation, has a 40-page setup guide, and costs more than the five tools combined.\n\nThe spaghetti now has a sixth noodle. Bon appetit.",
    },
    {   # 5 — High-Cardinality Tracing (Moov)
        "image": "s5_payments",
        "intro": [
            {"text": "CTO\nPAYMENTS PLATFORM\n\nYour platform moves money through your app, 3 payment processors, a card issuer, and a bank.\n\nA transaction just failed. A client is on the phone. You have no idea where the money stopped."},
            {"text": "Your platform processes thousands of transactions a minute. Each touches 6 external providers. Risk and product teams also need visibility.\n\nYou need ONE tool to trace a single dollar start to finish.\n\nWHAT DO YOU CHOOSE?"},
        ],
        "choice_a": "HONEYCOMB\nTrace one dollar, 6 hops",
        "choice_b": "GRAFANA\nAggregate metrics dashboard",
        "win_text":  "PERFECT.\n\nWith Honeycomb you trace any individual transaction through all 6 hops in seconds.\n\nEngineering, product, and risk teams all query the same data. Failed transaction found in 90 seconds. Client satisfied. You slept fine.",
        "lose_text": "INTERESTING CHOICE.\n\nYour Grafana dashboard shows transactions per second: normal. Error rate: 0.02 percent.\n\nThat 0.02 percent is your client's wire transfer frozen between providers 3 and 4.\n\nYou will be on this call for four hours. Dashboard stays green the whole time.",
    },
]

VERDICTS = {
    5: "PRODUCTION READY. YOU ARE HIRED.",
    4: "STRONG. ONE BAD CALL BUT YOU LIVED.",
    3: "RESPECTABLE. ROOM TO GROW.",
    2: "ROUGH. YOUR ON-CALL HATES YOU.",
    1: "PLEASE CALL HONEYCOMB IMMEDIATELY.",
    0: "PLEASE CALL HONEYCOMB IMMEDIATELY.",
}

# ── helpers ───────────────────────────────────────────────────────────────────

def any_button():
    return bool(io.pressed)

def honeycomb_btn():
    btn = getattr(io, "BUTTON_A", None)
    return btn is not None and btn in io.pressed

def competitor_btn():
    btn = getattr(io, "BUTTON_C", None)
    return btn is not None and btn in io.pressed

def blink():
    return int(io.ticks / 900) % 2

def draw_text_wrapped(text, x, y, w, h, col):
    """Word-wrap and draw text inside a bounding box. Handles \n as hard breaks."""
    screen.font = rom_font.yesterday
    screen.pen = color.rgb(*col)
    lh = 13
    cy = y
    for paragraph in text.split("\n"):
        if cy + lh > y + h:
            break
        if paragraph == "":
            cy += lh // 2
            continue
        words = paragraph.split()
        line = ""
        for word in words:
            test = line + word + " "
            tw, _ = screen.measure_text(test)
            if tw > w and line:
                screen.text(line.rstrip(), x, cy)
                cy += lh
                line = word + " "
                if cy + lh > y + h:
                    break
            else:
                line = test
        if line and cy + lh <= y + h:
            screen.text(line.rstrip(), x, cy)
            cy += lh

def prompt_blink(msg, y):
    if blink():
        screen.pen = color.rgb(249, 110, 16)
        screen.rectangle(88, 112, 144, 18)
        screen.pen = color.rgb(0, 0, 0)
        screen.rectangle(89, 113, 142, 16)
        screen.pen = color.rgb(20, 20, 30)
        screen.rectangle(90, 114, 140, 14)
        screen.font = small_font
        screen.pen = color.rgb(255, 176, 0)
        tw, _ = screen.measure_text("PRESS ANY BUTTON")
        screen.text("PRESS ANY BUTTON", 160 - tw // 2, 117)

def center_text_large(text, y, col=(255, 255, 85)):
    screen.font = large_font
    screen.pen = color.rgb(*col)
    tw, _ = screen.measure_text(text)
    screen.text(text, 160 - tw // 2, y)

def draw_logo(cx, cy):
    # Full horizontal logo, 192×48 — used on title screen
    screen.blit(IMG_LOGO, vec2(cx - 96, cy - 24))

def draw_logomark(cx, cy):
    # 48×48 logomark — used in-app after title
    screen.blit(IMG_LOGOMARK, vec2(cx - 24, cy - 24))

def start_typewriter(text):
    _type_header[0] = ""
    _type_header[1] = ""
    _full_text[0] = text
    lines_raw = text.split("\n")

    # Extract header: first two non-empty lines followed by a blank line
    if len(lines_raw) >= 3 and lines_raw[0] and lines_raw[1] and lines_raw[2] == "":
        _type_header[0] = lines_raw[0]
        _type_header[1] = lines_raw[1]
        text = "\n".join(lines_raw[3:]).strip()

    # Word-wrap using pixel measurement
    MAX_PX = 286
    screen.font = rom_font.yesterday
    lines = []
    for para in text.split("\n"):
        if para == "":
            lines.append("")
            continue
        words = para.split()
        line = ""
        for word in words:
            test = (line + " " + word).strip() if line else word
            tw, _ = screen.measure_text(test)
            if tw > MAX_PX and line:
                lines.append(line)
                line = word
            else:
                line = test
        if line:
            lines.append(line)

    # Page capacity: 3 lines with header, 5 without
    max_p0 = 3 if _type_header[0] else 5

    # ── Pack lines into pages ─────────────────────────────────────────────────
    # Lines flow continuously; a new page only starts when the current buffer
    # is full. The CTA (ALL CAPS, ends with ?) is always flushed to its own
    # final page unconditionally, regardless of remaining capacity.
    SENTENCE_END = ('.', '!', '?', '"', "'")
    pages   = []
    buf     = []
    cap     = max_p0

    for ln in lines:
        # Detect CTA: non-empty, ALL CAPS (ignoring spaces/punctuation), ends with ?
        is_cta = ln and ln.rstrip().endswith("?") and ln == ln.upper()

        if is_cta:
            # Flush current buffer as its own page (even if partially filled)
            if buf:
                pages.append(buf)
            # CTA gets its own page
            pages.append([ln])
            buf = []
        else:
            if len(buf) >= cap:
                pages.append(buf)
                buf = []
            buf.append(ln)

    # Flush any remaining lines
    if buf:
        pages.append(buf)

    # Store into the two-slot _page_texts structure.
    # Pages beyond index 1 are appended onto page 1 for now (edge case safety).
    _page_texts[0] = pages[0] if len(pages) > 0 else []
    if len(pages) > 1:
        combined = []
        for pg in pages[1:]:
            combined.extend(pg)
        _page_texts[1] = combined
    else:
        _page_texts[1] = []

    # Ellipsis: only when the page-0 break is mid-sentence
    if _page_texts[1]:
        last_p0 = ""
        for i in range(len(_page_texts[0]) - 1, -1, -1):
            if _page_texts[0][i]:
                last_p0 = _page_texts[0][i]
                break
        first_p1 = ""
        for ln in _page_texts[1]:
            if ln:
                first_p1 = ln
                break
        is_mid_sentence = (
            last_p0 and
            not last_p0.rstrip().endswith(SENTENCE_END) and
            first_p1 and
            first_p1[0].islower()
        )
        if is_mid_sentence:
            for i in range(len(_page_texts[0]) - 1, -1, -1):
                if _page_texts[0][i]:
                    _page_texts[0][i] = _page_texts[0][i] + "..."
                    break
            for i in range(len(_page_texts[1])):
                if _page_texts[1][i]:
                    _page_texts[1][i] = "..." + _page_texts[1][i]
                    break

    _type_chars[0] = 0
    _type_ticks[0] = time.ticks_ms()
    _type_page[0]  = 0
    _type_done[0]  = False
    _type_pause[0] = 0

def _draw_type_box():
    screen.pen = color.rgb(249, 110, 16)
    screen.rectangle(8, 148, 304, 78)
    screen.pen = color.rgb(0, 0, 0)
    screen.rectangle(10, 150, 300, 74)
    screen.pen = color.rgb(8, 12, 20)
    screen.rectangle(11, 151, 298, 72)
    if _type_header[0]:
        screen.font = small_font
        screen.pen = color.rgb(255, 176, 0)
        screen.text(_type_header[0], 14, 154)
        screen.pen = color.rgb(2, 152, 236)
        screen.text(_type_header[1], 14, 163)

def _render_type_lines(page_lines, char_limit):
    screen.font = rom_font.yesterday
    screen.pen = color.rgb(220, 240, 255)
    y_pos = 177 if _type_header[0] else 155
    chars_left = char_limit
    for ln in page_lines:
        if ln == "":
            y_pos += 6
            continue
        if chars_left <= 0:
            break
        screen.text(ln[:chars_left], 14, y_pos)
        chars_left -= len(ln)
        y_pos += 13

# ── update (called every frame by badgeware) ──────────────────────────────────

def update():
    global state, score, scenario_idx, intro_idx
    global transition_start, scored_this_round

    # ── TITLE ─────────────────────────────────────────────────────────────────
    if state == GS.TITLE:
        screen.blit(IMG_TITLE, vec2(0, 0))
        screen.pen = color.rgb(37, 48, 62)
        screen.rectangle(0, 214, 320, 26)
        draw_logo(160, 38)
        if blink():
            screen.font = small_font
            screen.pen = color.rgb(100, 186, 0)
            tw, _ = screen.measure_text("[ ANY BUTTON TO START ]")
            screen.text("[ ANY BUTTON TO START ]", 160 - tw // 2, 220)
        if any_button():
            score        = 0
            scenario_idx = 0
            intro_idx    = 0
            start_typewriter(SCENARIOS[0]["intro"][0]["text"])
            state        = GS.INTRO
            gc.collect()

    # ── INTRO ─────────────────────────────────────────────────────────────────
    elif state == GS.INTRO:
        sc = SCENARIOS[scenario_idx]
        screen.blit(SCENE_IMGS[scenario_idx + 1], vec2(0, 0))
        screen.pen = color.rgb(37, 48, 62)
        screen.rectangle(0, 214, 320, 26)

        _draw_type_box()
        now = time.ticks_ms()
        current_page = _page_texts[_type_page[0]]

        if not _type_done[0]:
            if time.ticks_diff(now, _type_ticks[0]) > 30:
                _type_chars[0] += 1
                _type_ticks[0] = now
            _render_type_lines(current_page, _type_chars[0])
            total_chars = sum(len(l) for l in current_page if l)
            if _type_chars[0] >= total_chars:
                _type_pause[0] = now
                _type_done[0]  = True
        else:
            _render_type_lines(current_page, 999999)
            if time.ticks_diff(now, _type_pause[0]) >= 2500:
                if _type_page[0] == 0 and _page_texts[1]:
                    _type_page[0]  = 1
                    _type_chars[0] = 0
                    _type_ticks[0] = now
                    _type_done[0]  = False
                    _type_header[0] = ""
                    _type_header[1] = ""
                else:
                    intro_idx += 1
                    if intro_idx >= len(sc["intro"]):
                        intro_idx = 0
                        state = GS.CHOICE
                    else:
                        start_typewriter(sc["intro"][intro_idx]["text"])
                    gc.collect()

    # ── CHOICE ────────────────────────────────────────────────────────────────
    elif state == GS.CHOICE:
        sc = SCENARIOS[scenario_idx]
        screen.blit(SCENE_IMGS[scenario_idx + 1], vec2(0, 0))
        screen.pen = color.rgb(37, 48, 62)
        screen.rectangle(0, 214, 320, 26)

        # Menu box — dark background with Cobalt border
        screen.pen = color.rgb(2, 120, 205)
        screen.rectangle(8, 148, 304, 66)
        screen.pen = color.rgb(0, 0, 0)
        screen.rectangle(10, 150, 300, 62)
        screen.pen = color.rgb(15, 20, 35)
        screen.rectangle(11, 151, 298, 60)

        options = [sc["choice_a"], sc["choice_b"]]
        option_y = [157, 182]

        for i, opt in enumerate(options):
            lines = opt.split("\n")[:2]
            if i == _choice_sel[0]:
                # Highlighted — Honey yellow with cursor arrow
                screen.font = rom_font.yesterday
                screen.pen = color.rgb(255, 176, 0)
                screen.text(">", 14, option_y[i])
                for j, line in enumerate(lines):
                    screen.text(line, 26, option_y[i] + j * 11)
            else:
                # Unselected — dim gray
                screen.font = rom_font.yesterday
                screen.pen = color.rgb(130, 130, 130)
                for j, line in enumerate(lines):
                    screen.text(line, 26, option_y[i] + j * 11)

        # Scenario counter and hint
        screen.font = small_font
        screen.pen = color.rgb(100, 100, 100)
        screen.text(f"{scenario_idx + 1}/5", 2, 220)
        screen.pen = color.rgb(80, 80, 80)
        tw, _ = screen.measure_text("UP/DN MOVE  B SELECT")
        screen.text("UP/DN MOVE  B SELECT", 160 - tw // 2, 228)

        # Input — UP/DOWN to move cursor, B to confirm
        up_btn = getattr(io, "BUTTON_UP",   None)
        dn_btn = getattr(io, "BUTTON_DOWN", None)
        b_btn  = getattr(io, "BUTTON_B",    None)

        if up_btn is not None and up_btn in io.pressed:
            _choice_sel[0] = 0
        elif dn_btn is not None and dn_btn in io.pressed:
            _choice_sel[0] = 1

        if b_btn is not None and b_btn in io.pressed:
            if _choice_sel[0] == 0:
                scored_this_round = False
                state = GS.WIN
                start_typewriter(SCENARIOS[scenario_idx]["win_text"])
                gc.collect()
            else:
                state = GS.LOSE
                start_typewriter(SCENARIOS[scenario_idx]["lose_text"])
                gc.collect()
            _choice_sel[0] = 0

    # ── WIN ───────────────────────────────────────────────────────────────────
    elif state == GS.WIN:
        if not scored_this_round:
            score += 1
            scored_this_round = True
        screen.blit(SCENE_IMGS[scenario_idx + 1], vec2(0, 0))
        screen.pen = color.rgb(37, 48, 62)
        screen.rectangle(0, 214, 320, 26)
        _draw_type_box()
        now = time.ticks_ms()
        current_page = _page_texts[_type_page[0]]
        if not _type_done[0]:
            if time.ticks_diff(now, _type_ticks[0]) > 30:
                _type_chars[0] += 1
                _type_ticks[0] = now
            _render_type_lines(current_page, _type_chars[0])
            total_chars = sum(len(l) for l in current_page if l)
            if _type_chars[0] >= total_chars:
                _type_pause[0] = now
                _type_done[0] = True
        else:
            _render_type_lines(current_page, 999999)
            if _type_page[0] == 0 and _page_texts[1]:
                # Auto-advance to page 2 after pause — no button needed
                if time.ticks_diff(now, _type_pause[0]) >= 2500:
                    _type_page[0] = 1
                    _type_chars[0] = 0
                    _type_ticks[0] = now
                    _type_done[0] = False
                    _type_header[0] = ""
                    _type_header[1] = ""
            else:
                # All pages done — now show prompt and wait for button
                prompt_blink("PRESS ANY BUTTON", 117)
                if any_button():
                    state = GS.TRANSITION
                    transition_start = io.ticks
                    gc.collect()

    # ── LOSE ──────────────────────────────────────────────────────────────────
    elif state == GS.LOSE:
        screen.blit(SCENE_IMGS[scenario_idx + 1], vec2(0, 0))
        screen.pen = color.rgb(37, 48, 62)
        screen.rectangle(0, 214, 320, 26)
        _draw_type_box()
        now = time.ticks_ms()
        current_page = _page_texts[_type_page[0]]
        if not _type_done[0]:
            if time.ticks_diff(now, _type_ticks[0]) > 30:
                _type_chars[0] += 1
                _type_ticks[0] = now
            _render_type_lines(current_page, _type_chars[0])
            total_chars = sum(len(l) for l in current_page if l)
            if _type_chars[0] >= total_chars:
                _type_pause[0] = now
                _type_done[0] = True
        else:
            _render_type_lines(current_page, 999999)
            if _type_page[0] == 0 and _page_texts[1]:
                # Auto-advance to page 2 after pause — no button needed
                if time.ticks_diff(now, _type_pause[0]) >= 2500:
                    _type_page[0] = 1
                    _type_chars[0] = 0
                    _type_ticks[0] = now
                    _type_done[0] = False
                    _type_header[0] = ""
                    _type_header[1] = ""
            else:
                # All pages done — now show prompt and wait for button
                prompt_blink("PRESS ANY BUTTON", 117)
                if any_button():
                    state = GS.TRANSITION
                    transition_start = io.ticks
                    gc.collect()

    # ── TRANSITION ────────────────────────────────────────────────────────────
    elif state == GS.TRANSITION:
        screen.blit(hex_img, vec2(0, 0))
        if io.ticks - transition_start > 600:
            scenario_idx += 1
            scored_this_round = False
            if scenario_idx >= len(SCENARIOS):
                state = GS.FINAL
            else:
                intro_idx = 0
                _type_header[0] = ""
                _type_header[1] = ""
                start_typewriter(SCENARIOS[scenario_idx]["intro"][0]["text"])
                state = GS.INTRO
            gc.collect()

    # ── FINAL SCORE ───────────────────────────────────────────────────────────
    elif state == GS.FINAL:
        screen.blit(IMG_TITLE, vec2(0, 0))
        screen.pen = color.rgb(37, 48, 62)
        screen.rectangle(0, 214, 320, 26)
        draw_logo(160, 38)

        screen.font = large_font
        screen.pen = color.rgb(255, 176, 0)
        score_str = f"{score} / 5"
        tw, _ = screen.measure_text(score_str)
        screen.text(score_str, 160 - tw // 2, 170)

        FINAL_VERDICTS = {
            5: "YOU ARE PRODUCTION READY.",
            4: "STRONG. ONE BAD CALL.",
            3: "RESPECTABLE.",
            2: "YOUR ON-CALL HATES YOU.",
            1: "CALL HONEYCOMB NOW.",
            0: "CALL HONEYCOMB NOW.",
        }
        screen.font = small_font
        screen.pen = color.rgb(2, 152, 236)
        verdict = FINAL_VERDICTS.get(score, "CALL HONEYCOMB NOW.")
        tw, _ = screen.measure_text(verdict)
        screen.text(verdict, 160 - tw // 2, 190)

        if blink():
            screen.font = small_font
            screen.pen = color.rgb(100, 186, 0)
            tw, _ = screen.measure_text("[ PLAY AGAIN? ]")
            screen.text("[ PLAY AGAIN? ]", 160 - tw // 2, 220)

        if any_button():
            state        = GS.TITLE
            score        = 0
            scenario_idx = 0
            intro_idx    = 0
            gc.collect()


run(update)
