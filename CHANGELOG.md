# Changelog

## 0.2.0 — 2026-12-24

**Not tried in the game yet.** 0.1.0 was, on a Keychron Q6 HE.

- **Your keys on the screen**, filled as far as you press them, with your real speed. They are there as soon as
  the mod is installed, so you can try out your keyboard at once, and one switch turns them off. Marks show where
  running begins and where a press counts as full, and a line above the keys says what a keyboard leaves out.
- **Crouching follows the key both ways**, from standing to a full crouch and back, without a toggle.
- **While you aim**, lean or crouch, your speed follows the whole press and starts lower.
- **Wind-up jump**, off until you turn it on: your view sinks as you press the space bar, and letting go suddenly
  is the jump. Ledge Grabbing still climbs with it.
- Fixed: after a finger had rested on a key, light presses could count as full ones.
- Fixed: a quick press that ended just below the line ran, and a slow one walked.
- Fixed: a key whose depth comes a little after its letter wasn't recognized while another key was down.
- The options that help with a new keyboard are now at the top of the page.

## 0.1.0 — 2026-12-24

The first build. Tried in GAMMA on a Keychron Q6 HE.

- Walking speed, lean angle and crouch height follow how far a key is pressed.
- Reads keyboards that act as an Xbox controller while they still type, and sees by itself which control
  each key is on.
- Options in MCM, in English and Russian. One shows the values on screen and writes them to the game's log.
- `key-check.html` shows whether a keyboard sends letters and depth at the same time.
