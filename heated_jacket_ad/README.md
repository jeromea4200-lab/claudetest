# Heated jacket – "Good to know" 2D TikTok explainer (brief v3)

**Video:** `heated_jacket_tip.mp4` — 1080×1920, 30 fps, 741 frames (24.70 s), H.264 crf 17 yuv420p +faststart,
AAC 48 kHz 192k, −14.0 LUFS integrated, −1.3 dBTP peak. Built 100% in 2D (Pillow + ffmpeg) from the shared
`../assets_2d/` drawing library.

v3 (user feedback "too much thermal, no split screens, too much going on"): the thermal look is only in the hook,
every other shot is in normal flat colours (cold = shivering, hunched, breath puffs, frost; warm = relaxed, soft
orange pad glow), no split screens or tile grids, at most one label/chip on screen at a time.

**Voice:** 29E (Kokoro ONNX: am_onyx ×0.45 + am_adam ×0.40 + am_fenrir ×0.15, speed 1.16, en-us).
Word timing comes from the model's own predicted phoneme durations (the `/encoder/Round_output_0` tensor is exposed
as an extra output; 1 unit = 600 samples), so every caption word lights up on the frame it is spoken.

## Shot table
| # | Frames | Narration (captions) | Picture | Overlays |
|---|---|---|---|---|
| 1 | 0–70 | Your winter coat · doesn't actually · make any heat | Thermal view at the snowy bus stop: coat cools purple → blue, heat wisps, shiver ±2 px, punch-in 1.08 → 1.0; frames 65–70 soft left-to-right wipe back to normal colours | Temp chip 92 °F → 71 °F |
| 2 | 71–190 | It only traps · the heat you make · so you're fine walking · but freezing · at a bus stop | One continuous shot: walks briskly along the street (camera follows, slows), stops at the bus stop on "but" (152), starts to shiver: hunched, hugging, breath puffs, frost on hat and shoulders | STANDING STILL label (from 160) |
| 3 | 191–295 | So people · pile on layers · or use hand warmers · that heat one spot | Hoodies + coat pop on (3 puffs at 207/219/231), arms stuck out, they try to lower and spring back; cut on "hand" (245) to a medium close-up: hands in pockets, warm glow only at the hands, frosty shoulders, still shivering | ONE SPOT chip (from 265) |
| 4 | 296–427 | Heated jackets · work differently · thin pads warm · your back and core · no extra layers | Same person in the black hooded puffer, still cold; on "thin pads warm" the collar, back and pocket pads glow one after another; on "your back and core" a warm glow spreads, the frost melts and they relax | Card: back-view crop of photo 00 (319–369), then 3 HEAT LEVELS (372–399), then UP TO 4 HRS (402–427) |
| 5 | 428–464 | Are they worth it? | Frame dims and blurs; a balance scale tips gently in the centre | caption only |
| 6 | 465–530 | If you're always moving · a good coat · is enough | Walking a dog briskly in the ordinary coat, comfortable, no frost | GOOD COAT = ENOUGH check pill |
| 7 | 531–674 | But if you stand still · in the cold · at games · commutes · or outdoor work · they make · a real difference | Full-frame vignettes in sequence: snowy park, bleachers (cut 581), bus stop (594), shovelling (612). The jacket wearer is relaxed with a faint pad glow; a hooded bystander shivers with breath puffs and frost. From 648 the last vignette holds with a slow push-in (1.0 → 1.22) on the relaxed person | — |
| 8 | 675–740 | There's one linked · on this video | Dusk bus stop: comfortable, breath puffs, faint orange glow at the zones; hold 0.6 s | Card: man front-view crop of photo 01 (420 px wide, top y = 560); LINKED ON THIS VIDEO pill + arrow to bottom-left |

Tag "GOOD TO KNOW" (black pill, Poppins Bold 34) at (54,150) throughout. Captions: Poppins ExtraBold, white with
a 7 px dark outline and shadow, active word yellow (255,212,31), baseline y = 1300, centred on x = 540.

## Sound
- Calm lo-fi bed (76 bpm, Fmaj7–Em7–Dm7–Cmaj7 electric piano, soft bass/kick/brush), sidechain-ducked about −6 dB
  under the voice, extra dip under "Are they worth it?", fade-out at the end. Everything low-passed ≤ 4.5 kHz.
- SFX: only 3 soft fabric puffs as the layers land (frames 207, 219, 231).
- `audio/voice_music_only.wav` (no SFX, −14 LUFS) and `audio/sfx_only.wav` for editing.

## Rebuild
```
python scripts/narration.py <kokoro_dir> audio                      # voice + audio/timing.json
python scripts/crop_listing.py ../references/heated_jacket/listing assets/listing
python scripts/check_layout.py                                       # overlap/safe-zone check, all frames
python scripts/render.py <frames_dir>                                # 4 processes, ~0.3 s/frame, ~1 min total
python scripts/audio_mix.py                                          # music + sfx + voice
scripts/assemble.sh <frames_dir>                                     # loudnorm (2-pass) + encode
python scripts/contact_sheet.py <frames_dir> contact_sheet.png 0,35,...
```
Code: every drawing (house character, clothing, the heated jacket, props, scenes, thermal look, wisps, snow,
breath, pills, cards, captions, arrow) lives in the shared library `../assets_2d/` (see `CATALOG.md`).
`scripts/shots.py` only composes this video's shots from it; `layout(f)` returns overlay and subject boxes without
drawing, which `check_layout.py` tests (safe zone, no overlaps, nothing over the subject, and at most one
label/chip/card at a time besides the tag and captions).
