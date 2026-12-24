# Hall Effect Keys

Walk, lean and crouch by how far you press a key, in S.T.A.L.K.E.R. Anomaly and GAMMA.

**First build, 0.1.0. It passes its own tests but has not been tried in the game yet.** If you want
something finished, wait for the first release.

## What it does

A Hall effect keyboard knows how far down each key is. The game only knows pressed or not pressed.
This mod passes the depth on:

- **Walking:** a light press on W, A, S or D walks slowly and quietly. A deeper one walks faster, then runs.
- **Leaning:** the further you press the lean key, the further you lean.
- **Crouching:** the further you press the crouch key, the lower you go. With toggle crouch you stay at
  the height you pressed.

Your keyboard and mouse keep working as before. A key that sends no depth behaves the way it always did.

## Will my keyboard work?

It has to act as an Xbox controller **while it still types**. To find out, download this repository
(**Code**, then **Download ZIP**), unpack it, and open `key-check.html` in Chrome or Edge. The check takes
about a minute. It looks only at W, A, S, D, Q, E, Left Ctrl and game controllers, and it sends nothing.

| Keyboard | Letters and depth together |
|---|---|
| Keychron Q6 HE | being tested |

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

Let each of them act after about half a millimeter. The game moves only once the letter arrives, so with
a late letter there is no light press.

A key can also be on another control that none of these has: the mod sees which one moves when you press
it. If it gets one wrong, choose it on the mod's options page. If you play with other keys, put those on the
controls: the mod goes by the keys set in the game.

**On a Keychron:** open the [Keychron Launcher](https://launcher.keychron.com), then HE Mode, then Gamepad
Analog. Pick a key on the drawing and the control below it. Turn on **XBox Mode** and **Enable or disable
keyboard keys**; these two count for the whole keyboard. The controls and the actuation points belong to one
profile, which has to be the active one while you play. Profile 3 is meant for it: **fn + P + C** switches to
it, **fn + P + Z** back to profile 1.

## Installing

You need the [Modded Exes](https://github.com/themrdemonized/xray-monolith) and
[MCM](https://www.moddb.com/mods/stalker-anomaly/addons/anomaly-mod-configuration-menu). GAMMA has both.

1. Download this repository as a ZIP (**Code**, then **Download ZIP**).
2. Install the ZIP in Mod Organizer like any other mod, and turn it on.
3. In the game, the options are under Mod Configuration, Hall Effect Keys. **Show the values on screen**
   there tells you what arrives. It also writes to the game's log how fast you really move and how far you
   lean, which helps when you report a problem.

## Good to know

- **The walk key:** a light press is quiet because the game sees it as walking. If you have no walk key,
  the mod gives that action a hidden one (`kCUSTOM77`, which no keyboard can send) while you play, and
  takes it away when you leave.
- **Crouching:** only your view moves. For the game, and for whoever shoots at you, you are as tall as in
  its own crouch. Under a low ceiling the view stays lower.
- **Low crouch** works as before, with your walk key.
- **Other mods:** beside DLAC or Dynamic Leans And Crouch, leaning and crouching are left to them.

## How it works

The game never looks at controllers, but its scripts can. The mod reads the depth with Windows' own XInput
library, and scales the game's walking speed, lean angle and eye height while a key is down. It is made of
scripts and a few lines of config: no DLL, and no game file is replaced.

## Taking part

Fork it, change it, send a pull request. Each way of reading a keyboard is a small file of its own, so you
can add yours without touching the rest: [Adding a keyboard](docs/ADD-A-KEYBOARD.md) shows how, and how to
run the tests without the game.

## Credits

[Dynamic Leans And Crouch](https://github.com/Verdatim25/Dynamic-Leans-And-Crouch) by Verdatim and
[DLAC](https://github.com/NotifyDeadCushion/Dynamic-Lean-and-Crouch) by Boeker showed that lean and
crouch can be set in fine steps.

## License

[MIT](LICENSE)
