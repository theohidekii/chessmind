"""One list of openings: the library (idea, plans, trap) and the repertoire (training lines) joined by opening."""
from . import repertoire
from .learn import content

# library id -> repertoire id, where they differ
REP_OF = {"dama": "gambito-dama", "petrov": "petroff", "siciliana": "najdorf"}
# one name per written line of each repertoire, in the same order
VARIATIONS = {
    "italiana": ["Giuoco Piano (principal)", "Giuoco Piano com ...d6 cedo", "Dois Cavalos", "Dois Cavalos com ...Be7", "Húngara"],
    "ruy-lopez": ["Fechada (principal)", "Aberta", "Berlinense", "Steinitz"],
    "londres": ["Contra ...e6 e ...c5 (principal)", "Contra ...Bd6", "Contra ...Be7", "Contra ...Bf5", "Contra ...c5 cedo"],
    "gambito-dama": ["Recusada (principal)", "Eslava", "Semi-Eslava", "Aceita"],
    "caro-kann": ["Clássica (principal)", "Avanço", "Panov", "Troca"],
    "najdorf": ["Najdorf, Ataque Inglês (principal)", "Najdorf com Bg5", "Najdorf com Be2", "Alapin"],
    "francesa": ["Clássica (principal)", "Winawer", "Avanço", "Troca", "Tarrasch"],
    "escocesa": ["Clássica (principal)", "Quatro Cavalos", "Mieses", "Clássica com Nb3"],
    "inglesa": ["Quatro Cavalos (principal)", "Com ...Bb4", "Simétrica", "Com ...e6"],
    "catala": ["Fechada (principal)", "Aberta", "Com ...Bb4+", "Com ...c5"],
    "escandinava": ["3...Qa5 (principal)", "3...Qd6", "Moderna, 2...Nf6", "3...Qa5 com Bd2"],
    "petroff": ["Clássica (principal)", "Com 3.d4", "Três Cavalos", "Com 5.Nc3"],
    "pirc": ["Clássica (principal)", "Ataque Austríaco", "Com Be3", "Com Bg5"],
    "nimzo-india": ["Rubinstein (principal)", "Clássica, 4.Qc2", "Com 4.Nf3", "Sämisch, 4.f3"],
    "india-rei": ["Clássica (principal)", "Sämisch", "Com Bg5", "Fianqueto"],
    "eslava": ["Principal", "Troca", "Com 4.e3", "Semi-Eslava"],
}
GROUPS = [("white", "Com as brancas"), ("e4", "Contra 1.e4"), ("d4", "Contra 1.d4")]


def _ids():
    """[(opening id, library entry or None, repertoire or None)] with every opening once."""
    lib = {o["id"]: o for o in content.OPENINGS}
    used, out = set(), []
    for oid, o in lib.items():
        rep = repertoire.BY_ID.get(REP_OF.get(oid, oid))
        used.add(rep["id"] if rep else None)
        out.append((oid, o, rep))
    out += [(r["id"], None, r) for r in repertoire.REPERTOIRES if r["id"] not in used]
    return out


def variations(rep):
    if rep is None:
        return []
    out = []
    for name, line in zip(VARIATIONS[rep["id"]], rep["lines"]):
        sans = [san for san, _ in repertoire.parse(line)]
        out.append({"name": name, "path": " ".join(sans), "fen": content.frames(sans)[-1]["fen"]})
    return out


def index():
    out = []
    for oid, lib, rep in _ids():
        base = lib or rep
        first = (lib["moves"] if lib else [s for s, _ in repertoire.parse(rep["lines"][0])])
        out.append({"id": oid, "name": base["name"], "eco": base["eco"], "side": base["side"], "level": base["level"],
                    "group": "white" if base["side"] == "white" else first[0], "idea": base["idea"],
                    "fen": content.frames(first[:6])[-1]["fen"], "rep": rep and rep["id"], "variations": variations(rep)})
    return {"items": out, "groups": [{"id": g, "title": t} for g, t in GROUPS]}


def detail(oid):
    """The explanation page of one opening; openings that are only in the repertoire explain their main line."""
    found = next((x for x in _ids() if x[0] == oid), None)
    if found is None:
        return None
    _, lib, rep = found
    if lib:
        out = content.opening(oid)
    else:
        main = repertoire.parse(rep["lines"][0])
        out = {"id": oid, "name": rep["name"], "eco": rep["eco"], "side": rep["side"], "level": rep["level"], "idea": rep["idea"],
               "plans": {}, "mistakes": [], "trap": None, "comments": {i: n for i, (_, n) in enumerate(main) if n},
               "moves": [s for s, _ in main], "frames": content.frames([s for s, _ in main])}
    return dict(out, rep=rep and rep["id"], variations=variations(rep))
