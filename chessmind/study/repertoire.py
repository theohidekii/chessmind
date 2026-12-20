"""Opening repertoires: a tree of moves per opening, so you learn the best reply to each common answer.

A line is written as text: SAN moves from the start, each optionally followed by {a note}. Lines that share
a start merge into one tree. The order of the lines is the order of popularity: the first reply seen at a
position is the most common one. Moves by your side are "the book move"; moves by the other side branch.
"""
import re

import chess

TOKEN = re.compile(r"([^\s{]+)(?:\{([^}]*)\})?")
RANKS = ("Mais comum", "Comum", "Menos comum")


def rep(id, name, eco, side, level, idea, *lines):
    return {"id": id, "name": name, "eco": eco, "side": side, "level": level, "idea": idea, "lines": list(lines)}


REPERTOIRES = [
    rep("italiana", "Partida Italiana", "C50", "white", "Iniciante",
        "Desenvolver rápido, mirar f7 com o bispo e preparar d4. Posições abertas, fáceis de entender e com muitas armadilhas.",
        "e4{Ocupa o centro e abre o caminho para o bispo e a dama.} e5 Nf3{Ataca e5 e desenvolve uma peça.} Nc6 "
        "Bc4{O bispo mira f7, o ponto mais frágil das pretas.} Bc5{O bispo preto também mira f2: a Giuoco Piano.} "
        "c3{Prepara d4 para ocupar o centro.} Nf6 d3{Solidez: protege e4 e libera o bispo de c1.} d6 "
        "O-O{O rei sai do centro.} O-O Re1{A torre protege e4 e prepara Nbd2-f1-g3.} a6 "
        "Bb3{O bispo recua para uma diagonal segura, longe de ...b5.} Ba7 h3{Evita a cravada ...Bg4.}",
        "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 d6 d3 Nf6 O-O",
        "e4 e5 Nf3 Nc6 Bc4 Nf6{Defesa dos Dois Cavalos: as pretas contra-atacam e4.} "
        "d3{A resposta tranquila: evita a teoria afiada de Ng5.} Bc5 c3 d6 O-O O-O Re1",
        "e4 e5 Nf3 Nc6 Bc4 Nf6 d3 Be7 O-O O-O Re1 d6 c3",
        "e4 e5 Nf3 Nc6 Bc4 Be7{Mais passiva: o bispo não ameaça nada.} d3 Nf6 O-O O-O Re1 d6 c3"),
    rep("ruy-lopez", "Ruy Lopez", "C60", "white", "Intermediário",
        "O bispo pressiona o cavalo que defende e5. Não ganha nada na hora, mas cria pressão por muitos lances.",
        "e4 e5 Nf3 Nc6 Bb5{A cravada: o bispo ataca o cavalo que protege e5.} a6{Pergunta ao bispo o que ele quer.} "
        "Ba4{Mantém a pressão e a cravada.} Nf6 O-O{O rei sai. Se ...Nxe4, as brancas têm Re1 e d4.} Be7 "
        "Re1{Protege e4 de verdade.} b5 Bb3{O bispo vai para a diagonal ativa.} d6 c3{Prepara d4 e dá uma casa ao bispo.} "
        "O-O h3{Evita ...Bg4 antes do tempo.} Na5 Bc2 c5 d4",
        "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Nxe4{A Variante Aberta: as pretas pegam e4.} d4{Abre o centro e pede ao cavalo que explique.} "
        "b5 Bb3 d5 dxe5 Be6 c3 Be7 Nbd2 O-O Bc2",
        "e4 e5 Nf3 Nc6 Bb5 Nf6{A Defesa Berlinense: troca de damas cedo, final sólido.} O-O Nxe4 "
        "d4{Ataca o cavalo e abre o centro.} Nd6 Bxc6 dxc6 dxe5 Nf5 Qxd8+ Kxd8 Nc3",
        "e4 e5 Nf3 Nc6 Bb5 d6{A Defesa Steinitz: sólida, mas passiva.} d4 Bd7 Nc3 Nf6 O-O Be7 Re1 exd4 Nxd4 O-O"),
    rep("londres", "Sistema Londres", "D02", "white", "Iniciante",
        "Um sistema: as brancas jogam quase os mesmos lances contra tudo. Bom para quem quer estudar pouca teoria.",
        "d4{Ocupa o centro.} d5 Bf4{O Londres: o bispo sai antes de e3 para não ficar preso.} Nf6 e3{Segura d4 e libera o bispo de f1.} "
        "e6 Nf3 c5 c3{Protege d4 e b2, o ponto fraco do sistema.} Nc6 Nbd2 Bd6 Bg3{Troca de bispos? Não: o bispo recua e mantém a diagonal.} "
        "O-O Bd3{Aponta para o rei preto.}",
        "d4 d5 Bf4 Nf6 e3 e6 Nf3 Bd6 Bg3 O-O Bd3 c5 c3 Nc6 Nbd2",
        "d4 d5 Bf4 Nf6 e3 e6 Nf3 Be7 Bd3 O-O Nbd2 c5 c3 Nc6 O-O",
        "d4 d5 Bf4 Nf6 e3 Bf5{O bispo preto também sai antes de e6.} Nf3 e6 Nh4{Ataca o bispo e pega o par de bispos.} Bg6 Nxg6 hxg6 c4",
        "d4 d5 Bf4 c5 e3 Nc6 c3 Nf6 Nd2 e6 Ngf3 Bd6 Bg3 O-O Bd3"),
    rep("gambito-dama", "Gambito da Dama", "D30", "white", "Intermediário",
        "O peão c oferece uma troca pelo peão central das pretas. Não é um gambito de verdade: as brancas recuperam o peão.",
        "d4 d5 c4{Ataca d5 para desviar o peão central.} e6{A Recusada: a resposta clássica e sólida.} Nc3 Nf6 "
        "Bg5{Crava o cavalo que defende d5.} Be7 e3 O-O Nf3 Nbd7 Rc1{Prepara o avanço no lado da dama.} c6 "
        "Bd3 dxc4 Bxc4 Nd5 Bxe7 Qxe7 O-O Nxc3 Rxc3",
        "d4 d5 c4 c6{A Eslava: defende d5 sem trancar o bispo.} Nf3 Nf6 Nc3 dxc4 a4{Impede ...b5 e segura o peão capturado.} "
        "Bf5 e3 e6 Bxc4 Bb4 O-O Nbd7 Qe2",
        "d4 d5 c4 c6 Nf3 Nf6 Nc3 e6 e3 Nbd7 Bd3 dxc4 Bxc4 b5 Bd3 Bb7 O-O a6 e4",
        "d4 d5 c4 dxc4{A Aceita: as pretas pegam o peão.} Nf3 Nf6 e3 e6 Bxc4 c5 O-O a6 Qe2 b5 Bb3 Bb7 Rd1 Nbd7 Nc3"),
    rep("caro-kann", "Defesa Caro-Kann", "B12", "black", "Iniciante",
        "Parecida com a Francesa, mas o bispo de c8 fica livre. Muito sólida e popular em todos os níveis.",
        "e4 c6{A Caro-Kann: prepara d5 sem trancar o bispo.} d4 d5{Desafia o centro.} Nc3 dxe4 Nxe4 Bf5{O bispo sai antes de e6.} "
        "Ng3 Bg6 h4 h6{Responde ao h4: se h5, o bispo recua.} Nf3 Nd7 h5 Bh7 Bd3 Bxd3 Qxd3 e6 Bf4 Ngf6 O-O-O Be7",
        "e4 c6 d4 d5 e5{O Avanço: ganha espaço.} Bf5{O bispo sai para fora da cadeia de peões.} Nf3 e6 Be2 c5 Be3 cxd4 Nxd4 Nc6",
        "e4 c6 d4 d5 exd5 cxd5 c4{A Panov: peão isolado e jogo ativo.} Nf6 Nc3 e6 Nf3 Bb4 cxd5 Nxd5 Bd2 Nc6 Bd3 Nf6 O-O O-O",
        "e4 c6 d4 d5 exd5 cxd5 Bd3 Nc6 c3 Nf6 Bf4 Bg4 Qb3 Qd7 Nd2 e6"),
    rep("najdorf", "Siciliana Najdorf", "B90", "black", "Avançado",
        "A resposta mais ambiciosa ao e4: jogo assimétrico e afiado, com chances para os dois lados.",
        "e4 c5{A Siciliana: luta por d4 com o peão c.} Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6{A Najdorf: tira o cavalo de b5 e prepara ...b5.} "
        "Be3 e5{Expulsa o cavalo de d4.} Nb3 Be6 f3 Be7 Qd2 O-O O-O-O Nbd7 g4 b5",
        "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6 Bg5 e6 f4 Be7 Qf3 Qc7 O-O-O Nbd7 g4 b5",
        "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6 Be2 e5 Nb3 Be7 O-O O-O Be3 Be6",
        "e4 c5 c3{A Alapin: evita a teoria e prepara d4.} Nf6 e5 Nd5 d4 cxd4 Nf3 Nc6 cxd4 d6 Bc4 Nb6 Bb5 dxe5 Nxe5 Bd7"),
    rep("francesa", "Defesa Francesa", "C11", "black", "Intermediário",
        "As pretas deixam o centro com as brancas, mas o atacam com ...d5 e depois ...c5. Posição fechada e estratégica.",
        "e4 e6{A Francesa: prepara d5.} d4 d5{Desafia o centro.} Nc3 Nf6 Bg5 Be7 e5 Nfd7 Bxe7 Qxe7 f4 O-O Nf3 c5 Qd2 Nc6",
        "e4 e6 d4 d5 Nc3 Bb4{A Winawer: cravar o cavalo e brigar por c3.} e5 c5 a3 Bxc3+ bxc3 Ne7 Qg4 Qc7 Qxg7 Rg8 Qxh7 cxd4 Ne2 Nbc6 f4 Bd7",
        "e4 e6 d4 d5 e5 c5{Ataca a base da cadeia de peões.} c3 Nc6 Nf3 Qb6 a3 c4 Nbd2 Na5",
        "e4 e6 d4 d5 exd5 exd5 Nf3 Nf6 Bd3 Bd6 O-O O-O Bg5 Bg4 Nbd2 Nbd7",
        "e4 e6 d4 d5 Nd2 c5 exd5 exd5 Ngf3 Nc6 Bb5 Bd6 dxc5 Bxc5 O-O Nge7 Nb3 Bd6"),
]
BY_ID = {r["id"]: r for r in REPERTOIRES}


def parse(line):
    """[(san, note or None)] from one written line."""
    return [(m.group(1), (m.group(2) or "").strip() or None) for m in TOKEN.finditer(line)]


def build(r):
    """Tree for one repertoire: {fen, kids:[{san, uci, fen, mine, note, rank, kids}]}.
    A node's `mine` says whether the repertoire's side played that move."""
    mine_color = chess.WHITE if r["side"] == "white" else chess.BLACK
    start = chess.Board()
    root = {"fen": start.fen(), "kids": []}
    for line in r["lines"]:
        board, node = chess.Board(), root
        for san, note in parse(line):
            move = board.parse_san(san)
            mover = board.turn
            uci = move.uci()
            kid = next((k for k in node["kids"] if k["uci"] == uci), None)
            if kid is None:
                board.push(move)
                kid = {"san": san, "uci": uci, "fen": board.fen(), "mine": mover == mine_color, "note": note,
                       "rank": len(node["kids"]), "kids": []}
                node["kids"].append(kid)
            else:
                board.push(move)
                kid["note"] = kid["note"] or note
            node = kid
    return root


def leaves(node):
    return 1 if not node["kids"] else sum(leaves(k) for k in node["kids"])


def cover(r, plies=6):
    """A position to show on the card: the first line a few moves in."""
    board = chess.Board()
    for san, _ in parse(r["lines"][0])[:plies]:
        board.push_san(san)
    return board.fen()


def index():
    out = []
    for r in REPERTOIRES:
        out.append({"id": r["id"], "name": r["name"], "eco": r["eco"], "side": r["side"], "level": r["level"],
                    "idea": r["idea"], "lines": leaves(build(r)), "fen": cover(r)})
    return out


def detail(rep_id):
    r = BY_ID.get(rep_id)
    if r is None:
        return None
    tree = build(r)
    return {"id": r["id"], "name": r["name"], "eco": r["eco"], "side": r["side"], "level": r["level"], "idea": r["idea"],
            "lines": leaves(tree), "ranks": list(RANKS), "tree": tree}
