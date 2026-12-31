# Adding a keyboard

The mod gets the depth of the keys from **readers**. A reader is one script file that knows one way of
reading a keyboard. The first one,
[`hall_keys_xinput_mcm.script`](../gamedata/scripts/hall_keys_xinput_mcm.script), reads keyboards that
act as an Xbox controller, and controllers.

## Your keyboard may work already

Open [`key-check.html`](../key-check.html) in Chrome or Edge and follow it. If letters and depth arrive
together, no new reader is needed: set the keyboard up as the
[README](../README.md#setting-up-the-keyboard) says. Nor is it if only the depth arrives:
[choose that in the options](../README.md#if-your-keyboard-stops-typing).
Then [send a keyboard report](https://github.com/devinhorowitz/Hall-Effect-Keys/issues/new?template=keyboard.yml),
so others can find it on the list.

## Writing a reader

This is a whole reader. Save it as `gamedata/scripts/hall_keys_<name>.script`:

```lua
local reader = { name = "my keyboard" }                 -- a few words for the log

function reader.poll(depths, held, fingers)
    local keys = read_my_keyboard()                     -- your part
    if not keys then return false end                   -- the keyboard isn't there
    depths.forward, depths.back, depths.left, depths.right = keys.W, keys.S, keys.A, keys.D
    depths.lean_left, depths.lean_right = keys.Q, keys.E
    depths.crouch, depths.jump = keys.Ctrl, keys.Space
    return true
end

function on_game_start()
    if hall_keys and hall_keys.add_reader then hall_keys.add_reader(reader) end
end
```

What `poll` has to do:

- Put how far each key is down into `depths`, from 0 (up) to 1 (all the way). Leave out a key whose depth
  you never know: it then works as it does without the mod. (Only the first wind-up jump waits for a depth, for 0.15 s.)
- If one key can hide another, as two keys on opposite sides of a stick do, give the hidden one minus the depth
  of the deeper. It then counts as it did before, but no deeper than that.
- Return `true` if the keyboard is there, `false` if it isn't. After a `false` it is asked again two
  seconds later.
- Be quick. It is called once per frame while one of the eight keys is down, once more while the keys are on the
  screen, and about once a second otherwise.

Most readers need no more than that. One that has to find out which key is which gets two hints. `held` is a key
whose letter is down, by its name in `depths`, and the newest one when a key was just pressed. It is `nil` while none is
down; even then a finger may rest on a key. `fingers` has all the keys whose letters are down: `fingers.crouch` is `true`
while the crouch key is. If `held` isn't one of them, the letters are not known for this very moment. A depth can be there
before its letter then, so leave it for the next time to find out whose it is. A key that another mod holds down by script
is in neither. If something is pressed and the reader can't tell which key it is, it puts that depth into `depths.other`,
so the keys on the screen don't say that a depth is missing.

A reader never presses keys. The game moves because the letter is down; the depth only says how far.

If a reader has an error, one line goes to the game's log and the reader is left out until the next load.

Readers are asked in the order of their file names, and the first one that finds its keyboard is used. Any
gamepad counts as an Xbox controller, so pick a name that comes before `hall_keys_xinput`.

The game runs LuaJIT 2.0. A reader can call a Windows library through `ffi`; the Xbox reader shows how.
Use only libraries that come with Windows or with the keyboard's own software: this mod ships no DLLs.

## A keyboard that doesn't type

If no letters come with the depths, set `reader.presses = true`. Then the mod presses the game's keys: each one when its
depth reaches 0.1, until it is below 0.05. For the game and for other mods that is a key like any other. It changes this
for the reader:

- It has to know by itself which key is which: `held` and `fingers` are no help.
- Of two keys that hide each other only the deeper can be down. Leave out the hidden one, or it stays pressed.
- It is called in every frame.

If it isn't a keyboard at all, set `reader.gamepad = true` too. Then a letter without a depth is nothing to complain about
on the screen. Both can change while the game runs, for an option of yours.

## Options of its own

A script whose name ends in `mcm` can have an options page. Copy `on_mcm_load` from the end of the Xbox
reader. Its texts go into both files under `gamedata/configs/text`; if you don't speak Russian, put the
English text into the Russian file. Save both as Windows-1251.

## Testing

The tests need Python and no game. They run the mod's scripts in a pretend one that moves the player by the
engine's own rules:

```
pip install lupa
python tools/build.py
python tools/mutants.py
```

The first runs every `tools/test_*.py`, each of which also runs on its own. The second runs them against broken
copies of the scripts, to show that they can fail. If you change the scripts, add a test, and a broken copy that
it catches. `key-check.html` has tests of its own: `tools/test_key_check.html` says how to run them.

In the game, the keys on the screen show what your reader reports, and say so if a key's depth or its letter is
missing. **Show the values on screen** in the mod's options adds the numbers.

## Sending it in

Open a pull request, and say which keyboard you tested and how.
