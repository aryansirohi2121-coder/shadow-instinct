# Importing character animations

The game contains original procedural placeholder fighters. The `demon` and `apex` folders contain example manifests, not artwork. Import only images you created or have permission to use; document the source and license in the manifest. No artwork is downloaded automatically.

1. Place transparent PNGs in `assets/characters/demon/` or `assets/characters/apex/`. Keep every animation frame the same dimensions, with the character facing right and their feet at the bottom center. Transparent padding must be consistent from frame to frame, or the character will visibly jump. Sprites are scaled to 192 world pixels tall. Restart the game after editing the files.
2. Edit that folder's `manifest.json`. For a grid sprite sheet, set `sheet`, `frame_size` (`[width, height]`), `count`, `frame_duration` (seconds), and `loop`. Frames are read left-to-right, top-to-bottom. Grid cells must exactly divide the image. Example:

```json
"idle": {"sheet": "idle.png", "frame_size": [256, 256], "count": 6, "frame_duration": 0.12, "loop": true}
```

For separate files instead, use `"frames": ["idle_0.png", "idle_1.png"]` and either `"frame_duration": 0.12` or `"durations": [0.1, 0.15]`. File names are relative to the character folder. Do not use paths outside it.
3. Available state names are `idle`, `walk`, `jump`, `crouch`, `block`, `dodge`, `hit`, `knockout`, `light_punch`, `heavy_punch`, `light_kick`, `heavy_kick`, `uppercut`, and `super`. Missing actions use the procedural placeholder independently. The `portrait` and `selection_art` manifest fields are reserved; they are not displayed yet. Sound and transformation assets are not loaded yet.
4. For attacks, the clip is stretched **in time**, not visually, to fit the attack's startup, active and recovery duration. Place contact poses at the part of the clip matching those timings in `src/combat.py`. The combat clock and hitbox remain authoritative; a sprite alone does not change reach or damage. Use training mode's F1 hitboxes to check alignment. Animation frame durations can still be different from one another.

Invalid or missing assets are skipped with a terminal warning. All original modes and characters remain available. Sprite sheets are loaded once; scaled/flipped animation frames are cached when first used.

A sheet can alternatively specify `"rects": [[x, y, width, height], ...]` for unevenly spaced frames. This is how the bundled original AI-generated pose sheets are read. All rectangles must be inside the image. More frames and hand-authored animation are needed for smooth movement and distinct blocking, jumping and damage reactions.
