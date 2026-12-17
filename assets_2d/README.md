# assets_2d: the shared drawing library

Every drawing made for any video is saved here as reusable code, so later videos are assembled from existing
pieces instead of being drawn again. **Check this library before drawing anything; add every new drawing back.**

## Layout
```
assets_2d/
  core.py          shared helpers: canvas at 2x, easing, colours, rounded rects, shadows, glow, text/pills
  characters/      the house character and its parts (body, heads, faces, hair, hats, scarves, hands, poses)
  clothing/        wearable layers drawn to fit the character (coats, jackets, hats, shoes, gloves...)
  products/        product drawings (wearable or holdable), one file per product, named <product_slug>.py
  props/           everyday objects (phone, bag, shovel, dog, washing machine, scale icon, bench...)
  scenes/          backgrounds (night city street, bus stop, snowy yard, bleachers, kitchen...)
  effects/         thermal-camera look, heat wisps, snowfall, breath puffs, glows, sparkles
  ui/              captions, tag pill, labels with leader lines, product cards, chips, arrows
  CATALOG.md       one line per asset: name, file, what it draws, key options, first video it was made for
  catalog.png      preview sheet of every asset (regenerate with `python assets_2d/make_catalog.py`)
```

## Rules for every asset
- Each asset is a **function** with a clear signature, for example
  `draw_character(img, x, y, scale=1.0, pose="stand", outfit={...}, palette=..., t=0.0)`, drawing in the flat
  house style (2x supersampled). No hard-coded frame numbers, captions or video-specific text inside.
- **Parameters for reuse:** position, scale, colours and palette, pose or state, animation time `t` (0–1 or
  seconds), and on/off flags for details. Products and clothing take colour options.
- The character is built from **separate parts** (head, torso, upper arm, forearm, hand, thigh, shin, foot)
  with fixed limb lengths and a two-segment IK helper, so it can walk, reach, hold and wear things.
  Clothing and products attach to named anchor points (`neck`, `chest`, `hand_L`, `hand_R`, `waist`, `feet`).
- **Holding:** props expose a grip point; the hand draws its fingers over the prop at the grip.
- Each file has a tiny `demo()` that renders one preview PNG; `make_catalog.py` collects all demos into
  `catalog.png`.
- Asset code is free of licence issues: it is our own drawing code. Listing photos and other photos are
  **not** assets; they stay in `references/<product_slug>/`.

## Workflow for each new video
1. Read `CATALOG.md` and view `catalog.png`; list which assets the video can reuse.
2. Build the video's shots in `<product_slug>_ad/` by importing from `assets_2d`.
3. Anything new that gets drawn (a product, a prop, a pose, a scene, an effect) is written as an asset here
   first, then used by the video. Improve existing assets in place (keeping their old options working)
   rather than copying them.
4. Before delivery: add every new asset to `CATALOG.md`, regenerate `catalog.png`, and commit and push with
   the video.
