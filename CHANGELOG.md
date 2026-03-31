# Changelog

## v1.1.0 — 2026-03-30

- Replaced fixed line-count paginator with pixel-based paginator (tracks actual y_cursor against BOX_BOTTOM=234)
- Page capacity now accounts for header presence: 176px start with header (3 lines), 154px without (5 lines)
- CTA detection (ALL CAPS + ends with ?) guarantees isolation on its own final page
- Multi-page storage expanded from fixed two-slot list to dynamic list; page advance is generic (next_page < len(_page_texts)) across INTRO, WIN, and LOSE states
- WIN and LOSE outcome pages auto-advance through pages on 2500ms timer; PRESS ANY BUTTON prompt only appears after final page
- Intro[0] header texts compacted (removed mid-body \\n\\n breaks) to fit 3-line header page constraint without clipping
- Text box height increased by 13px (91/87/85px rectangles)
- Status bar hint updated to "A: HONEYCOMB  C: RIVAL" at y=224
- Badge path corrected to /system/apps/observability_quest
- Icon regenerated with </> + magnifying glass design

## v1.0.0 — 2026-03-30

- Initial release
- Five-scenario CYOA structure based on real Honeycomb customer case studies
- Sierra On-Line EGA-style scene backgrounds per scenario
- Typewriter text system with ellipsis on mid-sentence page breaks
- CTA always isolated on its own final page
- Continuous line flow — pages fill to capacity before breaking
- Honeycomb logomark drawn in code as asymmetric four-hex cluster
- Choice screen with A = Honeycomb / C = competitor button mapping
- Win and lose outcome screens per scenario
- Final score screen
- 320×214px PNG scene backgrounds via Adobe Firefly
