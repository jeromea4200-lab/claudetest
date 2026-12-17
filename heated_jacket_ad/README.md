# Heated jacket – "Good to know" 2D TikTok explainer (brief v2)

**Video:** `heated_jacket_tip.mp4` — 1080×1920, 30 fps, 741 frames (24.70 s), H.264 crf 17 yuv420p +faststart,
AAC 48 kHz 192k, −14.0 LUFS integrated, −1.3 dBTP peak. Built 100% in 2D (Pillow + ffmpeg), no 3D.

**Voice:** 29E (Kokoro ONNX: am_onyx ×0.45 + am_adam ×0.40 + am_fenrir ×0.15, speed 1.16, en-us).
Word timing comes from the model's own predicted phoneme durations (the `/encoder/Round_output_0` tensor is exposed
as an extra output; 1 unit = 600 samples), so every caption word lights up on the frame it is spoken.

## Shot table
| # | Frames | Narration (captions) | Picture | Overlays |
|---|---|---|---|---|
| 1 | 0–70 | Your winter coat · doesn't actually · make any heat | Thermal view, snowy bus stop: coat cools purple → blue, heat wisps off head and shoulders, shiver ±2 px, punch-in 1.08 → 1.0 over 8 frames | Temp chip 92 °F → 71 °F (top-right) |
| 2 | 71–190 | It only traps · the heat you make · so you're fine walking · but freezing · at a bus stop | Split screen (2 × 532 px + 16 px gap, divider). Left: walking, stays warm orange. Right: standing at the bus stop, turns blue, wisps | WALKING / STANDING STILL pills (same y, same size) |
| 3 | 191–295 | So people · pile on layers · or use hand warmers · that heat one spot | Left (flat colours): hoodie + 2 hoodies + coat pop on (3 puffs), arms stuck out stiffly, they try to lower and spring back. Right (thermal): hands in pockets, two hot dots, torso stays blue | LAYERS / HAND WARMERS pills, BULKY / ONE SPOT tags |
| 4 | 296–427 | Heated jackets · work differently · thin pads warm · your back and core · no extra layers | Thermal: same person in the black hooded puffer (hood, quilting, zip, chest button); back/core glow evenly, pads brightest, warm rings flow outward; relaxed | Card: back-view crop of photo 00 (300 px wide, slides in); chips 3 HEAT LEVELS · UP TO 4 HRS |
| 5 | 428–464 | Are they worth it? | Frame dims and blurs; a balance scale tips gently in the centre | caption only (plus the tag) |
| 6 | 465–530 | If you're always moving · a good coat · is enough | Thermal: walking a dog in the ordinary coat, warm; background scrolls | GOOD COAT = ENOUGH pill with green check |
| 7 | 531–674 | But if you stand still · in the cold · at games · commutes · or outdoor work · they make · a real difference | Thermal: hero (heated jacket, warm) beside a hooded bystander (blue, shivering, wisps). Cuts on "games" (581, bleachers), "commutes" (594, bus stop), "outdoor" (612, shovelling). On "a real difference" (648) all three shrink into a row of equal tiles (244×288, 32 px gaps, centred) | — |
| 8 | 675–740 | There's one linked · on this video | Dusk bus stop in normal colours: hero comfortable, breath puffs, faint orange glow at the zones; hold 0.6 s | Card: man front-view crop of photo 01 (420 px wide, centred, top y = 560); LINKED ON THIS VIDEO pill + arrow to bottom-left |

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
drawing, which `check_layout.py` tests. After the move to `assets_2d`, re-rendered frames from every shot matched the
original render pixel for pixel. The one deliberate change: the balance-scale icon (shot 5) got wider canvas
padding so its tilted pans are no longer clipped.
