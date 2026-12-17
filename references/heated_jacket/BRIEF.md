# Per-video brief v3: heated jacket (2D TikTok video), "are heated jackets worth it?"

This replaces v1 (`BRIEF_v1.md`, too promotional and spec-heavy) and v2 (too much thermal, split screens).

## Goal and tone
An **honest, informative 2D explainer** that answers "do heated jackets actually make sense?" The viewer
should feel **informed**, as if a knowledgeable friend explained it, and come away thinking "for me, that
might be worth it". It must **not** feel like a product pitch.
- Lead with **how staying warm works** and **comparisons**; the jacket's specs are background detail, never
  the focus. No spec is spoken except "thin pads" and "back and core".
- Be honest about **when it is NOT worth it** (it builds trust): if you are always moving, a good coat is
  enough.
- No price, no brand name, no "buy now", no discount, no star ratings, no "game changer" hype words, no
  exclamation marks in the captions.
- The only nudge is the soft last line "There's one linked on this video."
- Tag: **"GOOD TO KNOW"** (black pill, white Poppins Bold 34 px) at top-left (54,150) for the whole video.

## Product facts (from the listing; use only these, invent nothing)
Snullo heated coat, listing https://www.tiktok.com/t/ZP9aBUVD3LNPo-DBGIc/ ; photos in
`references/heated_jacket/listing/00.png … 07.png`. A black quilted hooded puffer; 9 carbon-fiber heating
pads (collar, upper/middle/lower back, two front pockets); 3 heat levels (95 / 113 / 131 °F) set with the
chest logo button; battery included, up to 4.4 h on low; it sits in an inside pocket; waterproof shell;
machine washable once the battery is out. **Only two facts appear on screen, as small quiet chips in shot 4:
"3 HEAT LEVELS" and "UP TO 4 HRS".** Nothing else from the spec list is shown or said.

## Length and hook
- Target **about 25 s, hard maximum 29.5 s** (narration + 0.6 s tail). If it runs over 29 s, raise the
  speed to 1.20 instead of cutting words.
- **Hook (frames 0–9):** frame 0 is a **thermal-camera view** of a person in an ordinary winter coat at a
  snowy bus stop; the coat is already cooling to blue/purple, with heat wisps rising off the shoulders and
  head. The first caption chunk "Your winter coat" is on screen from frame 0. A punch-in zoom of 1.08 → 1.0
  over 8 frames.

## Script (voice 29E; captions word for word, chunks as listed)
| # | Spoken line | Caption chunks |
|---|---|---|
| 1 | Your winter coat doesn't actually make any heat. | Your winter coat · doesn't actually · make any heat |
| 2 | It only traps the heat you make, so you're fine walking, but freezing at a bus stop. | It only traps · the heat you make · so you're fine walking · but freezing · at a bus stop |
| 3 | So people pile on layers, or use hand warmers that heat one spot. | So people · pile on layers · or use hand warmers · that heat one spot |
| 4 | Heated jackets work differently: thin pads warm your back and core, no extra layers. | Heated jackets · work differently · thin pads warm · your back and core · no extra layers |
| 5 | Are they worth it? | Are they worth it? |
| 6 | If you're always moving, a good coat is enough. | If you're always moving · a good coat · is enough |
| 7 | But if you stand still in the cold, at games, commutes or outdoor work, they make a real difference. | But if you stand still · in the cold · at games · commutes · or outdoor work · they make · a real difference |
| 8 | There's one linked on this video. | There's one linked · on this video |
Pauses after each sentence: 0.12 s; 0.3 s after sentence 5 (let the question land); 0.6 s after the last.

## v3 changes (user feedback on the v2 video: "too much thermal, I don't like the split screens, too much going on")
- **Thermal-camera look: only in the hook (shot 1).** Every other shot is in normal flat colours. Show cold
  and warm with simple everyday cues instead: shivering, hunched shoulders, breath puffs, a little frost
  on the shoulders and hat for cold; relaxed posture, a soft orange glow at the jacket's pads for warm.
- **No split screens and no tile grids anywhere.** One idea per frame, full width. Comparisons are told one
  after another (cut or a smooth camera move), not side by side.
- **Calmer frames:** at most one label or chip on screen at a time (besides the tag and captions), and drop
  the temperature chip after the hook.

## Shots (each shot starts at its sentence's start in timing.json)
Palette: night-blue sky #1b2a4a, snow #eef3fa, jacket black #1d1f24 with quilting #2b2e35, heat orange
#ff7a1a → glow #ffb347, thermal (hook only) cold #2a1b6b → #3d5bd9 → #7fd3ff, warm #ffd23f → #ff8a00 → #ff3d00.
One recurring character (beanie and scarf).
1. **Thermal hook (s1), unchanged.** Thermal view at the bus stop; the coat cools to blue; heat wisps;
   temperature chip 92 °F → 71 °F; gentle shiver. On the last ~6 frames, wipe smoothly from thermal back to
   normal colours (a soft left-to-right wipe), so the thermal look clearly ends here.
2. **Walking, then standing (s2), one continuous full-frame shot.** On "fine walking" the person walks
   briskly along the street, relaxed. On "but freezing" they stop at the bus stop and start to shiver,
   shoulders hunched, breath puffs, a light frost appearing on the hat and shoulders. One small label
   "STANDING STILL" may appear once, near the person.
3. **Layers, then hand warmers (s3), sequential.** On "pile on layers" the person puffs up as hoodies stack
   on (three soft fabric puffs), arms sticking out stiffly, a small comedic beat. On "or use hand warmers"
   cut to a medium close-up: hands in pockets with a small warm glow only at the hands, while the shoulders
   still show frost and the person still shivers. No labels other than one small "ONE SPOT" chip near the
   pockets.
4. **How heated jackets differ (s4), normal colours.** The person now wears the black hooded puffer
   (matching the listing photos). On "thin pads warm" the pads glow softly orange in sequence (collar, back,
   front pockets) through the jacket; on "your back and core" a warm, gentle glow spreads over the torso, the
   frost melts off the shoulders, and the person relaxes. The back-view crop from photo 00 slides in as a small
   card on the right. The two quiet chips "3 HEAT LEVELS" and "UP TO 4 HRS" appear one after the other (not
   together with the card: card first, then the chips after the card leaves).
5. **The question (s5).** The frame softly dims; a simple balance-scale icon tips gently in the centre. Only
   the caption on screen.
6. **When it isn't worth it (s6).** Normal colours: the person walking a dog briskly in an ordinary coat,
   comfortable, no frost. A green check pill "GOOD COAT = ENOUGH". Sincere.
7. **When it is (s7), full-frame vignettes in sequence.** Cut on "games", "commutes", "outdoor work":
   bleachers at a kids' football game, the bus stop, shovelling snow. Each is one full-width scene in normal
   colours: the person in the heated jacket is relaxed with a faint orange glow at the pads; a bystander in an
   ordinary coat is shivering with breath puffs and frost. On "a real difference" hold the last vignette and
   slowly push in on the relaxed person (no tile row).
8. **Soft close (s8), unchanged.** The snowy bus stop at dusk, the person comfortable; the end-card crop of
   the man from photo 01 on a small white rounded card; a "LINKED ON THIS VIDEO" pill below the captions with
   a soft arrow toward the bottom-left. Hold 0.6 s.

## Listing photo crops (parts only, never whole images)
- photo 00: the back view (right half) with glowing pads → card in shot 4.
- photo 01: the man in front view (left part) → card in shot 8.
- Do not use any other listing photos (no spec charts, battery shots or size chart).
Cards: white, corner radius 28 px, 16 px padding, soft shadow; they slide in with an 8-frame ease-out and
never cover the tag, the captions or the drawn action.

## Comparison rule (v3)
- Comparisons run in sequence, full frame; never side by side. Labels and chips never overlap the captions.

## Sound
- Minimal SFX: a soft fabric "puff" each time a layer stacks on (shot 3, 3 puffs), and nothing else.
- Music: a calm, warm lo-fi bed, low under the voice; a short gentle dip under "Are they worth it?".
- Also export `voice_music_only.wav`.

## Deliverables
- Folder `heated_jacket_ad/` with scripts, audio, README (shot table with frame ranges) and
  `heated_jacket_ad/heated_jacket_tip.mp4`.
- Send the MP4 and the contact sheet with SendUserFile, report the QA results, then commit and push.
