<div align="center">

<img src="apps/pistachio-drop/icons/hicolor/scalable/apps/io.github.lwb89dev.PistachioDrop.svg" width="120" alt="A pistachio">

# pistachioOS

**Turn on. Pick a game. Play.**

A retro gaming Linux for the first Nintendo Switch.

`#staypistachio`

</div>

---

pistachioOS turns a first-generation Nintendo Switch into a dedicated retro console. It starts straight into your game list and you drive it with the Joy-Cons. No desktop in sight.

It should feel like a console that happens to run Linux, not like a computer squeezed into one.

> **Status: work in progress.** It runs every day on one real Switch, but there is no ready-made image to flash yet. Installing it today means being comfortable with Hekate and a terminal.

## What works today

- **Boots into the game list.** [ES-DE](https://gitlab.com/es-de/emulationstation-de) is the main screen. Close a game and you are back in the list.
- **Has its own look.** Twelve colour schemes, light and dark, two of them with pixel art backgrounds, and pistachioOS boot screens from Hekate to the game list.
- **Feels like a console.** Joy-Cons, touch and volume keys work. A short press of Power suspends, a long one turns it off.
- **Has a safety net.** If the main screen fails, RetroArch opens. If that fails too, the original desktop comes back.
- **Stays light.** The first RetroArch-only session used 648 MiB of RAM, against 1742 MiB with the desktop.

| System | Emulator core | State |
|---|---|---|
| Game Boy Advance | mGBA | Played on the console |
| Game Boy, Game Boy Color | Gambatte | Installed, not tested yet |
| Super Nintendo | Snes9x | Installed, not tested yet |
| Mega Drive, Master System, Game Gear | Genesis Plus GX | Installed, not tested yet |
| NES | Nestopia | Installed, but the game list does not select it yet |

## Pistachio Drop

<img src="docs/images/pistachio-drop.png" width="380" align="right" alt="The Pistachio Drop window after copying two games">

The companion app for Linux PCs. Drag the dumps of your own cartridges into the window, press one button, and they show up on the console.

- Finds the Switch on your home network
- Recognises which console each game belongs to
- Looks for the cover art, and lets you turn that off
- Checks every copy, and asks before replacing anything
- Starts a Switch in RCM mode over USB, with the latest official Hekate (needs [fusee-launcher](https://github.com/Smeat/fusee-launcher); not tested on a real console yet)

**[Download it from Releases](https://github.com/Lwb89dev/pistachioOS/releases)**, or read [how it works](apps/pistachio-drop/README.md) (in Italian). The app itself is in Italian for now.

<br clear="right">

## What you need

- A **first-generation Switch** (Erista, Tegra X1 T210) that can start in RCM mode. Later models are not supported.
- [Hekate](https://github.com/CTCaer/hekate) and [Switchroot L4T Ubuntu Noble 24.04](https://wiki.switchroot.org/) on a microSD card.
- A full backup of the card and of the internal storage, made before anything else.

## Installing it

With Switchroot Ubuntu running and this repository copied to the console:

1. On a PC with podman and qemu, build the game list package: `build/es-de/build.sh`. Copy the `.deb` from `tools/out/` into a `packages/` folder next to `build/` on the console. Without it, RetroArch is the main screen.
2. On the Switch, run `sudo bash build/scripts/install-session.sh install`.
3. Optional: `sudo bash build/scripts/install-splash.sh install` replaces the Ubuntu boot screens. It only swaps pictures and keeps a copy of the original Hekate logo on the card.
4. Restart. Games live in `/userdata/roms/`, one folder per system.

Changed your mind? `sudo bash build/scripts/install-session.sh uninstall` gives the desktop back and keeps your games and saves. `install-splash.sh uninstall` brings the Ubuntu boot screens back.

## House rules

- **The internal storage is never written.** pistachioOS lives on the microSD card, and the original system stays where it is.
- **No accounts, no telemetry.** Games run offline. Only Pistachio Drop goes online, on the PC: for covers, which you can turn off, and to check for a new Hekate when it opens.
- **Measured, not promised.** A system counts as working only after it has been played on the console.

## What is next

- A security review of the console and of Pistachio Drop
- NES fixed, then more systems
- More of an original look: icons and sounds
- A ready-made image, `0.1.0-alpha`

The [project diary](process.md) (in Italian) follows every step. For the technical side, see the [hardware tests](docs/HARDWARE_TESTS.md) and the [feasibility report](docs/FEASIBILITY_REPORT.md).

## What is in this repository

| Folder | Contents |
|---|---|
| `apps/` | Pistachio Drop |
| `assets/` | Logo, boot screen and theme pictures |
| `build/` | Scripts that build, install and package everything |
| `configs/` | What makes the console a console: session, controls, emulators, colours |
| `docs/` | Tests and research |

## Games and legal

pistachioOS contains no games, BIOS files or console keys, and does not help you find them. Bring dumps of cartridges you own.

This is an independent hobby project, not affiliated with or endorsed by Nintendo or Sega. Names of consoles belong to their owners. Modifying a console carries risks: you do it at your own.

## Thanks

To [Switchroot](https://wiki.switchroot.org/), [Hekate](https://github.com/CTCaer/hekate), [ES-DE](https://gitlab.com/es-de/emulationstation-de), [RetroArch and libretro](https://www.libretro.com/), and everyone who writes emulators. pistachioOS stands on their work.

The code here is released under the [MIT license](LICENSE). ES-DE's Modern theme, which the current look is built from, is CC BY-NC-SA and is not included.

---

<div align="center">

**#staypistachio** 💚

</div>
