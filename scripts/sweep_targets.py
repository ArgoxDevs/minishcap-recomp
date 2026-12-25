"""Destinos del barrido (scripts/sweep.sh), leídos de la ROM del usuario: cada sala con hasta cinco de sus entradas.
    python scripts/sweep_targets.py <rom.gba> [area:sala]...      una línea por destino: area sala x y capa tipo direccion"""
import struct
import sys

ROOMS = 0x11E214  # tabla de punteros a las salas de cada zona: 10 bytes por sala (x, y, ancho, alto, tileset), 0xFFFF al final
EXITS = (0x130000, 0x13D000)  # donde están las listas de salidas, de 20 bytes cada una
# Salas que tampoco cargan en la consola (comprobado en mGBA): restos sin usar. La zona 67 entera es de pruebas.
UNUSED = {"02:01", "0D:07", "0D:0B", "0D:0C", "2D:20", "2D:21", "2D:22", "2D:23", "47:02", "48:16", "58:05", "58:06"}

rom = open(sys.argv[1], "rb").read()
only = {a.upper() for a in sys.argv[2:]}
rooms = {}
for area in range(0x90):
    p = struct.unpack_from("<I", rom, ROOMS + area * 4)[0] - 0x08000000
    if area == 0x67 or not 0 <= p < 0x01000000:
        continue
    for room in range(64):
        x, _, w, h, tiles = struct.unpack_from("<5H", rom, p + room * 10)
        if x == 0xFFFF:
            break
        if tiles != 0xFFFF and w and h and f"{area:02X}:{room:02X}" not in UNUSED:
            rooms[area, room] = (w, h)

entries = {k: set() for k in rooms}
at = EXITS[0]
while at < EXITS[1]:
    kind, _, _, x, y, _, area, room, layer, move, face, sfx = struct.unpack_from("<5H6BH", rom, at)
    if kind < 4 and (area, room) in rooms and layer in (1, 2) and move < 13 and face < 8 and sfx < 0x400:
        w, h = rooms[area, room]
        if x <= w + 32 and y <= h + 32:
            entries[area, room].add((x, y, layer, move, face))
            at += 20
            continue
    at += 2

for (area, room), (w, h) in sorted(rooms.items()):
    if only and f"{area:02X}:{room:02X}" not in only:
        continue
    e = sorted(entries[area, room]) or [(w // 2, h // 2, 1, 0, 0), (w // 2, h // 2 + 32, 1, 0, 0)]
    for t in e if len(e) <= 5 else e[:: len(e) // 5][:5]:
        print(area, room, *t)
