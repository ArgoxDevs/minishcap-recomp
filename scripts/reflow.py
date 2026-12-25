#!/usr/bin/env python3
"""Reparte las líneas de los diálogos de es.txt midiendo el ancho real de las letras en píxeles.

Uso: reflow.py ROM VOLCADO_INGLES [--write] [--show N]
Sin --write solo informa. La ROM da el ancho de cada letra y el volcado (lang/en.dump.txt, local) la página de las opciones.
Solo cambia espacios y saltos de línea: si el texto o los códigos cambiaran, el mensaje se deja como estaba.
Excluye los grupos con pantalla propia (0, 1, 3 y 15) y las líneas con opciones, símbolos de cartel o columnas.
"""
import os, re, sys

LIMIT = 209                      # ancho máximo de las líneas del original, contando la separación final
SKIP = {0, 1, 3, 15}
ES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'games', 'minishcap_usa', 'lang', 'es.txt')
TOKEN = re.compile(r'\{[0-9A-Fa-f ]+\}')
SPECIAL = re.compile(r'\{(?:06|0C|0F)\}(?:\{[0-9A-Fa-f]{2}\})|\{0F 0A\}')
END = re.compile(r'[.!?…:»"]$')
# palabras que no conviene dejar al final de una línea
WEAK = set('a al con de del el en es la las le lo los me mi mis ni no nos o para por que se si sin su sus te tu tus un una y ya más muy'.split())


def advance(rom, code, cache={}):
    if code == 0x20: return 4
    if code not in cache:
        at = 0x692F60 + 64 * code if code < 0x80 else 0x697CE0 + 64 * (code - 0x90)
        g = rom[at:at + 64]
        cache[code] = sum(any((g[y * 4 + x // 2] >> (4 * (x & 1))) & 15 != 15 for y in range(16)) for x in range(8))
    return cache[code]


def width(rom, s):
    total = 0
    def special(m):
        nonlocal total
        total += {'{06}{00}': 42}.get(m[0], 24 if m[0].startswith('{06}') else 16)   # nombre, número, botón
        return ''
    s = TOKEN.sub('', SPECIAL.sub(special, s))
    return total + sum(advance(rom, ord(c)) if ord(c) < 256 else 8 for c in s)


def load(path):
    out = {}
    for l in open(path, encoding='utf-8', newline='').read().replace('\r\n', '\n').split('\n'):
        if l.startswith('@'):
            k, _, v = l.partition(' ')
            out[k] = v
    return out


def plain(s): return TOKEN.sub('', s).strip()


def fixed(l):
    """Líneas que no se tocan: opciones, posición, carteles y columnas."""
    return bool(re.search(r'\{05\}|^\s*\{0F\}|\S {2,}\S', l)) or l.startswith(' ') or l.endswith('  ')


def words(par):
    """Trozos separables: un espacio pegado a un código sin cerrar puede ser su parámetro."""
    out, start = [], 0
    for m in re.finditer(' ', par):
        before = par[start:m.start()]
        if before.endswith('}') and not re.search(r'(?:\{(?:02|06|0C|0F)\}\{[0-9A-Fa-f]{2}\})$', before): continue
        if not before: return None
        out.append(before); start = m.end()
    out.append(par[start:])
    return out


def wrap(rom, par, extra=0):
    """Menos líneas posibles (más `extra`), equilibradas y cortando por donde se lee mejor."""
    ws = words(par)
    if not ws or not all(ws): return None
    n = len(ws); best = {(0, 0): (0, None)}
    color, open_ = [], False
    for w in ws:
        for m in re.finditer(r'\{02\}\{(\d\d)\}', w): open_ = m[1] != '00'
        color.append(open_)
    for j in range(1, n + 1):
        for i in range(j - 1, -1, -1):
            w = width(rom, ' '.join(ws[i:j]))
            if w > LIMIT and i < j - 1: break
            cost = ((LIMIT - w) / 10.0) ** 2 * (0.5 if j == n else 1) + (5000 if w > LIMIT else 0)
            if j < n:
                last = plain(ws[j - 1])
                if END.search(last) or last.endswith(','): cost -= 40
                if last.strip('¡¿«').lower() in WEAK: cost += 60
                if j > 1 and re.search(r'[.!?]$', plain(ws[j - 2])): cost += 120
                if color[j - 1]: cost += 50
            for (p, k), (c, _) in [x for x in best.items() if x[0][0] == i]:
                if (j, k + 1) not in best or c + cost < best[(j, k + 1)][0]: best[(j, k + 1)] = (c + cost, i)
    ks = sorted(k for p, k in best if p == n)
    least = next((k for k in ks if best[(n, k)][0] < 4000), ks[0])
    if (n, least + extra) not in best: return None
    lines, j, k = [], n, least + extra
    while j:
        i = best[(j, k)][1]; lines.insert(0, ' '.join(ws[i:j])); j, k = i, k - 1
    return lines


def ends(a, b):
    """¿El salto entre a y b separa frases? Unos puntos suspensivos seguidos de minúscula no."""
    if re.search(r'\{02\}\{0[1-9]\}\s*$', a): return True          # título y descripción
    return bool(END.search(plain(a))) and not (plain(a).endswith('...') and plain(b)[:1].islower())


def ugly(rom, ls):
    for a, b in zip(ls, ls[1:]):
        if width(rom, a) > LIMIT: return True
        if plain(a) and plain(b) and not fixed(a) and not fixed(b) and not ends(a, b) \
           and width(rom, a) + 4 + width(rom, b.split(' ')[0]) <= LIMIT: return True
    return width(rom, ls[-1]) > LIMIT


def guard(t):
    """Marca los {01} y {0F} seguidos de salto, sin confundirlos con un {01} que sea parámetro de otro código."""
    B = r'\{[0-9A-Fa-f]{2}\}'
    pair = r'(\{(?:01|02|05|06|0C|0F)\}' + B + r'|\{(?:03|04|07)\}' + B + r'(?:' + B + r')?)|\{(01|0F)\}\\n'
    return re.sub(pair, lambda m: m[1] or '{%s 0A}' % m[2], t)


def option_at(ls): return next((i for i, l in enumerate(ls) if '{05}' in l), None)


def reflow(rom, text, english, group=0):
    # {01} y {0F} llevan un parámetro, que puede ser el propio byte de salto: ese no baja de línea
    text, english = guard(text), guard(english)
    for _ in range(5):                            # al bajar una palabra puede quedar otro corte por arreglar
        text, before = arrange(rom, text, english, group), text
        if text == before: break
    return text.replace(' 0A}', '}\\n')


def arrange(rom, text, english, group):
    ls = text.split('\\n'); en = english.split('\\n'); want = option_at(en)
    # la línea de opciones recupera la sangría del original si se había quedado sola en la línea anterior
    at = option_at(ls)
    if at and want is not None and not plain(ls[at - 1]) and not plain(en[want].split('{05}')[0]) and ls[at].startswith('{05}') and ls[at - 1]:
        ls[at - 1:at + 1] = [en[want].split('{05}')[0] + ls[at]]
    elif not ugly(rom, ls): return text
    blocks = []                                   # ('p', párrafo) | ('f', línea fija) | ('b', None)
    for i, l in enumerate(ls):
        if not l.strip(): blocks.append(['b', l]) if not blocks or blocks[-1][0] != 'b' else None
        elif fixed(l): blocks.append(['f', l])
        elif blocks and blocks[-1][0] == 'p' and not (group == 4 and len(blocks) == 1) and not ends(blocks[-1][1], l): blocks[-1][1] = blocks[-1][1].rstrip(' ') + ' ' + l.lstrip(' ')
        else: blocks.append(['p', l])
    odd = any(i % 2 and en[i].strip() and not en[i - 1].strip() for i in range(1, len(en)))
    if odd: return text
    opt = next((i for i, b in enumerate(blocks) if '{05}' in (b[1] or '')), None)
    out = []
    for i, (kind, s) in enumerate(blocks):
        if kind == 'b':
            if i == 0: out.append('')
            elif len(out) % 2: out.append('')     # tras el blanco empieza página
            continue
        if kind == 'f': out.append(s); continue
        lines = wrap(rom, s)
        if lines is None: return text
        if opt is not None and i == opt - 1 and want is not None and (len(out) + len(lines) - want) % 2:
            if len(out) % 2: out.append('')
            else:
                lines = wrap(rom, s, 1)
                if lines is None: return text
        out += lines
    if opt is not None and want is not None and (option_at(out) - want) % 2: return text
    if group == 9 and len(out) > len(en):         # fichas de figuras: no más líneas que el original
        out = wrap(rom, ' '.join(l for l in out if l)) or out
    new = '\\n'.join(out)
    squash = lambda t: re.sub(r'\s|\\n', '', t)
    return new if squash(new) == squash(text) and TOKEN.findall(new) == TOKEN.findall(text) else text


def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    rom, en = open(sys.argv[1], 'rb').read(), load(sys.argv[2])
    raw = open(ES, encoding='utf-8', newline='').read(); out, changed, left, wide = [], [], [], []
    for l in raw.split('\n'):
        cr = '\r' if l.endswith('\r') else ''; body = l.rstrip('\r')
        m = re.match(r'@(\d+):\d+ ', body)
        if m and int(m[1]) not in SKIP:
            key, _, text = body.partition(' ')
            new = reflow(rom, text, re.sub(r'(\{00\})(\{FF\})+$', '', en.get(key, '')), int(m[1]))
            if new != text: changed.append((key, text, new))
            elif ugly(rom, guard(text).split('\\n')) and '--left' in sys.argv: left.append(key)
            wide += [(key, width(rom, x), x) for x in new.split('\\n') if width(rom, x) > LIMIT]
            body = key + ' ' + new
        out.append(body + cr)
    if '--write' in sys.argv: open(ES, 'w', encoding='utf-8', newline='').write('\n'.join(out))
    if '--show' in sys.argv:
        for k, a, b in changed[::max(1, len(changed) // int(sys.argv[sys.argv.index('--show') + 1]))]: print(k + '\n   ' + b.replace('\\n', '\n   '))
    print(len(changed), 'mensajes reajustados;', len(left), 'iguales con cortes a revisar:', ' '.join(left))
    for x in wide: print('  ancho', *x)


if __name__ == '__main__': main()
