# Hall Effect Keys

Walk, lean, crouch and jump by how far you press a key, in S.T.A.L.K.E.R. Anomaly and GAMMA.

https://github.com/user-attachments/assets/2ec7325f-b704-47c5-bdbb-83e186492e6f

https://github.com/user-attachments/assets/e6ce910f-421c-4f2d-8d59-68cba8057c93

**Version 0.4.0.** Tried in GAMMA on a Keychron Q6 HE: walking, leaning, crouching and the wind-up jump work, and slow
steps reach stalkers and dogs from less far. Other keyboards haven't been tried yet, so please say how yours does.

New in it are [controllers](#playing-with-a-controller), and keyboards that [stop typing](#if-your-keyboard-stops-typing)
while they act as one. Only a script has tried these two in the game so far.

## What it does

A Hall effect keyboard knows how far down each key is. The game only knows pressed or not pressed.
This mod passes the depth on:

- **Walking:** a light press on W, A, S or D walks slowly and quietly. A deeper one walks faster, then runs.
  While you aim, the whole press goes from a creep to your full aiming speed.
- **Sneaking:** the slower you go, the less far your steps are heard, down to a crawl that hardly anyone
  notices. [Stealth mods](#stealth-mods) get it too.
- **Leaning:** the further you press the lean key, the further you lean.
- **Crouching:** the further you press the crouch key, the lower you go. Let it up and you come up with it.
- **Jumping, if you turn it on:** the space bar winds up, and your view sinks as you press it. Let go suddenly
  and you jump, higher the deeper and faster it was. Let go slowly and you only stand up.
- **Your keys on the screen** fill up as you press them, so you see what the game gets.
- **[With a controller](#playing-with-a-controller)**, the further you push the left stick, the faster you walk.

Your keyboard and mouse keep working as before. A key that sends no depth behaves the way it always did.

## Will my keyboard work?

It has to act as an Xbox controller **while it still types**. To find out before you install anything, download
the [latest release](https://github.com/devinhorowitz/Hall-Effect-Keys/releases/latest), unpack it, and open
`key-check.html` in Chrome or Edge. The check takes about a minute. It looks only at W, A, S, D, Q, E, Left Ctrl
and game controllers, and it sends nothing.

Does yours stop typing in that mode? The mod can [press the game's keys for it](#if-your-keyboard-stops-typing).

| Keyboard | Letters and depth together | Tried in the game |
|---|---|---|
| Keychron Q6 HE | yes | yes, version 0.4.0 |

Please [send a keyboard report](https://github.com/devinhorowitz/Hall-Effect-Keys/issues/new?template=keyboard.yml),
whatever the result.

## Setting up the keyboard

In your keyboard's software, put each of these keys on a stick direction or trigger of its own, and let
them keep typing. This is the usual way:

| Key | Control |
|---|---|
| W, S | left stick up, down |
| A, D | left stick left, right |
| Q, E | right stick left, right |
| Left Ctrl | left trigger |
| Space, only for the wind-up jump | right trigger |

Let each of them act after about half a millimeter. The game moves only once the letter arrives, so with
a late letter there is no light press.

Any other layout works as well: the mod sees which control moves when you press a key. If it gets one wrong,
choose it on the mod's options page. Two keys on opposite sides of a stick hide each other, and only the deeper one
counts, so don't pair two that you press together. If you play with other keys, put those on the controls: the mod
goes by the keys set in the game.

**On a Keychron:** open the [Keychron Launcher](https://launcher.keychron.com), then HE Mode, then Gamepad
Analog. Pick a key on the drawing and the control below it. Turn on **XBox Mode** and **Enable or disable
keyboard keys**; these two count for the whole keyboard. The controls and the actuation points belong to one
profile, which has to be the active one while you play. Profile 3 is meant for it: **fn + P + C** switches to
it, **fn + P + Z** back to profile 1.

### If your keyboard stops typing

Some keyboards send no letters while they act as a controller. Then the mod can press the game's keys for you: in its
options, under **Xbox controller mode**, set **Device** to **Keyboard that doesn't type**. Nobody has tried it with such a
keyboard yet, so please [say how it goes](https://github.com/devinhorowitz/Hall-Effect-Keys/issues/new?template=keyboard.yml).

Without the letters the mod can't see which key is on which control. So use the layout above, or choose your own controls
on that page. The jump key always has to be chosen there, unless it still types. A press counts from a tenth of the way
down.

## Playing with a controller

The left stick can walk you, slowly or fast, while Steam Input goes on turning your buttons into keys. Nobody has tried
it with a real controller yet, so please [say how it goes](https://github.com/devinhorowitz/Hall-Effect-Keys/issues/new).

1. In your Steam Input layout, set the left stick to **Joystick**. Leave the rest as it is: buttons that type, and the
   right stick as your mouse.
2. In the mod's options, under **Xbox controller mode**, set **Device** to **Controller**.

The mod presses W, A, S and D for you, in eight directions. Your buttons lean, crouch and jump as before, without a
depth. On the same page you can choose a trigger for one of these instead.

For the whole game on a controller, menus included, take
[Gamepad At Your Service](https://github.com/oesoy1/G.A.Y.S.-Supports-All-Exes). Its stick walks at any speed too, so
use one or the other.

## Installing

You need the [Modded Exes](https://github.com/themrdemonized/xray-monolith) and
[MCM](https://www.moddb.com/mods/stalker-anomaly/addons/anomaly-mod-configuration-menu). GAMMA has both.

1. Download the ZIP of the [latest release](https://github.com/devinhorowitz/Hall-Effect-Keys/releases/latest).
2. Install the ZIP in Mod Organizer like any other mod, and turn it on.
3. Start the game. Your keys are at the bottom of the screen.

The options are under Mod Configuration, Hall Effect Keys. The mod is in English and Russian.

## Trying out your keys

- **The filling** is how far a key is pressed. A **bright edge** means the game has the key press.
- **The upper marks** on a key are where a press counts as full, **the lower ones** where you start to run.
  Both are sliders in the options, so you can set them to suit your fingers.
- **The number** is your real speed.
- **Above the keys** you can read what is missing:

| It says | What to do |
|---|---|
| no key depth, the game sees no Xbox controller | Turn on the keyboard's controller mode. On a Keychron: **XBox Mode**. With a controller: start the game from Steam, with the left stick on **Joystick**. |
| a key press, but no depth | Put that key on a control, and make that profile the active one. |
| its depth, but no key press | Let the keyboard type in controller mode. On a Keychron: **Enable or disable keyboard keys**. If yours can't, or with a controller, choose it under **Device**. |

When everything works, turn the keys off with **Show the keys**, or leave them on for a video.
**Show the values on screen** adds the exact numbers. It also writes to the game's log how fast you really
move and how far you lean, which helps when you report a problem.

## Good to know

- **Crouching:** the crouch key is no toggle while it follows your finger, so hold it to stay down. Some mods'
  hotkeys don't react while Ctrl is down; if that is in your way, crouch with another key. Only your view moves:
  for the game, and for whoever shoots at you, you are as tall as in its own crouch. Under a low ceiling the
  view stays lower.
- **Low crouch** works as before, with your walk key.
- **The walk key:** a light press is quiet because the game sees it as walking. If you have no walk key,
  the mod gives that action a hidden one (`kCUSTOM77`, which no keyboard can send) while you play, and
  takes it away when you leave.
- **The wind-up jump and Ledge Grabbing:** in front of a ledge that you could climb, the space bar climbs or
  jumps at once, as always. If you press it in the air, it still grabs a ledge.
- **How slow the lightest press is** is up to you: **Slowest walk**, **Slowest while aiming** and **Slowest while
  crouched** go down to 5 %.

## Beside other mods

**[Head Look](https://github.com/devinhorowitz/Head-Look)** turns your view with a head tracker and leans you when you
tilt your head. The two are made to work together: lean with your head, the key or both. To the same side the
further of the two counts, to the other side the key wins. Your keys on the screen show the head's lean too.

**DLAC** and **Dynamic Leans And Crouch** keep leaning and crouching to themselves; walking is still by depth.

### Stealth mods

This is no stealth mod. It gives fine control to the game and to the mods that decide who notices you:

- **Being seen** goes by your real speed, in the game and in Stealth Overhaul, which GAMMA has. So the slower you go, the
  longer it takes to spot you.
- **Being heard:** each step carries less far the slower you go, for stalkers and mutants. In GAMMA, a dog hears a full
  walk from about 6 m, the lightest one or a full crouch from about 3, and the slowest crawl not even from 1. By the game's
  code, most bigger mutants hear you from a meter or so farther. This takes the Modded Exes from 2026.12.19 on. With older
  ones, and GAMMA still comes with some from November, only a slow crawl is silent, and any other step is as loud as the
  game's walk, run or crouch.
- **In your own ears,** Extended MovementSFX, which GAMMA has, plays your steps and gear softer.
- **[Stealth Overhaul Reworked](https://github.com/Alex-leon1594/Stealth_Overhaul_Reworked)** has you heard
  less far the slower you go. That comes from reading its code, so please say if it doesn't.

Any other mod can take this in with one line: [Beside other mods](docs/OTHER-MODS.md) shows it, and what else this one
touches.

## How it works

The game never looks at controllers, but its scripts can. The mod reads the depth with Windows' own XInput
library, and scales the game's walking speed, lean angle, eye height and jump while a key is down. Where no letters
come with the depth, it can press the game's keys as well. It is made of scripts, a few lines of config and five small
pictures: no DLL, and no game file is replaced.

## Taking part

Fork it, change it, send a pull request. Each way of reading a keyboard is a small file of its own, so you
can add yours without touching the rest: [Adding a keyboard](docs/ADD-A-KEYBOARD.md) shows how, and how to
run the tests without the game. If your mod moves the player too, or listens for them, see
[Beside other mods](docs/OTHER-MODS.md).

## Credits

[Dynamic Leans And Crouch](https://github.com/Verdatim25/Dynamic-Leans-And-Crouch) by Verdatim and
[DLAC](https://github.com/NotifyDeadCushion/Dynamic-Lean-and-Crouch) by Boeker showed that lean and
crouch can be set in fine steps.

## License

[MIT](LICENSE)
