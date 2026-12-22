# helloween

Our Watertown Halloween 2026 yard, rebuilt in Blender from photos. Live at **[linglab.org/helloween](https://linglab.org/helloween)**.

The interface is a model-maker's bench: the yard fills the screen, and a green cutting mat below it holds seven steps in order.

1. **Look:** a 24-hour clock with sunrise, noon, golden hour, sunset, dusk and night (or a whole day in 45 seconds), the house as it was for Halloween 2026 or as a clean slate, twelve places to stand, how close the fog comes, and our real photo laid over the model where we have one.
2. **Dress:** 54 props as card cut-outs. Drag one up into the yard, or click it and then click a spot (Shift puts down several). Start from our display or a clean slate, and put away any part of our display on its own.
3. **Pose:** pick a body, then a preset, or bend it joint by joint.
4. **Light:** twelve looks as a gel swatch book, a short set of adjustments, and 14 lamps and effects to plant.
5. **Sound:** a guttural drone made of ten voices. Pick who's out there, then set growl, depth, unrest, echo and how much of each. M turns it on and off from anywhere.
6. **Show:** looks saved as cues on a ruler, each card as wide as it is long in seconds. They play in a loop.
7. **Keep:** copy a link, save a picture, save or open a yard file, or start over.

A selected piece wears a paper tag with its tools and settings. **Workshop** opens every control at once: picture settings, eight fixture groups, joints, a list of placed pieces, the original display and the keyboard shortcuts. **Fold** puts the mat away.

- **Walking:** the page opens on foot, across the street from the house. *Customize the yard* (or Q) goes to the bench, *Walk the yard* goes back, and [linglab.org/helloween/#decorate](https://linglab.org/helloween/#decorate) starts at the bench. WASD or arrow keys move, the mouse looks, Shift runs, Space jumps, F toggles a flashlight, Esc pauses and Q stops. On a phone, the left thumb walks and the right thumb looks. Collision uses a BVH (`walk.js`), so you climb the porch steps and can't walk through walls or skeletons.
- **Voices** (`voices.js`, `sound.js`): nothing is recorded. Each voice is a physical model of a throat: vocal folds buzzing into a tube shaped by a tongue and lips, with the every-other-beat false-fold closure that drops throat singing an octave. Five kneel in the circle, one is under the altar, one is on the porch, two whisper near you and one wails far off. `sound.js` places them in the yard and follows the camera, so walking closer makes them louder. Flashes make them strain, a blackout stops the circle, and on a clean slate they move inside the house. Browsers only allow sound after a click, so the page asks on the way in.
- **Code:** `app.js` runs the scene, camera and picture. `ui.js` and `style.css` are the whole interface. `decorator.js` and `stage.js` do the placing and the lighting, have no interface of their own, and call `ui.refresh()` when something changes. `src/cut_thumbs.py` renders the card cut-outs in `props/cut/`.
- **The street** (`block.js`, `homes.glb`, `street.glb`, `block.json`): laid out from the real map. Every house and garage around ours stands where a real one does, faces the same way and is about the same size, and the side streets, driveways, fences and the horseshoe green follow the aerial. The houses themselves are made up, in the style of Watertown's two- and three-families: a gable-front with stacked porches, a hipped two-family with a two-storey bay, a Dutch gambrel, a side-by-side duplex, a triple-decker and a sun-porch house with an aluminium awning. `src/exterior/block.py` builds each design once, board by board; the page mirrors and repaints them, and leaves some with nobody home. `src/exterior/street.py` holds the plan. Map sources: building footprints © OpenStreetMap contributors (ODbL), aerial from MassGIS, ground slope from USGS 3DEP.
- **The fog** (`fog.js`): the block has no way out. Three houses down in any direction the air thickens, a few steps later you can't see your hands, and then you're walking back toward our house, sometimes from the other end of the street. It's marched as real volume in half resolution against the scene's depth, lit by the street lamps, the sky and the red of the yard, and it muffles the voices. *Fog creeps in* (step 1) brings it as close as our own hedge.
- **Props and lamps** (`decorator.js`, `poses.js`, `props/`): 54 props sculpted in Blender by `src/props_hq.py` (originals: `src/props_lib.py`). Categories are Occult, Bones, Creatures, Ghouls, Graveyard, Spooky stuff and the 2026 display pieces, plus 10 light types and 4 effects. The Occult set has 18 séance and coven pieces: séance table with a spirit board, ritual circle, hooded cultists, crimson acolytes, kneeling and headless worshippers, levitating woman, black altar, horned idol, sigil banner, a painted sigil that sticks to walls, black candles, miniature house, inverted cross, burning wicker effigy, crown under glass, hanging poppets and shrouded mirror. It also adds a hellfire pit, a blacklight, a blood-moon sky and a positional coven chant (synthesized audio that gets louder as you approach).
  - **Editing:** W/E/R switch between move, turn and resize; D copies, G sets it down, Del removes, ⌘Z undoes.
  - **Posing:** the skeleton, skeleton hound, giant spider, bone serpent and lawn tentacles are rigged. Use the pose presets (crawl, emerging from grave, kneel in prayer, sit, zombie, wave, dance; sit and howl for the hound; rear up and pounce for the spider; coil and S-curve for the chains), or press *Bend joints* and turn any joint.
  - **Lights:** spotlight, floodlight, uplight, searchlight with a visible beam, orb, tiki torch, strobe and colour wash, each with colour, brightness, cone, soft edge and shadows, plus flicker, pulse, strobe, hue-cycle and sweep effects. Lightning storm and ground fog are there too.
  - **Clean slate:** puts away everything that only comes out for Halloween (skeletons, girls, staves, altar, horned figure and candles, wreaths and horns, red lights). The porch chairs, star lanterns and hanging baskets stay, and so does anything you placed.
  - **Saving:** layouts autosave in the browser and can be saved to or loaded from a JSON file. The shared link has the whole design compressed into it.
- **Stage lighting** (`stage.js`): twelve looks (Our yard, Hellmouth, Heartbeat, Blacklight coven, Candles only, Blue moon, Swamp, Thunderstorm, Strobe, Failing power, Sirens, Dead carnival), saved as cues with hold and fade times. Keys 1–9 fire cues (or the first nine looks), including while walking; B is blackout. The workshop opens eight fixture groups, each with two colours, level, speed and an effect: flicker, breathe, heartbeat, strobe, chase, alternate, colour cycle, failing power, lightning or sweep. Flashing stays under 3 a second unless you switch on fast strobe, which resets on reload, and it softens if the device asks for reduced motion. Shared links and saved files carry the lighting too.
- `materials.js` holds the photoscanned materials and the baked-light shader, `tex/` the textures, `house.glb` the house and lot, `models.glb` the scanned chairs, shrubs and covered car, and `display.glb` the 2026 display with twelve posed skeletons, ten of them kneeling at the stone altar.
- `src/exterior/`: the photoreal exterior. `house.py`, `yard.py`, `block.py` and `street.py` build it board by board (`geo.py` is the kit), `display.py` places and poses the display, `scene.py` renders it in Cycles, `bake.py` bakes the light and exports. Paths point at the build machine's folders; change them at the top of each file.
- `src/*.py`: the props (`props_hq.py`), and the November version of the scene (`build_scene.py`, `blend/helloween.blend`).
- `renders/`, `photos/`: Cycles renders and the photos they were matched to.

### How the light works

The page can't bounce light in real time, so the bounce is calculated ahead (`bake.py`) and stored at every vertex as three separate layers: red floodlight bounce, lamps and lit rooms, and open sky. The shader multiplies each layer by its own live colour. It's the difference between a finished mixdown and keeping the stems: the balance can still change afterwards. The floodlights' direct beams and shadows are live.

Every vertex also carries a second set of the lamp and sky layers, baked with the Halloween display gone, so the clean slate has no candlelight or altar shadow left behind.

`sun.js` works out where the sun is for any time on October 31. The front of the house faces east-southeast, so the porch gets the sunrise and the sun sets behind the house. Sky, sunlight, shadows, exposure and the street lamps all follow the clock.

### Interior

Nothing behind the glass is real yet: `Room_*` meshes in `house.glb` are shallow lit placeholders. A Gaussian splat scan of the inside will replace them.

### Real bones and scanned surfaces

- Human skeleton, skull and body surface: **BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International**. Bones are grouped per rig joint, simplified, posed and re-textured (`src/anat.py`).
- Deer skull and mandible: Smithsonian Institution 3D collection, CC0.
- Surfaces, rocking chair, shrubs, covered car, meter box and hose: Poly Haven and ambientCG, CC0 (`src/hq_scan.py`, `src/exterior/tex.py`).
- Clothes are simulated or sculpted cloth; hair is strand geometry (`src/hq_figure.py`).

### Props

All 54 props (`src/props_hq.py`) mix scans with signed-distance sculpting (`src/sdf.py`) and Blender cloth. Each is baked to one texture atlas (colour, normal, roughness/metal, emission), with grime gathered where light doesn't reach. WebP textures plus meshopt compression keep them at 0.2–3 MB. Rigged props keep their bone names, so poses and the articulator still work.
