# Video fixes checklist (read before building any new Blender product ad)

Every item below was a real problem in the windshield-cover ad (`windshield_ad/`) and how it was fixed.
Apply all of them from the start on later videos so they never need fixing again.

## Characters and hands
1. **No floating or stretchy arms.** Never use a lone arm/sleeve that stretches to reach (Stretch-To). Build a
   whole person: torso, head, hat, eyes with pupils, two arms, two legs, boots.
2. **Fixed limb lengths.** Arms and legs are two rigid bones (upper + lower) solved with two-bone IK. If the
   hand target is further than 90–97% of the arm length, **move/lean the body, not the arm** (`solve_lean`).
3. **Stand the person where a real person would stand** (beside the driver door, not in front of the bumper),
   and far enough away that the hand is never right next to the shoulder (that folds the elbow over the head).
4. **Strokes go away from the body.** Scraping rows start near the person and push outward, one row at a time.
5. **Free hand hangs relaxed** unless it has a clear job. A hand "bracing" on the roof bent behind the head.
6. **Props only exist while used.** Hide the scraper outside the scraping shots (it was still in the hand
   while peeling the cover).
7. **Feet stay planted**; when the person must travel, step one foot at a time.
8a. **Cap the torso lean (about 27°)** so the head never dips over or into the car. For a far reach, shift the
    hips toward the car with the feet planted, then lean, then shorten the stroke; never fold the body over.
8. Log every frame where IK had to clamp (`LIMB CLAMPS:` in the build output) and look at those frames.

## Snow / frost / ice look
9. **Morning scraping shots = soft, even layer of white snow** on the glass (not cracked "ice tiles").
10. **Overnight shot = snowflake ice crystals growing** on clear glass, edges first (texture from
    `scripts/make_flakes.py`: R = crystal shape, G = growth order). Few big crystals read better than many small.
11. **Cleared glass must be opaque-dark** so the frost underneath does not show through the scraped strip.
12. Snow on the cover uses the same soft snow look, never a cracked/voronoi pattern.

## Camera and framing (TikTok 9:16)
13. Car fills the frame width; camera about 6–7 m back for wides, aimed low (z≈0.25) so nothing looks far away.
14. Whole person in frame on wide shots; face toward camera on the hook shot.
15. Captions sit below the subject (y≈1300 of 1920) and inside TikTok's safe zone; nothing important in the
    top 130 px, bottom 330 px or right 140 px.
16. Insets (listing photo crops) never overlap the "TRY THIS" tag or the captions. Use cut-out parts of the
    listing photos that match what is being shown, never the whole image.

## Product logic
17. Cover goes **over** the wipers (hide wipers while the cover is on).
18. Door flaps are tucked inside closed doors (hide flaps when doors are shut); doors hinge outward.
19. Nothing coplanar (z-fighting): offset every overlay surface by a few mm.

## Sound
20. **Minimal SFX**: only sounds tied to a visible action (snow scrape, magnets, door, cover pull, product card).
    No whoosh on every cut, no clock ticks, shimmer, crackle, chirps, engine idle or drive-off.
21. **Nothing harsh**: scrapes are band-limited (nothing above ~3.5–5 kHz), soft-limited, and quiet.
    Give the user a few options to pick from before mixing (`audio/snow_scrape_options/`, `audio/scrape_options/`).
22. Always export a **voice + music only** track (`audio/voice_music_only.wav`) so SFX can be added in an editor.
23. Final loudness about −14 LUFS, true peak under −1 dBTP.

## Rendering on a weak CPU (no GPU)
24. Re-render **only the shots that changed**; keep frames as PNGs and use `skip` so a stopped job resumes.
25. Background jobs stop after 2 hours: run one background job, then finish in ~10-minute chunks.
26. Check looks with half-resolution test stills (about 4 s each) before any full render.
27. Faster options when quality allows: render at 75% and upscale, animate on twos (render every 2nd frame and
    hold it), lower samples with denoise on, fewer lights; Workbench renderer for drafts (~1.5 s/frame).
28. Full quality here is about 15–20 s per frame on 4 CPU cores (a 27 s video ≈ 3–3.5 hours). Quote that honestly.

## Process
29. View a contact sheet of every shot before delivering; run ffprobe, loudness and dark-frame checks.
30. When the user sends a reference frame, match it (the snow layer and snowflake crystals came from the
    reference video).

## From now on: 2D only
31. All new videos are **2D** (Pillow/cairo frames + ffmpeg), about 20–40× faster than the 3D Cycles render.
    The full brief that every new video chat receives is `VIDEO_BRIEF_2D_TEMPLATE.md`.
