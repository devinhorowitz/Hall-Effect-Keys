# Changelog

## 0.4.1 — in development

Not tried in the game yet.

- Fixed: with Head Look 1.0.0 and its option **Shift your body to step out**, the keys on the screen hid how far you press
  A or D while you were shifted to a side. You walked as you should; only the picture was off.

## 0.4.0 — 2026-12-31

Tried in GAMMA, on the normal Modded Exes and on Immersive Bodycam's engine, by a script that stood in for the keyboard and
the controller. A keyboard that doesn't type and a stick moved the player just as typed keys did: speeds within one percent,
leans within half a degree, the same crouches and jumps, and nothing stuck after a pause, the inventory or the game's menu.
A player with an Xbox controller says it works perfectly. Not tried yet: a real keyboard that doesn't type.

- **For keyboards that stop typing** while they act as a controller: choose **Keyboard that doesn't type** under **Device**
  in the options, and the mod presses the game's keys for you. Until now such a keyboard only filled the keys on the screen.
- **For controllers:** with **Controller** chosen there, the left stick walks you, faster the further you push it. It needs
  something that turns your buttons into keys, such as Steam Input. The [README](README.md#playing-with-a-controller) shows
  how to set that up.
- **The line above the keys** says it when the game sees no Xbox controller at all, and where to choose your device when a
  depth comes without its key press.
- Fixed: if you held the crouch key while you got into a car or to a mounted gun, you were still crouched when you left it.
- Fixed: pressing the crouch key and the inventory key at the same moment could turn your crouch toggle off for good, with
  FDDA's own backpack animation. GAMMA has FDDA Redone in its place, which leaves the toggle alone there.

## 0.3.0 — 2026-12-30

Tried in GAMMA on a Keychron Q6 HE: crouching and the wind-up jump follow their keys. Then a script played the keys'
depths in the game and measured what came of them. Speeds, lean angles, eye heights and jumps were as set, and slow
steps reached a stalker and a dog from less far. How other mutants hear them comes from the game's code and files.

- **The slower, the quieter.** Until now a light press was as quiet as the walk key, however light it was. Now your
  steps are heard less far the slower you go, by stalkers and mutants, down to a crawl that hardly anyone notices. This
  takes the Modded Exes from 2026.12.19 on; with older ones only a slow crawl is silent. Extended MovementSFX, which GAMMA
  has, plays your steps softer in your own ears, and Stealth Overhaul Reworked has you heard less far.
- **Any other mod** can take that in with one line. [docs/OTHER-MODS.md](docs/OTHER-MODS.md) has it, and says what this mod
  touches and when.
- **A slower crawl.** Crouching has a slider of its own for the lightest press, at 15 %. It was 30, together with aiming.
- **Made for [Head Look](https://github.com/devinhorowitz/Head-Look)**, which leans you when you tilt your head: lean with
  the head, the key or both. Before, a lean by the head could give E the depth of the space bar.
- **The mod finds your keys' controls more surely**, on any layout, and no longer looks for them again after you change
  an option.
- **The wind-up jump comes a little sooner** after you let go, and a sudden one is always a whole jump.
- Fixed: the first jump after a save loads could be the game's normal one, without the wind-up.
- Fixed: in scenes where the game takes no keys, the line above the keys could say that one of them lacks its letter.
- Fixed: a wind-up that you let go of in a pause or in the game's menu became a jump when you came back.
- Fixed: while you held the crouch key, the game's menu found your crouch toggle turned off and could save it like that.
- Fixed: the wind-up jump let go of a car's handbrake. In cars and at mounted guns the mod now leaves the keys alone.
- Fixed: light steps were loud for more than a second after a crouch with a key that sends no depth.
- Fixed: a crouch key pressed in the game's menu or during a long fall could make a low crouch, and so could a toggled
  crouch after a fall from a ladder.

## 0.2.0 — 2026-12-24

Tried in GAMMA on a Keychron Q6 HE.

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
