"""Finds the recurring weak spots in your last games: what kind of mistake you make, in which phase, with which opening."""
from collections import Counter, defaultdict

import chess

from .learn import content

VALUE = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}
PHASES = {"opening": "Abertura", "middle": "Meio-jogo", "end": "Final"}
BAD = ("mistake", "blunder")


def phase(board):
    """Opening until move 10, endgame once little more than rooks and minor pieces are left."""
    pieces = sum(VALUE[p.piece_type] for p in board.piece_map().values() if p.piece_type not in (chess.PAWN, chess.KING))
    if pieces <= 16:
        return "end"
    return "opening" if board.fullmove_number <= 10 else "middle"


def leaves_piece_hanging(board, move):
    """After `move`, can the opponent take something for free (an undefended piece, or a bigger piece for a smaller one)?"""
    after = board.copy()
    after.push(move)
    for reply in after.legal_moves:
        if not after.is_capture(reply) or after.is_en_passant(reply):
            continue
        victim, hitter = after.piece_at(reply.to_square), after.piece_at(reply.from_square)
        gain = VALUE[victim.piece_type]
        if gain < 3:
            continue
        if not after.is_attacked_by(after.turn ^ 1, reply.to_square) or gain > VALUE[hitter.piece_type] + 1:
            return True
    return False


def best_uci(board, san):
    try:
        return board.parse_san(san).uci()
    except ValueError:
        return None


def cause(m, board, move):
    """Why a bad move was bad, in one word (first match wins)."""
    best = m.get("best_san", "")
    if "#" in best:
        return "missed_mate"
    if m["ev_best"] >= 2 and m["ev_played"] <= 0.5:
        return "threw_away"
    if move is not None and leaves_piece_hanging(board, move):
        return "hung"
    if any(c in best for c in "x+") and m["ev_best"] - m["ev_played"] >= 1.5:
        return "missed_tactic"
    return "positional"


ADVICE = {
    "hung": ("Peças deixadas soltas", "Você move uma peça e o adversário a captura de graça (ou troca uma peça maior por uma menor).",
             "Antes de soltar o lance, olhe: o que o adversário captura agora? Treine achando peças soltas.", ["peca-solta", "valor-pecas"]),
    "missed_tactic": ("Táticas perdidas", "Havia um xeque ou uma captura que decidia, e o lance jogado deixou passar.",
                      "Faça a lista antes de cada lance importante: xeques, capturas, ameaças. Treine garfos e cravadas.", ["garfo", "cravada", "espeto"]),
    "missed_mate": ("Mates não vistos", "Existia um xeque-mate (ou mate forçado) e ele passou.",
                    "Procure todos os xeques primeiro. Estude os mates clássicos.", ["xeque-mate", "corredor", "sufocado"]),
    "threw_away": ("Vantagem desperdiçada", "Você estava melhor e, em um lance, voltou para o equilíbrio ou pior.",
                   "Com vantagem, jogue seguro: troque peças, evite riscos e confira as ameaças do adversário a cada lance.", ["principios", "pensar"]),
    "positional": ("Lances que pioram a posição", "Erros sem tática por trás: peças mal colocadas, estrutura ou planos fracos.",
                   "Revise os princípios: desenvolva, centralize, proteja o rei e dê trabalho às peças paradas.", ["principios", "estrutura", "colunas"]),
}
PHASE_ADVICE = {"opening": ("Abertura", "Os erros aparecem logo no começo.", "Estude uma abertura por cor e jogue-a contra o bot.", ["principios"]),
                "middle": ("Meio-jogo", "É onde você mais erra.", "Calcule lances forçados com calma e confira as ameaças a cada lance.", ["pensar"]),
                "end": ("Finais", "Os finais custam pontos.", "Aprenda os finais básicos: mates, oposição e a posição de Lucena.", ["mate-dama", "oposicao", "lucena"])}


def analyze(games, last=10):
    """`games`: saved games (stats.load_games), oldest first. Looks at your moves in the last `last` of them."""
    games = games[-last:]
    moves = bad = 0
    causes, by_phase = defaultdict(list), defaultdict(lambda: [0, 0])
    good = Counter()
    for g in games:
        for m in g.get("moves", []):
            try:
                board = chess.Board(m["fen_before"])
                move = board.parse_san(m["san"])
            except (KeyError, ValueError):
                continue
            moves += 1
            ph = phase(board)
            by_phase[ph][0] += 1
            if m["label"] in ("brilliant", "great"):
                good[m["label"]] += 1
            if m["label"] not in BAD:
                continue
            bad += 1
            by_phase[ph][1] += 1
            causes[cause(m, board, move)].append({"game": g["date"], "number": m["number"], "san": m["san"], "uci": move.uci(),
                                                  "best": m["best_san"], "best_uci": best_uci(board, m["best_san"]),
                                                  "loss": round(m["loss"], 1), "fen": m["fen_before"]})
    found = []
    for key, items in causes.items():
        if len(items) < 2 and key != "missed_mate":
            continue
        title, what, tip, lessons = ADVICE[key]
        found.append({"id": key, "title": title, "what": what, "tip": tip, "lessons": lessons, "count": len(items),
                      "games": len({i["game"] for i in items}), "weight": sum(i["loss"] for i in items),
                      "examples": sorted(items, key=lambda i: -i["loss"])[:3]})
    # the phase where you slip the most, if clearly worse than the others
    rates = {p: b / n for p, (n, b) in by_phase.items() if n >= 8}
    if len(rates) > 1 and bad >= 3:
        p = max(rates, key=rates.get)
        if rates[p] >= 1.4 * (sum(rates.values()) / len(rates)) and by_phase[p][1] >= 2:
            title, what, tip, lessons = PHASE_ADVICE[p]
            found.append({"id": "phase_" + p, "title": f"Mais erros no {PHASES[p].lower()}", "what": f"{what} {by_phase[p][1]} erros em {by_phase[p][0]} lances ({round(rates[p] * 100)}%).",
                          "tip": tip, "lessons": lessons, "count": by_phase[p][1], "games": 0, "weight": 0, "examples": []})
    for w in found:
        w["lessons"] = [{"id": i, "title": content.lesson(i)["title"]} for i in w["lessons"]]
    found.sort(key=lambda w: -(w["weight"] or w["count"] * 10))
    return {"games": len(games), "moves": moves, "bad": bad, "weaknesses": found[:4], "brilliant": good["brilliant"], "great": good["great"],
            "phases": [{"id": p, "label": PHASES[p], "moves": by_phase[p][0], "bad": by_phase[p][1]} for p in PHASES],
            "mix": [{"id": k, "title": ADVICE[k][0], "count": len(v)} for k, v in sorted(causes.items(), key=lambda kv: -len(kv[1]))]}
