# Hall Effect Keys

Walk, lean and crouch by how far you press a key, in S.T.A.L.K.E.R. Anomaly and GAMMA.

**In development. There is nothing to install yet.** The first build will show up under Releases.

## What it will do

A Hall effect keyboard knows how far down each key is. The game only knows pressed or not pressed.
This mod passes the depth on:

- **Walking:** a light press on W, A, S or D walks slowly, a full press runs.
- **Leaning:** the further you press the lean key, the further you lean.
- **Crouching:** the further you press the crouch key, the lower you go.

Your keyboard and mouse keep working as before. A key that sends no depth behaves the way it always did.

## How it works

Some of these keyboards can report keys as the sticks and triggers of an Xbox controller while they
still type. The game never looks at controllers, but its scripts can. The mod reads the values with
Windows' own XInput library and adjusts the game's walking speed, lean angle and crouch height. It is
made of scripts only: no DLL to install, no changed game files.

It needs the [Modded Exes](https://github.com/themrdemonized/xray-monolith), which GAMMA already has.

## Keyboards

It is being built on a Keychron Q6 HE. Others that can act as an Xbox controller should be able to
work too, but nobody has tried one yet. If you own one,
[open an issue](https://github.com/devinhorowitz/Hall-Effect-Keys/issues) with its name, and say
whether its keys still type while it acts as a controller.

## Taking part

Fork it, change it, send a pull request. Support for each kind of keyboard will sit in a small file of
its own, so you can add yours without touching the rest.

## Credits

[Dynamic Leans And Crouch](https://github.com/Verdatim25/Dynamic-Leans-And-Crouch) by Verdatim and
[DLAC](https://github.com/NotifyDeadCushion/Dynamic-Lean-and-Crouch) by Boeker showed that lean and
crouch can be set in fine steps.

## License

[MIT](LICENSE)
