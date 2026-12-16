# Per-video brief: heated jacket (2D TikTok video)

## Goal and tone
Make a **2D, informative "winter tip" explainer** about how heated jackets work, so it feels like a useful
fact video, **not an ad**. The viewer should come away thinking "that would be really nice to have".
- No price, no "buy now", no discount talk, no brand name in the voiceover or captions, no hard selling.
- The only call to action is the soft last line "It's linked on this video."
- The tone is friendly, calm and matter-of-fact, like a smart friend explaining something.

## Product facts (from the TikTok Shop listing; use only these, invent nothing)
Listing: https://www.tiktok.com/t/ZP9aBUVD3LNPo-DBGIc/ ; product title "Snullo Men's Regular Fit Waterproof
Heated Coat". Photos are saved in `references/heated_jacket/listing/00.png … 07.png` (800×800 each).
- Black quilted puffer jacket with a hood (the hood is detachable), full zip and a small square logo button
  on the left chest.
- **9 heating zones** of carbon-fiber heating pads: collar, upper back, middle back, lower back and the two
  front pockets (see photos 00, 01 and the diagram in 02).
- **3 heat levels**, set by holding the logo button for 3 seconds:
  HIGH = red light, 131 °F, up to 3 h; MEDIUM = white light, 113 °F, up to 3.3 h; LOW = blue light, 95 °F,
  up to 4.4 h.
- A slim black battery pack with a small display ("25 50 75 100"), included; it sits in a zipped inside
  pocket and connects by a USB cable.
- Waterproof / water-resistant polyester shell; secure zipper pockets.
- Machine washable (cold wash) once the battery is removed.
- Sizes S–4XL; the listing shows both a man and a woman wearing it.
- Ratings and price are on the listing, but **do not show them** (this must not look like an ad).

## Listing photos: crop parts only, never whole images
| Photo | Contents | Crop to use and where |
|---|---|---|
| 00.png | jacket front and back with orange glowing pads, plus battery | the back view (right half), as a small card in the "nine zones" shot |
| 01.png | man wearing it, front view and back view glowing | the man in front view (left ~55%), as the end card |
| 02.png | "9 HEAT ZONES" chart with HIGH/MEDIUM/LOW bars | only the three level rows (HIGH 131 °F, MEDIUM 113 °F, LOW 95 °F) as a card in the button shot; leave out the title band and the diagram |
| 04.png | four close-ups | the bottom-right "Power Bank Storage Pocket" tile, as a card in the battery shot |
| 05.png | battery pack | only the battery with the display, as a small card in the battery shot if there is room (otherwise skip it) |
| 03, 06, 07 | features, couple, size chart | do not use |
Put each crop on a white rounded card with a soft shadow (corner radius 28 px, 16 px inner padding). Cards
must never cover the tag, the captions or the drawn action; slide them in from the side with an ease-out
over 8 frames.

## Length and hook
- No reference video: target **about 24 s, hard maximum 29.5 s**. The length follows the narration plus a
  0.6 s tail.
- **Hook (frames 0–9):** frame 0 opens on a **thermal-camera view** of a person in an ordinary winter coat
  standing at a snowy bus stop. The body shows in thermal colours (yellow/orange core) and the coat is
  already cooling to blue/purple, with visible heat wisps rising off the shoulders and head. The first
  caption chunk "Your winter coat" is on screen from frame 0. A punch-in zoom of 1.08 → 1.0 over the first
  8 frames.

## Script (voice 29E; captions word for word, chunks as listed)
| # | Spoken line | Caption chunks |
|---|---|---|
| 1 | Your winter coat doesn't actually make any heat. | Your winter coat · doesn't actually · make any heat |
| 2 | It just traps yours, so when you stand still, you get cold. | It just traps yours · so when you · stand still · you get cold |
| 3 | Heated jackets add heat with thin pads in nine zones, across your back, front and collar. | Heated jackets · add heat with · thin pads · in nine zones · across your back · front and collar |
| 4 | Keep your core warm, and your hands stay warmer too. | Keep your core warm · and your hands · stay warmer too |
| 5 | Hold the button for three seconds, then pick low, medium or high. | Hold the button · for three seconds · then pick low · medium or high |
| 6 | The battery hides in an inside pocket, and lasts up to four hours. | The battery hides · in an inside pocket · and lasts up to · four hours |
| 7 | Take it out, and the jacket goes in the wash. | Take it out · and the jacket · goes in the wash |
| 8 | It's linked on this video. | It's linked on · this video |
Pauses after each sentence: 0.12 s (0.6 s after the last). If the narration runs over 29 s, raise the speed
to 1.20 instead of cutting words.

## Shots (set each shot's start to its sentence's start in timing.json)
Palette: night-blue sky #1b2a4a, snow #eef3fa, jacket black #1d1f24 with quilting lines #2b2e35, heat
orange #ff7a1a → glow #ffb347, thermal colours (cold) #2a1b6b → #3d5bd9 → #7fd3ff and (warm) #ffd23f →
#ff8a00 → #ff3d00, accent yellow captions #ffd41f.
1. **Thermal hook (sentence 1).** A flat person at a bus stop in a light snowfall, seen in thermal view:
   the coat cools from orange to blue over the shot; heat wisps leave from the neck and shoulders. A small
   temperature readout chip top-right (below the tag) counts down from 92 °F to 71 °F. Gentle shivering
   (±2 px).
2. **"Traps yours" (sentence 2).** Switch to the normal flat-colour view. A simple cut-away of the coat
   layers (skin → body heat arrows → puffy coat layer) shows heat arrows bouncing back but slowly leaking out;
   when the person stands still, the arrows get fewer and fade. A small label "NO HEAT SOURCE" with a leader
   line to the coat layer.
3. **Nine zones (sentence 3).** Front-facing flat drawing of the black hooded puffer (matching the listing
   photos: hood, quilting, full zip, small square chest button). The nine pads light up one by one (collar →
   upper back → middle back → lower back → front pockets; show the back zones with a quick 0.4 s turnaround
   or a side-by-side front/back view), each with a soft orange glow pulse. A small "9 ZONES" pill and the
   back-view card crop from photo 00.
4. **Core and hands (sentence 4).** Back to the thermal view of the person now wearing the heated jacket:
   the core glows warm orange, and a warm flow runs from the core down the arms to the hands, which turn from
   blue to yellow. The temperature chip now shows 98 °F. The person relaxes (stops shivering, shoulders
   drop).
5. **Button and levels (sentence 5).** A close-up of the chest button: a thumb presses and holds it with a
   3-second ring timer filling around the button, then the button light steps blue → white → red. Labels
   next to it: LOW 95 °F (blue), MEDIUM 113 °F (white), HIGH 131 °F (red). The card crop of the three level
   rows from photo 02 slides in.
6. **Battery (sentence 6).** The jacket opens to show the zipped inside pocket; the slim battery slides in
   and connects with its cable, and its display fills 25 → 50 → 75 → 100. A clock icon with "UP TO 4 HRS"
   (the listing says up to 4.4 h on low). The card crop of the "Power Bank Storage Pocket" tile from photo 04.
7. **Wash (sentence 7).** The battery is lifted out (with a small "BATTERY OUT" label), and the jacket drops
   into a front-loading washing machine; the door closes and the drum turns, with water and bubbles.
   A "COLD WASH" pill.
8. **End (sentence 8).** A calm, warm close: the person from shot 1, now in the heated jacket, at the same
   snowy bus stop, comfortable, breath puffs, soft orange glow at the zones. The end-card crop of the man
   from photo 01 on a white rounded card (centred, about 620 px wide, top edge at y = 520), and a small pill
   "LINKED ON THIS VIDEO" below the captions with a soft down-left arrow toward where TikTok shows the product
   link. Hold 0.6 s.

## Overlays for this video
- Tag: "WINTER TIP" (a black pill with white text, Poppins Bold 34 px), top-left at (54,150), the whole
  video. (It replaces "TRY THIS" so the video reads as a tip.)
- Captions: the standard style from the master brief, baseline y ≈ 1300.
- Light snowfall drifts in every outdoor shot (slow, 40–70 flakes, never over the caption box: fade flakes
  that enter the caption box's rectangle).

## Sound
- Minimal SFX: a soft click when the button is pressed (shot 5), a soft zip for the pocket (shot 6), the
  washing-machine door thunk (shot 7). Nothing else. Music: a calm, warm lo-fi bed, low under the voice.
- Also export `voice_music_only.wav`.

## Deliverables
- Folder `heated_jacket_ad/` with scripts, audio, README (shot table with frame ranges), and
  `heated_jacket_ad/heated_jacket_tip.mp4`.
- Send the MP4 and the contact sheet with SendUserFile, report the QA results, then commit and push.
