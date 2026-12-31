# For Claude Code

Hall Effect Keys is a mod for S.T.A.L.K.E.R. Anomaly and GAMMA: how far a key is pressed decides how fast the player walks,
how far they lean, how low they crouch and how high they jump. The [README](README.md) says what players see.

## Start here

1. `pip install lupa`, then `python tools/build.py`. Every test should pass. They run the real scripts in a pretend game.
2. Read [docs/OTHER-MODS.md](docs/OTHER-MODS.md): what the mod changes in the game, and when. The first lines of each script in
   `gamedata/scripts` say what that one is for.
3. After a change: `python tools/mutants.py` breaks the scripts in about 400 ways and sees whether the tests notice, and
   `python tools/test_random.py 1000 5000` plays a thousand random games, from number 5000 on. A problem names its game,
   so it can be played again.

## Head Look is the other half

[Head Look](https://github.com/devinhorowitz/Head-Look) by the same owner leans the player by the tilt of the head, with the same
keys and the same numbers. The two are developed side by side, and docs/OTHER-MODS.md has what they agreed on. Before
you change anything about leaning, the walking speed, the walk key, how a finger is told from a script, or what
`hall_keys_display.draw` gets:

- Put a clone of Head Look beside this one. `tools/test_head_look.py` and the random games then run its real scripts. On
  GitHub they always do.
- See in its `gamedata/scripts/head_look_lean.script`, `head_look_compat.script` and, from its 1.0.0 on, `head_look_step.script`
  what it counts on.
- What has to change in the agreement changes in both, and any older version of either has to go on working with the newest
  of the other.

## Rules

- When the game shows that the pretend game is wrong, fix the pretend game first, so that a test fails, then the mod.
  `tools/pretend_game.lua` follows the engine's source, https://github.com/themrdemonized/xray-monolith.
- In every frame the engine updates the player first and then hands on the keys, both at the same `time_global()`. With
  `mt_schedulerRT 1` it is the other way around. Whatever tells one frame from the next has to work both ways: `W.frame`
  in the pretend game plays either. What is given to `level.add_call` comes after the keys and before the next update,
  either way. The keys that this mod presses for a controller do too, so that nothing can tell them from a keyboard's.
- A new rule in the scripts needs a test, and a broken copy in that test's `MUTANTS` that it catches.
- An error of ours must never reach the game, and we never catch or cause one of another mod: callbacks go through
  `guarded`, and key presses for the game through `later`.
- What is changed for a frame is put back in that frame, and the rest as soon as the key is up and the player is upright. So
  other mods find the game's own values.
- MCM saves every option. A new default doesn't reach anyone who has saved the old one.
- Game scripts and texts are in windows-1251. Keep English and Russian in step.
- No DLLs, no game file replaced, and nothing copied from another mod or from the engine.
- A change that players notice goes into CHANGELOG.md, under the `VERSION` in `hall_keys.script`. Say what was tried in the game,
  on which keyboard, and what wasn't.
- **Ask the owner first** before a release, a post, or an issue or a pull request in someone else's repository.
