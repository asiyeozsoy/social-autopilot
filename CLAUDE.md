
## Asiye's standing rules (content)
- Never add music to videos (no generated lo-fi/piano, no Instagram library tracks). Export videos silent; Asiye picks trending audio herself in the app.
- TinyNotes: no reels at all. Make image or carousel (swipe) posts only; Asiye adds trending music to posts herself. Never turn posts into reels.
- Every video carries the brand logo (TinyNotes / Factyeap).
- Quality bar: only content that is genuinely funny or moving, very shareable, with a strong hook in the first second. Never reuse the same scenario (e.g. parents bickering / thermostat / "5-minute fix"); fewer, better posts over filler.
- Keep all text and the logo inside the safe area (at least 120 px from the left/right edges, clear of the top bar and bottom caption area).
- Text layout: centre all text horizontally AND keep it in the middle band of the frame (never hugging the top, bottom or side edges), illustration/animation in the centre. Safe area on every post, video and carousel, no exceptions — check before publishing.
- Hook first on every piece of content. Text in videos must change fast (about 1–1.5 s per line: readable but quick); slow text transitions lose people.
- Reels/videos: Asiye can only add trending music at upload time, so videos are not auto-published as reels unless she says so; carousels (where she adds music after publishing) are the default. Cheap motion = "flipbook" carousels: the same scene across slides with a small change each slide.
- Never delete published content (especially the animated two-bunny "duo" videos) unless she names the exact posts.
- Credits: NEVER generate still images (flipbook frames, carousel art, start frames, fixes, outpaints) with Higgsfield credits — not even when she says "make it in Higgsfield" (that means the animation). Stills are made free in Google Flow (Nano Banana) or ChatGPT image generation through her browser (computer link). Higgsfield credits are for video only.
- Text must never cover the character: on every slide the text block ends above the subject's head (auto-detected), especially on the last, punchline slide.
- Factyeap: drop the dad archetype (stingy/grumpy dad, thermostat, "rest my eyes", no-instructions dad) — it was overused. Build viral, strong-hook ideas around the cub, mom, the whole family or interactive formats ("which bear are you", tag-your-family).
- Video text cards are measured before rendering (tools/design/reel_text.py `check_cards`, refuses to render otherwise): max 3 words, ONE line at full font size (170 px TinyNotes / 124 px Factyeap), no sub-lines, on screen >= 1.3 s (+0.45 s per word). A 5 s video carries 3 cards at most. Shortening text on existing clips is a free local re-render — never regenerate videos for it.
- Short videos (~5 s): ONE stacked text card for the whole clip (tools/design/one_card.py), visible from frame 0 with the hook word first ("HEY!"). Never split one message over several quick cards. Verify on rendered stills that the text never shrinks, never touches the logo and never covers the head; if the character fills the top, move the card below the face (and if the head moves, switch position by a hard cut).
