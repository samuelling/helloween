# helloween

Our Watertown Halloween 2026 yard, rebuilt in Blender from photos. Live at **[linglab.org/helloween](https://linglab.org/helloween)**.

- **Walk mode:** press *Walk around* or open [linglab.org/helloween/#walk](https://linglab.org/helloween/#walk). WASD or arrow keys move, the mouse looks, Shift runs, Space jumps, F toggles a flashlight and Esc brings the menu back. On a phone, drag the left half of the screen to move and the right half to look. Collision uses a BVH (`walk.js`), so you climb the porch steps and can't walk through walls or skeletons.
- `neighborhood.js` + `geo/`: the real block around the house, which you can walk. It has terrain from USGS 3DEP elevation draped with the MassGIS 2025 aerial photo, and OpenStreetMap building footprints extruded into houses with hip roofs textured from that aerial; our lot and the house next door are modelled in detail instead. Heights are estimated from footprint area because none of the sources record them. `src/geo_build.py` rebuilds it; the files store model-local metres only (no lat/lon). Data: © OpenStreetMap contributors (ODbL), MassGIS, USGS.
- **Decorate mode** (`decorator.js`, `poses.js`, `props/`): a drawer of 54 props sculpted in Blender by `src/props_hq.py` (originals: `src/props_lib.py`). Categories are Occult, Bones, Creatures, Ghouls, Graveyard, Spooky stuff and the 2026 display pieces, plus 10 light types and 4 effects. The Occult set has 18 séance and coven pieces: séance table with a spirit board, ritual circle, hooded cultists, crimson acolytes, kneeling and headless worshippers, levitating woman, black altar, horned idol, sigil banner, a painted sigil that sticks to walls, black candles, miniature house, inverted cross, burning wicker effigy, crown under glass, hanging poppets and shrouded mirror. It also adds a hellfire pit, a blacklight, a blood-moon sky and a positional coven chant (synthesized audio that gets louder as you approach).
  - **Placing:** click a prop, then click any surface (lawn, porch, roof). Shift-click places several.
  - **Editing:** W/E/R switch between move, rotate and scale; D duplicates, G drops to the ground, Del deletes, ⌘Z undoes.
  - **Articulator:** the skeleton, skeleton hound, giant spider, bone serpent and lawn tentacles are rigged. Use the pose presets (crawl, emerging from grave, kneel in prayer, sit, zombie, wave, dance; sit and howl for the hound; rear up and pounce for the spider; coil and S-curve for the chains), or click *Pose joints* and rotate any joint.
  - **Lights:** spotlight, floodlight, uplight, searchlight with a visible beam, orb, tiki torch, strobe and colour wash, each with colour, brightness, cone, soft edge and shadows, plus flicker, pulse, strobe, hue-cycle and sweep effects. Lightning storm and ground fog are under Effects.
  - **Originals:** hide groups of the original display (skeletons, girls, staves, cairn, horned figure, porch props, red lights) to replace them.
  - **Saving:** layouts autosave in the browser and can be saved to or loaded from a JSON file. Share copies a link with the whole design compressed into it.
- **Stage lighting** (`stage.js`): three steps. Pick a look (Our yard, Hellmouth, Heartbeat, Blacklight coven, Candles only, Blue moon, Swamp, Thunderstorm, Strobe, Failing power, Sirens, Dead carnival), tweak its colours, movement, strobe and haze, then save looks as cues and play them as a looping show with hold and fade times. Keys 1–9 fire cues (or the first nine looks), including while walking; B is blackout. *Advanced desk* opens eight fixture groups, each with two colours, level, speed and an effect: flicker, breathe, heartbeat, strobe, chase, alternate, colour cycle, failing power, lightning or sweep. Flashing stays under 3 a second unless you switch on fast strobe, which resets on reload, and it softens if the device asks for reduced motion. Shared links and saved files carry the lighting too.
- `index.html`: the three.js viewer. `materials.js` holds the photoscanned materials and the baked-light shader, `tex/` the textures, `house.glb` the house, lot, street and tree, `models.glb` the scanned chairs, shrubs and covered car, and `display.glb` the 2026 display with twelve posed skeletons, ten of them kneeling at the stone altar.
- `src/exterior/`: the photoreal exterior. `house.py` and `yard.py` build it board by board (`geo.py` is the kit), `display.py` places and poses the display, `scene.py` renders it in Cycles, `bake.py` bakes the light and exports. Paths point at the build machine's folders; change them at the top of each file.
- `src/*.py`: the props (`props_hq.py`), and the November version of the scene (`build_scene.py`, `blend/helloween.blend`).
- `renders/`, `photos/`: Cycles renders and the photos they were matched to.

### How the light works

The page can't bounce light in real time, so the bounce is calculated ahead (`bake.py`) and stored at every vertex as three separate layers: red floodlight bounce, lamps and lit rooms, and open sky. The shader multiplies each layer by its own live colour. It's the difference between a finished mixdown and keeping the stems: the balance can still change afterwards. The floodlights' direct beams and shadows are live.

### Interior

Nothing behind the glass is real yet: `Room_*` meshes in `house.glb` are shallow lit placeholders. A Gaussian splat scan of the inside will replace them.

### Real bones and scanned surfaces

- Human skeleton, skull and body surface: **BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International**. Bones are grouped per rig joint, simplified, posed and re-textured (`src/anat.py`).
- Deer skull and mandible: Smithsonian Institution 3D collection, CC0.
- Surfaces, rocking chair, shrubs, covered car, meter box and hose: Poly Haven and ambientCG, CC0 (`src/hq_scan.py`, `src/exterior/tex.py`).
- Clothes are simulated or sculpted cloth; hair is strand geometry (`src/hq_figure.py`).

### Props

All 54 props (`src/props_hq.py`) mix scans with signed-distance sculpting (`src/sdf.py`) and Blender cloth. Each is baked to one texture atlas (colour, normal, roughness/metal, emission), with grime gathered where light doesn't reach. WebP textures plus meshopt compression keep them at 0.2–3 MB. Rigged props keep their bone names, so poses and the articulator still work.
