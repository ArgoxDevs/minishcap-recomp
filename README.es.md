# minishcap-recomp

*The Legend of Zelda: The Minish Cap* (GBA, USA) ejecutándose de forma nativa en tu PC, construido a partir de **tu
propia ROM** con el motor [`gba-recomp`](../gba-recomp). Este repositorio es el juego: su perfil, el aspecto de su
lanzador y sus scripts. No contiene ninguna ROM ni nada derivado de una. [English version](README.md).

**Estado: temprano.** El juego arranca, pasa la intro, el Festival Minish y la ceremonia del castillo, guarda en la EEPROM y tiene sonido y
estados guardados; no se ha jugado hasta el final. Ver `plan.md`.

## Descargas

En la [página de releases](https://github.com/ArgoxDevs/minishcap-recomp/releases) solo está el APK de **Android**. **Todavía no hay descarga para Windows ni Linux**: por
ahora el paquete se construye desde el código, como explican [Armar el paquete](#armar-el-paquete) (Windows) y [Linux](#linux).

## Jugar (Windows)

1. [Arma el paquete](#armar-el-paquete) y descomprímelo donde quieras.
2. Haz doble clic en `gba-port.exe`, elige una vez tu `minishcap_usa.gba` y pulsa **Jugar**. La primera vez el juego se
   prepara en tu equipo (unos segundos); después arranca al instante. Solo se recuerda la ruta de la ROM.
3. Las partidas van a `saves\`, junto al programa.

También sirve arrastrar la ROM sobre `gba-port.exe`, y desde una terminal: `gba-port.exe <rom.gba> [--no-launch]`.
La ROM debe ser la versión USA (SHA-1 `b4bd50e4131b027c334547b4524e2dbbd4227130`).

Teclas: flechas, `X` = A, `Z` = B, `A` = L, `S` = R, `Enter` = Start, `Retroceso` = Select, `Tab` (mantenida) = avance
rápido, `F11` = pantalla completa, `F5` / `F8` = guardar / cargar estado (`1`-`9` eligen la ranura), `F12` = captura,
`F1` / `Esc` = menú (idioma, vídeo, sonido, cambiar teclas y mando, ranuras de estado, rebobinado y los extras del juego: texto rápido, transiciones rápidas), `R` (mantenida) = rebobinar. También funciona un mando.

## Armar el paquete

`powershell -File scripts\release.ps1` (hacen falta Rust, el motor en `..\gba-recomp` y el `gcc` de MinGW-w64; quien juega no los necesita). El
icono del lanzador lo dibuja `scripts\make_icon.py` (arte propio, nada del juego).

## Linux

Todavía no hay un `.tar.gz` para descargar (ver [Descargas](#descargas)). Constrúyelo desde el código, con los tres repositorios en la misma carpeta:

```
# Debian/Ubuntu; Rust se instala desde https://rustup.rs
sudo apt install git build-essential pkg-config libsdl2-dev
git clone https://github.com/ArgoxDevs/minishcap-recomp
git clone https://github.com/ArgoxDevs/gba-recomp
git clone https://github.com/TinyCC/tinycc && git -C tinycc checkout e23dabed
cd minishcap-recomp
bash scripts/release.sh 0.1.0
cd out/release/minishcap-recomp-0.1.0-linux-x86_64
./gba-port
```

El script deja además esa misma carpeta empaquetada en `out/release/minishcap-recomp-0.1.0-linux-x86_64.tar.gz`.

La primera vez traduce y compila el juego desde tu ROM (un par de segundos) y lo guarda en `~/.cache/gba-port`; las partidas van a `saves/`, junto a `games/`. En el equipo donde se juega, el paquete no necesita compilador ni ficheros de desarrollo: el reproductor ya va compilado y el TinyCC que incluye solo compila el código de tu ROM. `gba-port` abre el lanzador: elige tu ROM una vez (o arrástrala a la ventana) y pulsa **Jugar**; el globo cambia entre español e inglés. El botón de elegir archivo usa `zenity` o `kdialog`. Después, desde una terminal, `./gba-port` juega directamente con la última ROM y `./gba-port --launcher` abre la ventana; `install-menu.sh` añade una entrada al menú de aplicaciones.

<p align="center"><img src="docs/img/launcher-es.png" alt="El lanzador" width="60%"></p>

El paquete nunca lleva la ROM.

Consulta [docs/DESARROLLO.md](docs/DESARROLLO.md) para construir desde el código, probar y empaquetar, y [CONTRIBUTING.md](CONTRIBUTING.md) para contribuir.
