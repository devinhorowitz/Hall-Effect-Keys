# Adding a keyboard

The mod gets the depth of the keys from **readers**. A reader is one script file that knows one way of
reading a keyboard. The first one,
[`hall_keys_xinput_mcm.script`](../gamedata/scripts/hall_keys_xinput_mcm.script), reads keyboards that
act as an Xbox controller while they still type.

## Your keyboard may work already

Open [`key-check.html`](../key-check.html) in Chrome or Edge and follow it. If letters and depth arrive
together, no new reader is needed. Put your keys on the controls listed in the
[README](../README.md#setting-up-the-keyboard), or pick your own controls on the mod's options page.
Then [send a keyboard report](https://github.com/devinhorowitz/Hall-Effect-Keys/issues/new?template=keyboard.yml),
so others can find it on the list.

## Writing a reader

This is a whole reader. Save it as `gamedata/scripts/hall_keys_<name>.script`:

```lua
local reader = { name = "my keyboard" }                 -- a few words for the log

function reader.poll(depths, held)
    local keys = read_my_keyboard()                     -- your part
    if not keys then return false end                   -- the keyboard isn't there
    depths.forward, depths.back, depths.left, depths.right = keys.W, keys.S, keys.A, keys.D
    depths.lean_left, depths.lean_right = keys.Q, keys.E
    depths.crouch = keys.Ctrl
    return true
end

function on_game_start()
    if hall_keys and hall_keys.add_reader then hall_keys.add_reader(reader) end
end
```

What `poll` has to do:

- Put how far each key is down into `depths`, from 0 (up) to 1 (all the way). Leave out a key whose depth
  you don't know: it then works as it does without the mod.
- Return `true` if the keyboard is there, `false` if it isn't. After a `false` it is asked again two
  seconds later.
- Be quick. It is called once per frame while one of the seven keys is down, and about once a second
  while none is.

`held` names the key that is down right now, by its name in `depths`. It is `nil` while none is, so the
values you see then are those of a keyboard at rest. Most readers don't need it.

A reader never presses keys. The game moves because the letter is down; the depth only says how far. So
the keyboard has to keep typing while it reports depth.

If a reader has an error, one line goes to the game's log and the reader is left out until the next load.

Readers are asked in the order of their file names, and the first one that finds its keyboard is used. Any
gamepad counts as an Xbox controller, so pick a name that comes before `hall_keys_xinput`.

The game runs LuaJIT 2.0. A reader can call a Windows library through `ffi`; the Xbox reader shows how.
Use only libraries that come with Windows or with the keyboard's own software: this mod ships no DLLs.

## Options of its own

A script whose name ends in `mcm` can have an options page. Copy `on_mcm_load` from the end of the Xbox
reader. Its texts go into both files under `gamedata/configs/text`; if you don't speak Russian, put the
English text into the Russian file. Save both as Windows-1251.

## Testing

The tests need Python and no game. They run the mod's scripts in a pretend one that moves the player by the
engine's own rules:

```
pip install lupa
python tools/test_walk.py
python tools/test_lean_crouch.py
python tools/test_reader.py
python tools/test_options.py
python tools/mutants.py
```

The last one runs them all against broken copies of the scripts, to show that they can fail. If you change
the scripts, add a test, and a broken copy that it catches.

In the game, turn on **Show the values on screen** in the mod's options to see what your reader reports.

## Sending it in

Open a pull request, and say which keyboard you tested and how.
