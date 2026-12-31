# Beside other mods

What Hall Effect Keys changes in the game, when it does, and how another mod can share it. The short version for
players is in the [README](../README.md#beside-other-mods).

## What it touches

The letters move the player, as always. While a key with a depth is down, the mod scales some of the game's numbers:

| What | When | At any other time |
|---|---|---|
| walking speed, `set_actor_walk_accel` | from the key's events until the next `actor_on_update`, frame by frame | the value that was there. Another mod can set a new one whenever it likes. At 0 the mod keeps out of it: someone has stopped the player |
| lean, `set_actor_lookout_coef` | from the press of a lean key until the player is upright again | as it was before the press |
| eye height, `set_actor_box_y_offset`, only for box 3 | while the crouch key is down or the jump key winds up | boxes 0 to 2 are the game's own and never change |
| `g_crouch_toggle` | off from the crouch key's events until the next `actor_on_update`, frame by frame | the player's own setting, in the game's menu too, and when any other key is pressed |
| jump speed, `set_actor_jump_speed` | for the one jump out of a wind-up | as it was |
| how far steps are heard, `set_sound_ai_range` for `snd_type.monster_step` | from one light step of the player until the next `actor_on_update` | what another mod has set with it, or nothing |

And it presses keys, with `level.press_action`, `hold_action` and `release_action`. Other mods hear of these as always:

- A light press holds the **walk key**, so the game sees a walk. If the player has none, `kCUSTOM77` is bound to that
  action while a game is loaded.
- Where the player's crouch is a toggle, letting go of the **crouch key** presses it once more, because other mods wait
  for a second press.
- With the wind-up on, there are two presses of the **jump key**: the finger's, which is let go of at once, and the
  one that jumps.
- If the player has a **keyboard that sends no letters**, or a **controller**, and has said so in the options, the mod
  presses the keys that have a depth: with a press, a hold in every frame, and a release. They come right after the
  keyboard's own, in a `level.add_call`, so everything in the table above is the same for them.

`key_state(dik)` is 1 only for a key under a finger. That is how this mod tells a finger from a script, and it leaves a key
that a script holds to the game. The engine doesn't know that a finger is on the keys of that last point. So with the first
of them the mod puts a function of its own into `_G.key_state`, which gives 1 for these and asks the engine's for all
others. A script that has kept the engine's in a local since before that doesn't see them.

Beside DLAC and Dynamic Leans And Crouch, leaning and crouching are left to them. A mod that has its own stances on
the crouch or the jump key wants the same key for something else: turn off **Height follows the key** or **Wind up
before a jump** in this mod's options, or that key in the other mod.

## The slower, the quieter

Without this mod there is one speed for walking, one for running and one for a crouch, and so the game and its stealth mods
have one loudness for each. This is how much of it is left at the speed the key asks for:

```lua
local loud = hall_keys and hall_keys.loudness and hall_keys.loudness() or 1     -- 0 to 1
```

Multiply what you have for the player's state by it: a radius, a volume or a chance.

- Ask when you need it, at each step or each tick. It is made anew in every frame.
- It is 1 at a full press, and whenever this mod has no say: at rest, sprinting, in a jump, on landing, on a ladder, in a
  car, in the game's menu, with a key that has no depth, and with **A light press is quiet** turned off.
- The number of steps doesn't change. They go by the legs, which have one pace each for running, walking and crouching.

If you can't change the other mod, it may have a function that this one can wrap. `MODS`, at the top of
[`hall_keys_stealth.script`](../gamedata/scripts/hall_keys_stealth.script), has a line for each: its script, the
function, and what becomes of its answer. When the other mod first asks, the game's log says
`[Hall Effect Keys] slower is quieter in` and its name.

### Who gets it

"Read" means that the code was read and a stand-in is in the tests, but that nobody has tried it in the game. How far
steps are heard was measured in GAMMA, with a stalker and a dog as the listeners.

| | What it goes by |
|---|---|
| **Being seen**: the game, Stealth Overhaul (a part of GAMMA) and its variants | the player's real speed, which the engine hands them. Nothing to do here |
| **Being heard**: the game's own steps, Modded Exes from 2026.12.19 on | each step carries as far as `loudness()` leaves of it. In GAMMA that is 30 m at most; the base game's steps carry 5 to 15 m, so there it begins to count further down. The engine tells only creatures within that distance times the step's volume, plus their own size: some 2 m for a stalker, less than 1 for a dog. In GAMMA that makes about 23 m for a run, 7 for a walk and 4 for a crouch, and a meter less for a dog |
| the same with older Modded Exes | a script can't make a step quieter there, only silent. It is silent once no creature could hear one that quiet: in a crouch, below about 28 % of its speed |
| **Extended MovementSFX** (a part of GAMMA) | steps, clothes and gear are softer in the player's own ears. Creatures don't hear what a script plays |
| **Stealth Overhaul Reworked** | its noise radius shrinks with `loudness()`. Read |
| **AlifeTactics** | running, walking or crouching, not the depth. If Stealth Overhaul Reworked leaves steps to it, turn off **Movement noise** in AlifeTactics to have them by depth. Read |
| **INVERNO's** snow | it plays steps of its own there, by running, walking or crouching. Creatures don't hear them |

A mod that uses `set_sound_ai_range` for all steps can do so: this one listens in, takes a light step's share of it, and puts
it back. It has to be set after this mod has started, so in `actor_on_first_update` or later.

## Head Look

[Head Look](https://github.com/devinhorowitz/Head-Look) leans the player by the tilt of the head. It uses the same keys and
the same number, so the two have agreed on this:

- **While a finger is on a lean key, the number is this mod's.** Head Look then only says how far the head would lean,
  with `head_look_lean.wish()`: from -1, left, to 1, right. To the same side the further of the two counts. To the
  other side the finger wins.
- **When the finger lets go** and the head still leans, Head Look holds the key from the next frame on. This mod gives the
  number back in that key's first event.
- **Before it takes the number**, this mod calls `head_look_lean.pressed(actor, dik)`, and Head Look gives it back if it
  still has it. That happens after a press that no script heard of, as in the game's menu. Two calls must do no harm.
- **A light press has to be a walk for the game.** Head Look begins no lean while the player runs, and it goes by the
  walking state, 32, that this mod's walk key makes.
- **A sprint wins over a lean** from Head Look 0.3.1 on: it keeps the lean keys from the game meanwhile, also one under a finger.
  This mod doesn't hear of that key then, so it gives the number back, and takes it again when the key is back.
- **A step of the body** comes with Head Look 1.0.0, where it is off by default: who shifts their body steps out that way, as far
  as they shift, and back when they do. Head Look holds the movement keys and the walk key for that, and the walking speed is
  its own from its update to its next one. A finger on a movement key wins. A key that a script holds has no depth, so this mod
  leaves the speed as it finds it, in that frame and in the one after. Otherwise the two would multiply, and the player would
  stay that slow.
- **The keys on the screen** show the head's lean as well: Head Look wraps `hall_keys_display.draw(depths, down, frame,
  goes, s, ...)` and hands in a table of its own, with `lean_left` and `lean_right`, and for as long as the player stands out
  there after a step, `left` and `right`. All of a lean, or the longest step, is at `s.full`. The other depths come through
  its `__index`, so the display reads them by name and never with `pairs`. The keyboard's own depths come once more behind the
  dots. What a key lacks goes by those, and from 0.4.1 on a key that a finger presses shows its own, whatever the table says.
- **Each works without the other, and with any version of it.** So neither relies on a function being there.

`tools/test_head_look.py` plays all of that with a short stand-in, and with Head Look's real scripts if a clone of it lies
beside this one. On GitHub they always do. If any of this has to change, it has to change in both.
