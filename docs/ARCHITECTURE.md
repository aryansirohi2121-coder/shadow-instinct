# Architecture

`Game` owns the application state (menu, fight, pause, result), fixed 60 Hz simulation and rendering. Each `Fighter` holds its own position, health and action state. `combat.py` describes attack timing and resolves a single hit only when an active hitbox overlaps a hurtbox. `physics.py` handles gravity, bounds and separation. The AI outputs the same action names as human input, so it has no special damage or speed bonuses. Rendering reads fighter state without determining combat outcomes. A 1280×720 canvas is letterboxed into the resizable window.

Times and velocities use seconds, while the simulation advances in fixed 1/60-second steps. A fixed step avoids frame-dependent attack windows. JSON holds content and key mappings; Python modules contain game rules. The assets folders are placeholders for original or licensed future assets.

## Optional animation assets

`SpriteLibrary` loads manifests and images once and caches transformed frames. `animation.py` chooses a clip from fighter state and scales attack playback time to the same startup/active/recovery interval used by combat. Missing clips use procedural art. Gameplay remains in the original 1280×720 coordinate system; the renderer composites to a separate 1920×1080 presentation surface before scaling to the window. `data/graphics.json` changes rendering only.

The arena selection state chooses a key from `data/arenas.json`. Backgrounds are cached and weather is drawn separately; quality settings change rendering only. Hit-stop pauses the simulation clock while visual effects continue. `audio.py` loads optional local WAV files once and safely degrades to silence. Fighter attack speed scales the shared attack clock, keeping active hitboxes and imported animation timing in sync.

The presentation path now smooth-scales the 1280×720 scene directly to the letterboxed window. Menu and arena background images are cached, with procedural fallback if an asset is absent. This replaces the earlier 1920×1080 intermediate canvas, which introduced nearest-neighbor artifacts.
