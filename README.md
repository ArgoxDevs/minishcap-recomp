# minishcap-recomp

*The Legend of Zelda: The Minish Cap* (GBA, USA) running natively on your PC, built from **your own ROM** with the
[`gba-recomp`](../gba-recomp) engine. This repository is the game: its profile, its launcher look and its scripts. It
contains no ROM and nothing derived from one. [Versión en español](README.es.md).

**Status: early.** The game boots, plays through the intro, the Minish Festival and the castle ceremony, saves to EEPROM and has sound and save
states; it has not been played to the end. See `plan.md`.

## Downloads

The [releases page](https://github.com/ArgoxDevs/minishcap-recomp/releases) has the **Android** APK only. There is **no Windows or Linux download yet**: for now you build
the package yourself, as described in [Building the package](#building-the-package) (Windows) and [Linux](#linux).

## Playing (Windows)

1. [Build the package](#building-the-package) and unzip it anywhere.
2. Double-click `gba-port.exe`, choose your `minishcap_usa.gba` once and press **Play**. The first time the game is
   prepared on your machine (a few seconds); after that it starts at once. Only the path of the ROM is remembered.
3. Saves go to `saves\` next to the program.

Dropping the ROM on `gba-port.exe` works too, and from a terminal: `gba-port.exe <rom.gba> [--no-launch]`.
The ROM must be the USA release (SHA-1 `b4bd50e4131b027c334547b4524e2dbbd4227130`).

Keys: arrows, `X` = A, `Z` = B, `A` = L, `S` = R, `Enter` = Start, `Backspace` = Select, `Tab` (held) = fast forward,
`F11` = full screen, `F5` / `F8` = save / load state (`1`-`9` pick the slot), `F12` = screenshot, `F1` / `Esc` = menu (language, video, sound, key and pad rebinding, save-state slots, rewind and the game's extras: fast text, fast transitions), `R` (held) = rewind.
Game controllers work too.

## Building the package

`powershell -File scripts\release.ps1` (needs Rust, the engine in `..\gba-recomp` and the `gcc` of MinGW-w64; players need none of them). The
launcher icon is drawn by `scripts\make_icon.py` (original art, nothing from the game).

## Linux

There is no `.tar.gz` to download yet (see [Downloads](#downloads)). Build it from source, with the three repositories side by side:

```
# Debian/Ubuntu; Rust comes from https://rustup.rs
sudo apt install git build-essential pkg-config libsdl2-dev
git clone https://github.com/ArgoxDevs/minishcap-recomp
git clone https://github.com/ArgoxDevs/gba-recomp
git clone https://github.com/TinyCC/tinycc && git -C tinycc checkout e23dabed
cd minishcap-recomp
bash scripts/release.sh 0.1.0
cd out/release/minishcap-recomp-0.1.0-linux-x86_64
./gba-port
```

The script also leaves the same folder packed as `out/release/minishcap-recomp-0.1.0-linux-x86_64.tar.gz`.

The first run translates and compiles the game from your ROM (a couple of seconds) and caches it in `~/.cache/gba-port`; saves go to `saves/` next to `games/`. The package needs no compiler or development files on the machine where you play: the player is already compiled, and the TinyCC it carries only compiles the code of your ROM. `gba-port` opens the launcher: choose your ROM once (or drop it on the window) and press **Play**; the globe switches between English and Spanish. The button that chooses the file uses `zenity` or `kdialog`. Later, from a terminal, `./gba-port` plays the last ROM straight away and `./gba-port --launcher` opens the window; `install-menu.sh` adds an entry to the applications menu.

<p align="center"><img src="docs/img/launcher.png" alt="The launcher" width="60%"></p>

The ROM is never included in the package.

See [docs/DESARROLLO.md](docs/DESARROLLO.md) (Spanish) for building from source, testing and packaging, and [CONTRIBUTING.md](CONTRIBUTING.md).
