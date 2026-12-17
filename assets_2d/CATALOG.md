# Asset catalog

Preview of every asset: `catalog.png` (rebuild with `python assets_2d/make_catalog.py`). Import from the repo root,
for example `from assets_2d.characters.house import person_front`. Draw flat art on `core.Cv(w, h, k=2, mode="RGB")`
and thermal art on `core.Cv(w, h, 1, "L")` with heat values from `effects.thermal.th()`, then `thermal_rgb()`.

| Asset | File | Draws | Key options | First made for |
|---|---|---|---|---|
| Core helpers | `core.py` | Frame constants (1080×1920, safe area), colours, easing, noise, supersampled canvas `Cv`, gradients, drop shadow, fonts | `Cv(w, h, k, mode)`, `vgrad`, `shadowed`, `ease_io/ease_out/ease_out_back`, `noise1` | heated jacket |
| House character | `characters/house.py` | Whole flat person with beanie + scarf, eyes with pupils, mouth; front view and side view; returns anchors (head, mouth, neck, chest, core, hands, shoulders, pockets) | `person_front(cv, x, y, s, pal, pose)`: hunch, girth, arms hang/hug/pockets/stiff, hands=(L, R) to hold, coat plain/puffer/layers, hood up/down, mouth, blink, breath, prop. `person_side(..., phase, amp)`: walk/jog, leash hand. `flat_pal()`, `th_pal()`, `person_bbox()` | heated jacket |
| Two-segment IK | `characters/ik.py` | Fixed-length limbs: `ik()` elbow/hand solve (clamps, never stretches; logs `CLAMPS`), `limb_dir()` | bend side, segment lengths | heated jacket |
| Poses | `characters/poses.py` | Presets: stand, shiver (+ jitter), relaxed, pockets, holding (two-hand grip + prop), stiff arms (too many layers), walk, jog, blink | `shiver_pose(k, t)`, `relaxed_pose(t)`, `holding_pose(L, R, prop)`, `walk(t)`, `jog(t)` | heated jacket |
| Coats and layers | `clothing/coats.py` | Torso layers (hoodies under a coat, peeking at hem, collars and cuffs), plain zip coat, quilted puffer details (chest button optional), hood up / hood down | `torso_layers`, `plain_details`, `puffer_details`, `hood_behind/hood_front`, `LAYER_STACK`, `ORDINARY_COAT` | heated jacket |
| Beanie | `clothing/hats.py` | Knit beanie with pom-pom, front and side | palette keys beanie/beanie2/pom | heated jacket |
| Scarf | `clothing/scarves.py` | Red scarf, front (hanging tail) and side (tail flaps with walk phase) | phase | heated jacket |
| Heated jacket | `products/heated_jacket.py` | Black quilted hooded heated puffer (hood, quilting, zip, chest logo button); flat colours; thermal look; zone glow at collar/back/pocket pads; warm rings flowing outward; level LED | `wear()`, `FLAT`, `thermal_palette(level)`, `zone_glow_thermal(cv, A, s, t, level, rings)`, `zone_glow_flat(base, A, t, level, scale, button_light, zones={collar, back, pockets, core})` (stage the pads one by one, then spread warmth over the torso), `LEVELS` low 95 °F / medium 113 °F / high 131 °F | heated jacket |
| Dog with lead | `props/dog.py` | Dog walking right (legs, wagging tail, ear) and a sagging lead from hand to collar | `dog_side(cv, x, y, s, pal, phase)`, `lead(...)`, `DOG_FLAT`, `DOG_TH` | heated jacket |
| Shovel | `props/shovel.py` | Held snow shovel with a scoop-and-toss cycle (grip points for both hands, snow tossed) and a shovel stuck in snow | `shovel_geo(x, y, s, t)`, `draw_shovel`, `stuck_shovel` | heated jacket |
| Hand warmers | `props/hand_warmers.py` | Warmth only at the hands in the pockets: flat soft orange glow, or thermal hot dot + halo | `hand_warmer_glow_flat(base, pockets, t, s, amount)`, `hand_warmer_heat(cv, pockets)` | heated jacket |
| Balance scale | `props/scale_icon.py` | Cream balance-scale icon tipping by angle | `scale_icon(a, alpha, size, color)` | heated jacket |
| Bus shelter, bench, sign, street lamp | `props/bus_shelter.py` | Glass shelter with snowy roof and bench, bus-stop sign pole, street lamp (warm glow in thermal) | `bus_shelter(cv, e, cx)`, `bench`, `sign_pole`, `street_lamp(..., thermal)` | heated jacket |
| Night city street | `scenes/street.py` | Environment palettes (flat night, flat dusk, thermal), sky gradient, snowy ground, curb + road + snowbanks, scrolling buildings with lit windows | `env_pal(thermal, dusk)`, `sky_ground(cv, e, off)`, `buildings(cv, e, off)`, `GROUND`, `CURB` | heated jacket |
| Bus stop scene | `scenes/bus_stop.py` | Street + shelter (+ lamp), flat or thermal | `bus_stop_scene(cv, e, cx, build_off, lamp_x, thermal)` | heated jacket |
| Snowy park | `scenes/park.py` | Snow-capped pines, lamps and a low fence, scrolling for walking shots | `park(cv, e, off, thermal)`, `pine` | heated jacket |
| Bleachers | `scenes/bleachers.py` | Five-tier bleachers with a gently bobbing crowd and railing | `bleachers(cv, e, t)` | heated jacket |
| Snowy yard | `scenes/snowy_yard.py` | Street backdrop with a heap of shovelled snow | `snowy_yard`, `snow_pile` | heated jacket |
| Thermal camera | `effects/thermal.py` | Thermal palette LUT (cold purple/blue/cyan → purple → red/orange/yellow), heat-map colouring with soft blur, additive heat layers | `th(v)`, `thermal_rgb(heat, blur)`, `add_heat(cv, fn, blur)`, `STOPS` | heated jacket |
| Heat wisps | `effects/wisps.py` | Warm blobs leaving the body and fading cold as they rise (thermal) | sources, t, strength, rate | heated jacket |
| Snowfall | `effects/snow.py` | 60 drifting flakes, fading inside a box (captions) | `snow(base, f, avoid, color, alpha)`, `THERMAL_SNOW` | heated jacket |
| Breath puffs | `effects/breath.py` | Soft white breath clouds from the mouth (flat art) | mouth, t, direction, amount, scale | heated jacket |
| Frost | `effects/frost.py` | Light frost (icy speckles, sparkles) on the beanie crown and shoulders of a cold character | `frost(base, A, s, amount, seed)` | heated jacket v3 |
| Soft wipe | `effects/wipe.py` | Soft left-to-right wipe between two frames (e.g. thermal look back to normal colours) | `soft_wipe(a, b, p, softness)` | heated jacket v3 |
| Pills | `ui/pills.py` | Rounded pills with equal padding, text on the visual centre; check and thermometer icons; presets: tag, label, small tag, quiet chip, check pill, link pill, temperature chip | `pill_img(**kw)`, `pill_size`, `tag_kw`, `label_kw`, `small_kw`, `chip_kw`, `check_kw`, `link_kw`, `temp_chip_kw` | heated jacket |
| Captions | `ui/captions.py` | TikTok word-by-word captions (white, dark outline, shadow, active word yellow), shrink to fit, pop-in | `caption_layout(T, f)` (box for overlap checks), `draw_caption`, `CAP_Y`, `CAP_MAXW` | heated jacket |
| Product card | `ui/cards.py` | Listing-photo crop on a white rounded card (radius 28, padding 16) | `card_img(path, content_width)` | heated jacket |
| Arrow | `ui/arrow.py` | Soft curved white arrow with dark outline, drawn up to progress p | `draw_arrow(base, start, end, p, bend)` | heated jacket |
