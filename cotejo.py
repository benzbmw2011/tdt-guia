"""Compara la programación que dan varias webs para un mismo canal y elige la que coincide
con las demás. Un programa es [inicio_ms, fin_ms, título]."""
import bisect
import re
import unicodedata

DIA = 24 * 3600 * 1000
MARGEN = 5 * 60 * 1000
# Por debajo de esto dos webs no cuentan lo mismo del canal.
COINCIDE = 0.5
VACIAS = {"the", "and", "los", "las", "del", "der", "die", "das", "des", "les", "live", "directo",
          "direct", "vivo", "hd", "new", "nuevo"}


def palabras(titulo):
    s = unicodedata.normalize("NFD", titulo.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return {p for p in re.findall(r"\w+", s) if (len(p) > 2 or p.isdigit()) and p not in VACIAS}


def mismo_titulo(a, b):
    a, b = palabras(a), palabras(b)
    return bool(a and b) and len(a & b) * 2 >= min(len(a), len(b))


def parecido(a, b, corrido=0, titulos=True):
    """De 0 a 1: parte de los programas de «a» que «b» (movida «corrido» ms) da a la misma hora
    y, si «titulos», con el mismo título. Solo mira el rato que cubren las dos.
    None si no hay rato común suficiente para opinar."""
    if not a or not b:
        return None
    b = [(p[0] + corrido, p[1] + corrido, p[2]) for p in b]
    desde, hasta = max(a[0][0], b[0][0]), min(a[-1][1], b[-1][1])
    ra = [p for p in a if desde <= p[0] < hasta]
    rb = [p for p in b if desde <= p[0] < hasta]
    if min(len(ra), len(rb)) < 3:
        return None
    inicios = [p[0] for p in rb]
    bien = 0
    for p in ra:
        i = bisect.bisect_left(inicios, p[0] - MARGEN)
        while i < len(rb) and inicios[i] <= p[0] + MARGEN:
            if not titulos or mismo_titulo(p[2], rb[i][2]):
                bien += 1
                break
            i += 1
    # Una web que parte los programas en trozos no debe contar como distinta: se mira la que
    # menos programas tiene.
    return min(1.0, bien / min(len(ra), len(rb)))


def desfase(a, b):
    """1 si «b» va un día por detrás de «a» (hoy pone lo de ayer), -1 si va un día por delante,
    0 si coinciden en el día, None si no se parecen en ningún caso."""
    notas = {d: parecido(a, b, -d * DIA) or 0 for d in (0, 1, -1)}
    mejor = max(notas, key=lambda d: (notas[d], d == 0))
    return mejor if notas[mejor] >= COINCIDE else None


# Errores de hora que se han visto en webs reales: un día entero, o una o dos horas (husos).
CORRIDOS = [h * 3600 * 1000 for h in (24, -24, 1, -1, 2, -2)]


def acuerdo(a, b):
    """¿Dan «a» y «b» la misma programación a la misma hora? None si no se pueden comparar.
    En otro idioma los títulos no coinciden, pero sí casi todas las horas de inicio."""
    s = parecido(a, b)
    if s is None:
        return None
    return s >= COINCIDE or (parecido(a, b, 0, False) >= 0.8 and min(len(a), len(b)) >= 10)


def corrida(a, b):
    """Lo que hay que mover «b» (ms) para que diga lo mismo que «a»; 0 si no va corrida."""
    if acuerdo(a, b):
        return 0
    return next((d for d in CORRIDOS if (parecido(a, b, d) or 0) >= COINCIDE), 0)


def apoyos(candidatos):
    """Para cada candidata (web, programas), las otras webs que cuentan lo mismo que ella."""
    return [{w for w, b in candidatos if w != web and acuerdo(a, b)} for web, a in candidatos]


def webs_desfasadas(canales):
    """{web: ms} de las que van a otra hora o día en la mayoría de los canales donde otras dos
    coinciden. Los ms son lo que hay que moverlas para arreglarlas, o 0 si no se puede: solo se
    corrigen horas (husos mal puestos) y cuando el error es el mismo en todos sus canales."""
    mal, total = {}, {}
    for candidatos in canales:
        ap = apoyos(candidatos)
        buena = next((c for c, s in zip(candidatos, ap) if s), None)
        if not buena:
            continue
        for (web, progs), s in zip(candidatos, ap):
            total[web] = total.get(web, 0) + 1
            d = 0 if s else corrida(buena[1], progs)
            if d:
                mal.setdefault(web, []).append(d)
    return {w: d[0] if len(set(d)) == 1 and abs(d[0]) < DIA else 0
            for w, d in mal.items() if len(d) >= 3 and len(d) * 2 > total[w]}


def corregir(candidatos, desfasadas):
    """Las mismas candidatas, con las de hora mal puesta ya movidas a la suya."""
    return [(w, [[p[0] + d, p[1] + d, p[2]] for p in progs] if d else progs)
            for w, progs in candidatos for d in (desfasadas.get(w, 0),)]


def elegir(candidatos, desfasadas=()):
    """(web, programas, estado) de la mejor candidata; estado: «coincide» si otra web la confirma,
    «sola» si no hay con qué compararla, «discrepan» si las demás dicen otra cosa. Una web
    desfasada sin nadie que la confirme no se usa: mejor sin guía que con la de otro día."""
    if not candidatos:
        return None
    ap = apoyos(candidatos)
    orden = [i for i, (w, _) in enumerate(candidatos) if ap[i] or w not in desfasadas]
    if not orden:
        return None
    # Más webs de acuerdo; después la que llega más lejos (por medios días) y el orden de la lista.
    mejor = min(orden, key=lambda i: (-len(ap[i]), -(candidatos[i][1][-1][1] // (DIA // 2)), i))
    comparadas = any(acuerdo(candidatos[mejor][1], b) is False
                     for w, b in candidatos if w != candidatos[mejor][0])
    return (*candidatos[mejor], "coincide" if ap[mejor] else "discrepan" if comparadas else "sola")
