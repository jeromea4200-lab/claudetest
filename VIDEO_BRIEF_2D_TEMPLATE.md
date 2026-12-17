# 2D TikTok promo video — master brief

Every new video chat gets this whole file plus a per-video section (reference, product, script, shots).
Rules here come from real problems in `windshield_ad/` (see `VIDEO_FIXES_CHECKLIST.md`).

## Non-negotiable output
- **1080×1920, 30 fps, H.264 (crf 16–18, yuv420p, +faststart) + AAC 48 kHz 192k**, full-screen 9:16.
  The artwork is drawn at 1080×1920 to fill the frame edge to edge: no letterboxing, no visible crop or zoom,
  and no subject so small it looks far away.
- **Length:** match the reference video's length; if there is no reference, keep it under 30 s.
- **Hook within the first 0.3 s (frames 0–9):** frame 0 already shows the problem in motion with the first
  caption word on screen. No fade-in, logo, title card or empty frame. A slight punch-in zoom (1.08→1.0 over
  8 frames) is fine.
- **Loudness** about −14 LUFS integrated, true peak under −1 dBTP.

## Default tone: informed, not sold to
- Unless the user asks for a hard-sell ad, videos read as **honest, useful explainers**: lead with the problem
  and how things work, use **at least two comparisons** (e.g. the usual workaround vs the product, when it is
  worth it vs when it is not), and keep product specs light (at most two small on-screen fact chips).
- Say honestly when the product is NOT needed; it builds trust. No price, brand name, "buy now", discounts,
  ratings, hype words or exclamation marks. The only nudge is a soft last line such as "There's one linked on
  this video."

## Keep frames simple
- **One idea per frame.** No split screens or tile grids; show comparisons one after another, full frame.
- Special looks (thermal camera, X-ray, glow overlays) are used for one short moment at most, usually the
  hook; the rest of the video stays in normal flat colours.
- At most one label or chip on screen at a time besides the tag and captions.

## 2D production method (fast on a weak CPU, no GPU)
- Draw every frame in Python (Pillow; pycairo or skia-python allowed for anti-aliased vectors), then encode
  with ffmpeg. **No Blender, no 3D.** Target under 1 s per frame; compose frames in 4 parallel processes.
- Style: clean flat vector illustration like the reference (flat shapes, soft single-tone shadows, rounded
  corners, limited palette, 2–4 px outlines where the reference uses them). Draw at 2× and downsample with
  LANCZOS for smooth edges.
- Motion: ease-in/ease-out on everything (no linear moves except constant drift); camera moves are pans and
  zooms on the artwork; small idle motion so nothing is frozen for more than about 1 s.
- **Characters:** whole body (head, eyes with pupils, torso, two arms, two legs, feet). Limbs are fixed-length
  two-segment pieces; never stretch an arm to reach something. Move or step the body instead. Free hands hang
  relaxed. Keep the head and body outside objects they work on (no head dipping into a car, table or wall).
  Props are visible only while they are used.
- Build in this order: script → voice → timing JSON → layout constants → one test frame per shot (half size,
  viewed as a contact sheet) → full render → encode → QA. Re-render only shots that change.

## Reusable drawing library (mandatory)
- **Every drawing is saved for reuse** in `assets_2d/` (rules in `assets_2d/README.md`). Start by reading
  `assets_2d/CATALOG.md` and `catalog.png`, reuse what exists, and write anything new (characters, poses,
  clothing, products, props, scenes, effects, UI pieces) as a parameterised asset there before using it in
  the video. Before delivery, update `CATALOG.md`, regenerate `catalog.png`, and commit and push.
- We draw our own house character (no outside character packs). It is the simple flat geometric figure
  first made for the heated jacket video: a round head with a beanie and scarf, a rounded body, and fixed-length
  two-segment limbs.

## Characters and showing the product
- **Character base: our own house character** from `assets_2d/characters/`, built from separate parts so
  clothing and products can be swapped on and props held. Keep one recurring character per video, with eyes
  with pupils and a small mouth so reactions read.
- **Wearing the product** (jackets, hats, shoes, bags, glasses): replace that clothing part with the product
  **redrawn in the same flat style** from the listing photos, matching the silhouette, colour and the 2–3 details
  people recognise (e.g. quilting, hood, zip, logo button). Never paste a photo onto a drawn body.
- **Holding the product:** draw it as a flat prop at realistic scale (a phone is about one hand long). Layer
  it between the palm and the fingers so the hand visibly grips it, and attach it to the hand so it moves with
  the hand every frame (no floating or sliding).
- **Using the product:** pose the arms with fixed-length two-segment limbs to reach it; move the body or step
  closer instead of stretching. Show the real action (pressing, zipping, putting on, plugging in) in 2–3
  clear poses with easing.
- **Recognition check:** in the test contact sheet, place the drawn product next to the listing photo. Anyone
  should see it is the same item. Show the real product as a cropped listing-photo card at least once.
- Keep the product near the centre third, large enough to read on a phone, never hidden behind the captions,
  the tag or the character's own arm.

## Captions
- Copy the reference captions **word for word** when the user asks for 1:1; otherwise caption the voiceover
  exactly.
- Font: Poppins ExtraBold (`windshield_ad/assets/fonts/`), about 80–88 px, white with a 6–8 px dark outline
  and a soft drop shadow; the **active word in yellow (255,212,31)**. 2–4 words per chunk, one line, at most
  about 900 px wide (shrink the font size to fit rather than wrap).
- Timing comes from the real audio: each word lights up within ±2 frames of being spoken; a chunk appears on
  its first word and leaves on the next chunk (no gaps longer than 0.3 s, no overlap between chunks).
- Position: centre x = 540; one fixed baseline for the whole video, normally y ≈ 1300 (the lower-middle
  third), and always below the main subject and above the TikTok UI.

## Layout, alignment and spacing
- **TikTok safe zone:** nothing important in the top 130 px, the bottom 330 px or the right 140 px (TikTok's
  buttons sit there). Left margin is at least 54 px.
- Use one spacing scale (8, 16, 24, 32, 48, 64 px). Pills and labels: equal padding on all sides; text
  vertically centred on the visual centre of the letters, not the font box.
- Tag (e.g. "TRY THIS") at a fixed spot for the whole video, e.g. top-left (54,150).
- Labels: rounded white pill, dark text, with a leader line that ends exactly on the thing it names.
- Product photo inserts: **crop the relevant part of the listing photo** (never paste whole listing images);
  white rounded card with a soft shadow; never covering the tag, the captions or the subject being shown.
- **Before the full render, run an automatic overlap check** for every frame: the caption, tag, labels and
  inserts must not overlap each other or leave the safe zone, and no element may be cut off at the frame
  edge unless it is meant to slide in from off screen. Print the failures and fix them.

## Voice and sound
- Voice **29E** (Kokoro ONNX): `am_onyx` ×0.45 + `am_adam` ×0.40 + `am_fenrir` ×0.15 style vectors,
  speed 1.16, lang en-us. Setup: `pip install kokoro-onnx soundfile`, then download
  `https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx` and
  `.../voices-v1.0.bin`. Generate sentence by sentence, trim silence, and record per-word times
  (`windshield_ad/scripts/narration.py` is the working example).
- Music: soft, low bed ducked under the voice (sidechain about −6 dB), faded out at the end.
- **SFX: minimum.** Only sounds tied to a visible action (for example one snap, click or pop). No whoosh on
  every cut, no ticking, shimmer, chirps or risers. Low-pass everything at 5 kHz or below, nothing harsh.
  If a key sound (like a scrape) matters, make 6–8 soft options and send them so the user can pick.
- Also export `voice_music_only.wav` (no SFX) so the user can add their own sounds.

## QA before delivery (report the results)
1. `ffprobe`: 1080×1920, 30 fps, expected frame count and duration, AAC audio.
2. Loudness with ffmpeg `ebur128`: about −14 LUFS, peak under −1 dB.
3. Frame 0 and frame 9 checked: the hook is visible and the first caption is on screen.
4. Contact sheet of every shot (2–3 frames each) viewed; the overlap checker passes with 0 failures.
5. No black or empty frames; captions match the script word for word.
6. Send the MP4 with SendUserFile, plus the contact sheet.

## Repo and delivery
- Work in a new folder `<product_slug>_ad/` (scripts/, assets/, audio/, the MP4, README with a shot table).
  Keep reusable code in shared helpers when it is clearly useful.
- Commit and push to the session's branch; no pull request unless asked. Large intermediate frames stay in
  the scratchpad, not the repo.
- Start every reply by restating the user's message as a clear professional prompt (user preference).
- Work with no questions once the brief is given; make sensible choices and list them at the end.

## Messenger workflow (how each new video chat is started)
- The user sends a reference video and/or idea in the main chat. The main chat copies the reference video,
  listing photos and any screenshots into `references/<product_slug>/` on branch `claude/jolly-mayer-2yj06d`
  and pushes them, so the new chat can open them (new chats cannot see uploads from another chat).
- The main chat studies the reference first (frame-by-frame contact sheets, caption text and timing,
  shot list, length) and writes those facts into the per-video section, so the new chat gets precise
  numbers rather than a vague description.
- Each new chat is started with **model `opus` (Claude Opus 5.5) at effort `high`**, checked out at branch
  `claude/jolly-mayer-2yj06d`, titled `<Product> 2D TikTok ad`, with this whole file plus the per-video
  section as its first message.
