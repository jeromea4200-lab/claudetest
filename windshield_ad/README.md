# Windshield Cover – TikTok ad (Blender remake)

**Final video:** `windshield_cover_ad.mp4`. It is 1080×1920, 30 fps, about 26.4 s long, with H.264 video and AAC audio at -14 LUFS.

**Narrator:** voice 29E, "Deep Premium – Energetic". It is the Kokoro TTS voices Onyx (45%), Adam (40%) and Fenrir (15%), read at 1.16× speed.

## Blueprint (shot / frames / narration / picture / overlays)
| Shot | Frames | Narration (on-screen captions) | Picture (Blender) | 2D overlays / listing crops |
|---|---|---|---|---|
| S1 hook | 0–50 | Scraping ice off / your windshield | Close 3/4 view: a gloved hand is already scraping at frame 0 and a clear strip opens | Hook punch-in zoom, flying ice chips, falling snow |
| S2 | 51–103 | every morning is / a waste / of time | Wide front view at dawn while the scraping continues | Clock top right with a yellow fill sweeping and the hands spinning, clock ticks |
| S3 | 104–136 | Most people / scrape it | Close view from the other side, third strip | Ice chips |
| S4 | 137–190 | or let the / car run till / it melts | Headlights on, exhaust puffs, defrost patches grow from the bottom of the glass | Engine idle sound |
| S5 | 191–233 | But the ice / forms overnight | Night with moon and stars, frost spreading over the bare glass | OVERNIGHT label |
| S6 | 234–295 | when bare glass / gets colder than / the air | Night, closer on the glass | Air thermometer stays red while the glass thermometer drops to blue, rising heat chevrons, GLASS label |
| S7 | 296–358 | An old towel / under the wipers / keeps it off | Two hands drape a striped towel over the windshield | OLD TOWEL label |
| S8 | 359–422 | Watch what happens / with a cover / made for it | (2D) cream product card | **Listing crop:** the cover cut out from its background, WINDSHIELD COVER label, sparkle |
| S9 | 423–467 | Magnets hold it / to the car | The cover drops onto the windshield and the magnets pop | MAGNETS label, **listing crop:** magnet close-up circle |
| S10 | 468–514 | Flaps shut inside / the doors | Side view: the door closes on the side flap | DOOR FLAP label, **listing crop:** door-flap circle |
| S11 | 515–569 | It even comes / with mirror covers | A gloved hand slips on the quilted mirror cover | MIRROR COVER label, **listing crop:** mirror-cover photo |
| S12 | 570–632 | The ice forms / on the cover / not the glass | Night: frost forms on the cover, then a yellow lens shows clear glass underneath | Frost crackle |
| S13 | 633–687 | In the morning / just take it / off and go | Hands pull the cover off, the mirror covers come off, the lights blink | Peel whoosh, car chirp |
| S14 | 688–733 | No scraping / no idling | Street view: a neighbour still scrapes a blue car while the red car drives away | Drive-off sound |
| S15 | 734–792 | It's linked on / this video | (2D) final card | **Listing crops:** cover cutout plus the cover on the blue car, PRODUCT LINK label, bouncing arrow to the bottom-left link |

The TRY THIS tag stays in the top left throughout. Captions are bold white with the current spoken word in yellow, centred at y = 1300. They sit clear of TikTok's top bar, right-side buttons and bottom description area.

## Rebuild
The cloud session ran these steps. Blender 5.3 came from `pip install bpy`, and the voice is Kokoro-onnx.
```
python scripts/narration.py <kokoro_dir> audio          # narration + timing.json
python scripts/crop_listing.py <listing_png_dir> assets/listing
python scripts/build_scene.py                            # -> windshield_ad.blend
python scripts/export_anchors.py windshield_ad.blend audio/anchors.json
python scripts/render_frames.py windshield_ad.blend <frames> 100 0-358,423-733 skip
python scripts/audio_mix.py                              # music + sfx + voice -> audio/final_mix.wav
scripts/assemble.sh <frames> <comp_dir>                  # overlays + encode
```

## v2 re-polish
- Full rigged person (fixed-length IK limbs) replaces the stretchy arm; also places the towel, fits the mirror cover and peels the cover.
- Morning shots: soft white snow layer. Overnight shots: icy-blue frozen glaze with snowflake crystals (`scripts/make_flakes.py` -> `assets/frost_flakes.png`).
- Minimal SFX: snow scrape (option 6 of `audio/snow_scrape_options/`), magnet clicks, door thunk, cover whoosh, card pop. `audio/voice_music_only.wav` has no SFX.
- Rules learned are in `../VIDEO_FIXES_CHECKLIST.md`.
