# SHADOW INSTINCT

A local martial arts fighting game made with Python and Pygame. Play against a rule-based computer opponent, share a keyboard or controllers for local versus, or practice in training mode. The game includes six selectable fighters, four arenas, combo strings, special abilities, configurable controls, and sound.

## Get started

Install Python 3.11 or newer and Git. These commands download the project, create an isolated environment and install its dependency, pygame-ce.

**macOS (Terminal):**

```bash
git clone https://github.com/aryansirohi2121-coder/shadow-instinct.git
cd shadow-instinct
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

**Windows (Command Prompt):**

```bat
git clone https://github.com/aryansirohi2121-coder/shadow-instinct.git
cd shadow-instinct
py -3 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python main.py
```

Use arrow keys or W/S and Enter in menus. Choose VS COMPUTER, LOCAL VERSUS, or TRAINING, assign devices, then select fighters and an arena. For local versus, both players can use one keyboard or assign separate controllers. In training, F1 toggles hitboxes and F2 toggles infinite health. Escape pauses; M returns to the menu from pause. See the current keyboard and controller tables below under **Local multiplayer and controllers**.

## Tests

With the virtual environment activated, run:

```bash
python -m unittest discover -s tests -v
```

## Credits and limitations

The existing project documentation identifies the menu and arena backgrounds and the Demon and Apex pose sheets as AI-generated; other fighters use procedural artwork. Sound and music are synthesized with `tools/generate_audio.py`. The dependency pygame-ce is a third-party project. No separate asset provenance or license files were found, so check the rights to the artwork before redistributing it. Story is a placeholder, fighters share much of their move set, and the artwork and sound are unfinished. Future work could add story content, unique moves, richer animation, and more polished audio.

## Existing project notes

The sections below preserve the project's development notes and customization guidance. Later updates supersede earlier phase descriptions; the current controls are described in **Local multiplayer and controllers** and **In-game keybindings**.

## Earlier local setup notes

In Terminal, run these commands exactly. The virtual environment keeps dependencies out of your system Python:

```bash
cd "$HOME/Desktop/My first game"
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Python 3.11 or newer is required. On Windows, activate with `.venv\Scripts\activate` instead. Close the window or choose Quit to exit. Run tests with `python -m unittest discover -s tests -v`.

## Earlier gameplay notes

Use the arrow keys or W/S and Enter to navigate. Choose VS COMPUTER or LOCAL VERSUS; selecting DIFFICULTY cycles Easy, Normal and Hard. Win two rounds. Each round lasts 60 seconds; if time expires, the larger **percentage** of health remaining wins. A tie replays the round.

| Action | Player 1 | Player 2 | Player 2 without numpad |
|---|---|---|---|
| Move / jump / crouch | A D / W / S | arrows | arrows |
| Light / heavy punch | J / K | numpad 1 / 2 | F / G |
| Light / heavy kick | U / I | numpad 4 / 5 | T / Y |
| Block | L | numpad 0 | H |

Hold block to reduce damage; it does not eliminate damage. Attacks have startup, active and recovery periods, and each attack can hit once. ESC pauses; M returns to the menu while paused. Enter starts a rematch on the result screen. Edit `data/controls.json` to change keys, using Pygame key names (for example `space`, `left`, or `[1]`). Avoid assigning the same key to both players.

## Make it your own

- **Speed and health:** edit `speed` and `health` in `data/characters.json`. `power` scales all damage for that fighter; `jump` sets upward jump speed.
- **Attack damage and timing:** edit `ATTACKS` in `src/combat.py`. Damage, reach and startup/active/recovery durations are grouped together; times are in seconds.
- **Gravity:** change `GRAVITY` in `src/settings.py`. Larger numbers make falls quicker. Jump strength is configured per fighter.
- **Visual effects:** adjust particle counts and shake in `src/game.py`, particle behavior in `src/effects.py`, fighter artwork in `src/animation.py`, and arena lighting in `src/arena.py`.

## Where to look in the code

- `main.py` starts the game; `src/game.py` connects the window, menu, match and rounds.
- `src/fighter.py` stores each fighter's state and applies controls; `src/physics.py` moves and separates fighters.
- `src/combat.py` defines attacks and checks active hitboxes against hurtboxes.
- `src/opponent_ai.py` chooses simple actions with a difficulty-dependent reaction delay.
- `src/animation.py`, `arena.py`, `effects.py` and `ui.py` draw the presentation independently of combat decisions.
- `src/settings.py` holds shared constants and loads JSON; `audio.py` safely prepares an optional sound device. `save_manager.py` is reserved for later.
- `data/` holds fighter stats, controls and arena metadata; `tests/` checks key combat and round rules. See `docs/` for architecture and future milestones.

## Historical Phase 1 limitations

There is no character or arena selection yet: Demon Prodigy faces Apex Warrior in the underground arena. Blocking is a single guard, and crouching does not add a separate low guard. Attacks can be used in the air but do not have dedicated aerial moves. There are no combos, input buffer, specials, rage, energy, dodges, knockdowns, hit-stop, audio assets, training, story, progression or configurable settings screen yet. The AI uses proximity and simple attack observation, not advanced counters. Fighter drawings and animations are original procedural placeholders. These limitations are deliberate so the foundation can be played and evaluated before Phase 2.

## Expanded combat and training

The current build also offers character selection for all six procedural fighters and a stationary Training opponent. In training, F1 toggles hitboxes and F2 toggles infinite health; damage is cumulative for the session. Choose each fighter with left/right and Enter. In addition to the controls above:

| Action | Player 1 | Player 2 numpad | Player 2 alternative |
|---|---|---|---|
| Dodge | E | 3 | R |
| Special ability | O | 6 | B |
| Rage | P | 9 | V |
| Super | Q | 7 | C |
| Uppercut | S + K | Down + 2 | Down + G |
| Low guard | S + L | Down + 0 | Down + H |

Combat builds energy and receiving hits builds rage. Specials cost 30 energy; supers cost 65. Rage requires at most 25% health and 50 rage. Abilities and rage expire and have cooldowns. Attacks pressed shortly before recovery ends are buffered.

The six fighters currently share the same attack set and most ability behavior; Iron Body also reduces incoming damage. The additional archetypes are procedural variants, not bespoke sprite sets. The story page is a placeholder. The game still has one arena; it does not yet include story chapters, unlocks, bespoke character moves, advanced AI, sound assets or the full cinematic presentation described in the original vision. The earlier Phase 1 limitations above refer to the original build; this section supersedes them where features are now available.

## Graphics foundation upgrade

Optional transparent PNG sprite sheets can replace individual fighter actions. Start with [the character asset guide](docs/CHARACTER_ASSETS.md); the `demon` and `apex` folders have example manifests but no artwork. Missing images safely use original procedural placeholders. The game draws its existing 1280×720 scene into a 1920×1080 presentation canvas and letterboxes it to the window; this does not add native full-HD detail. Edit `data/graphics.json` to select `LOW`, `MEDIUM`, or `HIGH`: this currently changes impact particle counts and the window scaling filter. It does not change physics.

The original simplified underground arena now caches its static background and has a small animated crowd layer. The procedural fighters remain stylized placeholders, not production-quality anime artwork. Portrait display, native full-HD artwork, a polished replacement arena, richer camera and cinematic effects, and later-phase character content remain unfinished. No Apple Silicon performance benchmark or interactive graphical verification has been performed.

## Phase B/C work in progress

After both fighter selections, choose one of four original procedural arenas using left/right and Enter. The three added scenes are Neon City, Mountain Temple and Crimson Battlefield; each is placeholder art. Select GRAPHICS on the main menu to cycle LOW/MEDIUM/HIGH for the current session. To set the startup default, edit `data/graphics.json`. LOW skips the new arena weather and uses fewer impact particles; MEDIUM and HIGH add environmental effects. These options do not affect combat physics.

The six existing original fighters have different attack speeds. During their temporary special ability, Demon and Rebel gain movement speed, Apex gains more attack power, Titan and Master reduce damage, and Assassin briefly dodges. All still use a largely shared move set and placeholder animation. Heavy attacks produce a short hit-stop and flash. For optional sounds, place appropriately licensed `punch.wav`, `kick.wav`, `block.wav` or `super.wav` in `assets/sounds/`; the game loads available files at startup and runs silently if they or an audio device are unavailable.

This is an initial B/C increment, not the full requested upgrade: the four fan-character slots, custom moves, transformations, advanced combat mechanics, selection portraits, cinematic versus screen, music, and finished art are not yet implemented. No copyrighted assets are provided. Performance and visual quality have not been verified in an interactive graphical session or benchmarked on Apple Silicon.

## Original visual upgrade

The Underground Tournament uses an original AI-generated backdrop, and Demon Prodigy and Apex Warrior use original AI-generated fighter pose sheets. Restart the game after updating the files and choose Underground Tournament and those two fighters to see them. Other arenas and fighters retain procedural placeholder art. The supplied sets have four poses each; attacks use a guard/contact/guard sequence, while several other states currently reuse the guard pose. They are not fully animated 3D models. See `docs/CHARACTER_ASSETS.md` for replacing them with artwork you are allowed to use.

## Crouching and motion

Hold S (Player 1) or Down (Player 2) to crouch; add the block key for low guard. Demon Prodigy and Apex Warrior have original crouching sprites; the other fighters use procedural crouch artwork. Uppercuts can launch opponents and apply a limited airborne follow-up; knockback can rebound once from an arena edge. The underground arena adds moving light and sparks on MEDIUM/HIGH graphics. The background image itself is still a static image with animated overlays.

The game remains a 2.5D sprite game: the fighters and camera do not move through true 3D space. A real 3D conversion requires a 3D renderer, models, skeletal animations and revised collision and camera systems.

## Combo strings

Tap each button in order; release J before tapping it again. Enter the next input as the preceding attack connects. A follow-up can cancel recovery after a hit or block; a missed attack must finish its normal recovery. The move name appears on screen, and the hit counter increases only for unblocked hits. Practice near the opponent in Training mode.

| Original string | Player 1 | Player 2 numpad | Player 2 without numpad |
|---|---|---|---|
| Twin Fang | J, J, K | 1, 1, 2 | F, F, G |
| Rising Fury | J, K, I | 1, 2, 5 | F, G, Y |
| Shadow Kicks | U, I | 4, 5 | T, Y |

Strings use the currently configured attack keys and consist of at most three attacks. Heavy hits have more pronounced impact feedback; punch and kick trails appear at MEDIUM or HIGH graphics quality. They reuse the existing attack poses: additional bespoke animation frames and sound files can be imported later.

## Guard and special abilities (current controls)

Player 1: hold **Space** for standing guard; hold **S + Space** for low guard. The old **L** guard key remains available. Player 2 uses **numpad 0** or **H** without a numpad, combined with Down for low guard. These bindings can be changed in `data/controls.json`. Guards match the height of the attack, and holding guard through blocked hits maintains your defense.

The gold bar is guard strength. Blocking drains it; it recovers when you stop guarding. If depleted, guard breaks briefly and the breaking hit deals normal damage. Press guard just before impact for a perfect guard: it prevents chip damage and guard loss on that hit. Repeatedly holding the key does not repeatedly trigger the perfect window.

Hit or block attacks to build the blue energy meter. The white mark indicates the 30 energy needed for a special. Press **O** (Player 1), **numpad 6** or **B** (Player 2) when `SPECIAL READY` appears. The ability lasts five seconds and then has a cooldown; the HUD reports its name, active time, cooldown, or insufficient energy. Each existing character uses its configured ability effect. Supers still use Q / numpad 7 / C and require 65 energy.

The guard meter and perfect-guard rules supersede earlier simplified block descriptions in this README.

## Sound and expanded defense

The game now includes original synthesized sounds and a looping battle track, generated locally using `tools/generate_audio.py`. Effects play for hits, guard, perfect guard, guard break, specials, knockouts and menu input. They are intentionally simple synthesized placeholders. The game continues silently if a sound device is unavailable. To replace a sound, provide a licensed WAV file of the same name in `assets/sounds/`; music is `assets/music/arena_loop.wav`. The generator preserves existing files and can recreate missing ones.

Hold **away from the opponent** to guard while slowly moving backward, or use Space/L for a stationary guard. Combine either with crouch for low guard. High attacks can pass over crouching fighters, mid attacks must be guarded standing, and low attacks require crouching guard. Guard remains locked during the short recovery from a blocked hit, so dodges or stance switches cannot cancel that recovery. Pressing the dedicated guard key shortly before impact produces a perfect guard; land a hit soon afterward for a small one-use counter bonus. The existing guard meter, guard break and chip damage are original game rules; these mechanics do not reproduce Tekken 7's full combat system or frame data.

## Presentation update

The start screen now has original AI-generated menu artwork and a redesigned menu. All four arenas have original illustrated background plates with simple animated overlays. The game now uses a single smooth resample from the 1280×720 scene to your window; the earlier 1920×1080 intermediate canvas mentioned above has been removed because its nearest-neighbor step made the result blocky. This improves scaling but does not create native-resolution 3D graphics. Demon Prodigy and Apex Warrior still use limited 2D sprite poses; the other fighters remain procedural placeholders. The game is not a full 3D production and does not match Tekken's graphics or animation quality.

### Local multiplayer and controllers

Choose any game mode to open **Player Device Setup**. Use up/down to select a player and left/right to choose Keyboard or a connected controller; Enter or controller button 0 continues. Both players may choose Keyboard, but a controller can only be assigned once. In a match, Escape or the assigned controller's pause button pauses; Down opens device setup, Escape resumes, and M (or controller confirm) returns to the main menu. If an assigned controller disconnects, the match pauses and that player is switched to their keyboard bindings. Reconnect and use device setup to reassign it.

Default controller: left stick or D-pad moves/jumps/crouches; buttons 0/1 are light/heavy punch, 2/3 light/heavy kick, 4 guard, 5 dodge, 6 special, 7 rage, 8 super and 9 pause. Menu controls use stick/D-pad, button 0 confirm, button 1 back and button 9 pause. These are **SDL joystick button numbers**, not universal physical labels. Some controllers have fewer buttons or a different layout; edit `data/controllers.json` to match your device. The `dead_zone` value controls stick drift (default 0.35), and the axis numbers and menu buttons are configurable there too. Keyboard bindings, including pause and player 2's alternatives, are in `data/controls.json`. Restart after editing either file.

Player 1 keyboard: A/D move, W jump, S crouch, J/K punches, U/I kicks, Space or L guard, E dodge, O special, P rage, Q super. Player 2: arrows move/jump/crouch, F/G punches, T/Y kicks, H guard, R dodge, B special, V rage, C super; numpad bindings remain available. Crouch plus guard is low guard; crouch plus heavy punch is uppercut. Special costs 30 energy and super costs 65.

### In-game keybindings

Choose **CONTROLS** from the main menu. Up/down selects an action; left/right chooses Player 1 or Player 2. Tab switches keyboard/controller, Enter starts capture, Escape cancels or exits, and R resets the selected player's selected device to defaults. Changes save immediately. If a binding conflicts with another action for the same player, Enter replaces the conflicting binding (leaving the old action unbound) and Escape cancels. Keyboard alternatives remain active and appear after a slash. Conflicts with the other player are not automatically removed, so shared-keyboard players should avoid choosing the same keys.

To remap a controller, first assign it in Player Device Setup, return to the main menu and open Controls. Select Controller with Tab and choose a button action, press Enter, then press the desired button on that player's assigned controller. Controller menu navigation stays fixed: stick/D-pad, button 0 confirm, 1 back, 2 switch keyboard/controller, and 3 reset. Escape on the keyboard cancels a pending controller-button capture. Select the axis, D-pad or dead-zone rows and use left/right to adjust them. Available axes and hats depend on the connected device. SDL button and axis numbers may differ between controller models. Combat pause is remappable; fixed menu buttons are intentionally separate. Player settings are stored in `data/controls.json` and `data/controllers.json`.

### Controller movement and input check

Assign a controller in Player Device Setup, then open **CONTROLS** in the main menu and switch to Controller with Tab (controller button 2). Select **Character Movement** and use left/right to choose D-pad, stick, combined, or custom. Unsupported choices are skipped. In Custom mode, select Left, Right, Jump or Crouch and press Enter, then a controller button. The horizontal/vertical axis rows select the stick axes; the stick and D-pad inversion rows are explicit per-player corrections for controllers that report unusual directions. Dead zone filters small stick movements.

Scroll to **Check Button Input** to see the raw axis values, hat coordinates and pressed button numbers; press Escape or controller Back to leave the check. Pygame hats normally report left/right as negative/positive X and up/down as positive/negative Y. **Restore Previous Settings** restores the controller settings from when Controls was opened, **Restore Defaults** resets that player's controller mapping, and **Confirm and Exit** leaves the menu. Changes are saved as you make them; restore previous to undo them. Controller assignments are saved when confirming Player Device Setup and restored at startup when matching devices are present. Identical controllers are distinguished by connection order, which may change; check assignments before fighting.

### Impact effects

Impact effects are procedural and require no image assets. Edit `data/effects.json` to tune them: each entry under `impacts` has an RGB `color` (three values from 0 to 255), `particles`, `size`, `shake`, and `hitstop` in seconds. `quality` controls the particle and shake multiplier and glow for LOW, MEDIUM and HIGH. `particle_limit` caps active particles; `knockout_hitstop` controls the brief knockout freeze. Restart the game after editing. Hit-stop values affect timing in every graphics quality, while particle and shake multipliers affect visuals only. Super impacts use the fighter's color from `data/characters.json`; awakening uses that color as well.
