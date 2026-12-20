"""Temas taticos e dificuldade de um puzzle, detectados a partir da posicao e da solucao.

So entram detectores de alta confianca (mate e seus padroes, garfo, cravada, xeque descoberto,
peca indefesa, promocao, sacrificio, final). O resto cai em "ganho de material".
"""
import chess

VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}

THEME_LABELS = {
    "mateIn1": "Mate em 1",
    "mateIn2": "Mate em 2",
    "mateIn3": "Mate em 3",
    "mate": "Xeque-mate",
    "backRankMate": "Mate no corredor",
    "smotheredMate": "Mate sufocado",
    "fork": "Garfo",
    "pin": "Cravada",
    "discoveredCheck": "Xeque descoberto",
    "hangingPiece": "Peça indefesa",
    "promotion": "Promoção",
    "sacrifice": "Sacrifício",
    "material": "Ganho de material",
    "endgame": "Final",
}
# temas que aparecem como filtro na tela de puzzles (ordem de exibicao)
FILTER_THEMES = ["mateIn1", "mateIn2", "mateIn3", "fork", "pin", "backRankMate", "smotheredMate",
                 "discoveredCheck", "hangingPiece", "sacrifice", "promotion", "endgame", "material"]


def material(board, color):
    """Valor de material de `color` (peoes=1, cavalos/bispos=3, torres=5, dama=9)."""
    return sum(VALUES[p.piece_type] for p in board.piece_map().values() if p.color == color)


def _non_pawn_material(board):
    return sum(VALUES[p.piece_type] for p in board.piece_map().values() if p.piece_type != chess.PAWN)


def _king_escape_blocked_by_own(board, king_sq, color):
    """Todas as casas vizinhas do rei de `color` estao ocupadas por pecas dele (ou fora do tabuleiro)."""
    for sq in board.attacks(king_sq):
        piece = board.piece_at(sq)
        if piece is None or piece.color != color:
            return False
    return True


def mate_patterns(final, mating_move):
    """Padroes do xeque-mate dado. `final` e a posicao depois do lance que deu mate."""
    out = []
    loser = final.turn
    king = final.king(loser)
    checkers = list(final.checkers())
    if king is None or not checkers:
        return out
    back_rank = 0 if loser == chess.WHITE else 7
    if chess.square_rank(king) == back_rank:
        on_rank = all(chess.square_rank(c) == back_rank for c in checkers)
        rooklike = all(final.piece_type_at(c) in (chess.ROOK, chess.QUEEN) for c in checkers)
        front = [sq for sq in final.attacks(king) if chess.square_rank(sq) != back_rank]
        if on_rank and rooklike and front and all(
                (final.piece_at(sq) is not None and final.piece_at(sq).color == loser) for sq in front):
            out.append("backRankMate")
    if len(checkers) == 1 and final.piece_type_at(checkers[0]) == chess.KNIGHT \
            and _king_escape_blocked_by_own(final, king, loser):
        out.append("smotheredMate")
    return out


def detect_themes(board, solution):
    """`board`: posicao com o solucionador a jogar; `solution`: lista de chess.Move (solucionador,
    adversario, solucionador, ...). Retorna a lista de ids de tema."""
    solver = board.turn
    enemy = not solver
    themes = []
    states = []                       # (tabuleiro antes, lance)
    b = board.copy()
    for m in solution:
        states.append((b.copy(), m))
        b.push(m)
    final = b
    n = (len(solution) + 1) // 2
    first_before, first = states[0]
    after_first = first_before.copy()
    after_first.push(first)

    if final.is_checkmate():
        themes.append(f"mateIn{n}" if n <= 3 else "mate")
        themes += mate_patterns(final, states[-1][1])

    # promocao
    if any(m.promotion for _, m in states[0::2]):
        themes.append("promotion")

    # peca indefesa: captura de peca (>= cavalo) que fica sem defensor
    if first_before.is_capture(first) and not first_before.is_en_passant(first):
        victim = first_before.piece_at(first.to_square)
        if victim and VALUES[victim.piece_type] >= 3 and not after_first.is_attacked_by(enemy, first.to_square):
            themes.append("hangingPiece")

    # xeque descoberto: o rei adversario fica em xeque por outra peca que nao a que mexeu
    if after_first.is_check() and first.to_square not in after_first.checkers():
        themes.append("discoveredCheck")

    later_targets = {m.to_square for _, m in states[2::2]}
    # garfo: a peca que mexeu ataca 2+ alvos valiosos (rei conta) e um deles e capturado depois
    moved = after_first.piece_at(first.to_square)
    if moved is not None and len(solution) >= 3:
        targets = set()
        for sq in after_first.attacks(first.to_square):
            p = after_first.piece_at(sq)
            if p is None or p.color != enemy:
                continue
            if p.piece_type == chess.KING or VALUES[p.piece_type] > VALUES[moved.piece_type] \
                    or not after_first.is_attacked_by(enemy, sq):
                targets.add(sq)
        if len(targets) >= 2 and targets & later_targets:
            themes.append("fork")

    # cravada: peca adversaria que passa a estar cravada ao rei e e capturada depois
    for sq, p in after_first.piece_map().items():
        if p.color == enemy and p.piece_type != chess.KING and after_first.is_pinned(enemy, sq) \
                and not first_before.is_pinned(enemy, sq) and sq in later_targets:
            themes.append("pin")
            break

    # sacrificio: o solucionador chega a ficar >= 2 pontos abaixo do material inicial e acaba acima
    start = material(board, solver) - material(board, enemy)
    low, bb = start, board.copy()
    for i, m in enumerate(solution):
        bb.push(m)
        if i % 2 == 1:                              # depois da resposta do adversario
            low = min(low, material(bb, solver) - material(bb, enemy))
    end = material(final, solver) - material(final, enemy)
    if low <= start - 2 and (end > low or final.is_checkmate()):
        themes.append("sacrifice")
    if end - start >= 2 and not final.is_checkmate() and "hangingPiece" not in themes:
        themes.append("material")

    if _non_pawn_material(board) <= 10:
        themes.append("endgame")
    if not themes:
        themes.append("material")
    # mantem a ordem, sem repetidos
    seen, out = set(), []
    for t in themes:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def difficulty(board, solution, themes):
    """Nivel de 1 (facil) a 5 (dificil) por numero de lances, lance quieto e sacrificio."""
    n = (len(solution) + 1) // 2
    first = solution[0]
    level = 1 + (n >= 2) + (n >= 3)
    quiet = not board.is_capture(first) and not board.gives_check(first)
    if quiet and n >= 2:
        level += 1
    if "sacrifice" in themes:
        level += 1
    if "mateIn1" in themes:
        level = 1
    return max(1, min(5, level))


# ---------- explanations (plain pt-BR sentences built from the position, no engine needed) ----------
PIECE_PT = {chess.PAWN: "o peão", chess.KNIGHT: "o cavalo", chess.BISHOP: "o bispo", chess.ROOK: "a torre",
            chess.QUEEN: "a dama", chess.KING: "o rei"}
PIECE_NOUN = {chess.PAWN: "um peão", chess.KNIGHT: "um cavalo", chess.BISHOP: "um bispo", chess.ROOK: "uma torre",
              chess.QUEEN: "a dama", chess.KING: "o rei"}
THEME_IDEA = {
    "mateIn1": "O rei não tem como escapar: procure xeques que cobrem todas as casas ao redor dele.",
    "mateIn2": "Um lance forçado primeiro (geralmente um xeque), depois o mate. Calcule as respostas possíveis do adversário.",
    "mateIn3": "Uma sequência de xeques que não deixa o adversário respirar até o mate.",
    "backRankMate": "O rei preso atrás dos próprios peões não tem janela: uma torre ou dama na última fileira dá mate.",
    "smotheredMate": "O rei está cercado pelas próprias peças e um cavalo dá o golpe final.",
    "fork": "Garfo: uma peça ataca duas ao mesmo tempo e o adversário só consegue salvar uma.",
    "pin": "Cravada: a peça não pode se mover sem expor outra mais valiosa atrás dela.",
    "discoveredCheck": "Ao mover uma peça, outra dá xeque. O adversário precisa responder ao xeque e perde o resto.",
    "hangingPiece": "Antes de calcular, procure peças sem defesa: capturar de graça é sempre o melhor começo.",
    "sacrifice": "Entregar material de propósito para abrir o rei ou ganhar mais em seguida.",
    "promotion": "O peão chega à última fileira e vira dama: a vantagem passa a ser decisiva.",
    "endgame": "No final, cada tempo conta: o rei também é uma peça ativa.",
    "material": "O lance ganha material que o adversário não consegue recuperar.",
}


def _undefended(board, sq, color):
    return not board.attackers(color, sq)


def explain_move(board, move):
    """One sentence about why `move` works (board is before the move). Does not push the move."""
    piece = board.piece_at(move.from_square)
    san = board.san(move)
    mover = board.turn
    victim = board.piece_at(move.to_square)
    if board.is_en_passant(move):
        victim = chess.Piece(chess.PAWN, not mover)
    after = board.copy()
    after.push(move)
    who = PIECE_PT[piece.piece_type].capitalize()
    if after.is_checkmate():
        return f"{san}: xeque-mate. {who} dá o xeque e o rei não tem para onde ir nem como se defender."
    parts = []
    if move.promotion:
        parts.append(f"o peão promove para {PIECE_NOUN[move.promotion]}")
    if victim:
        free = _undefended(after, move.to_square, not mover)
        parts.append(f"captura {PIECE_NOUN[victim.piece_type]}" + (" que estava sem defesa" if free else
                     (" e a troca fica a seu favor" if VALUES[victim.piece_type] > VALUES[piece.piece_type] else "")))
    if after.is_check():
        discovered = after.checkers() and move.to_square not in after.checkers()
        parts.append("dá xeque descoberto, liberando o ataque de outra peça" if discovered else "dá xeque, obrigando o adversário a responder")
    else:
        targets = [s for s in after.attacks(move.to_square)
                   if (t := after.piece_at(s)) and t.color != mover and t.piece_type not in (chess.KING, chess.PAWN)
                   and (VALUES[t.piece_type] > VALUES[piece.piece_type] or _undefended(after, s, not mover))]
        if len(targets) >= 2:
            names = " e ".join(PIECE_NOUN[after.piece_at(s).piece_type] for s in targets[:2])
            parts.append(f"ataca duas peças ao mesmo tempo ({names}): é um garfo")
    if not parts:
        parts.append("prepara a ameaça decisiva e melhora a posição")
    return f"{san}: {who} " + ", ".join(parts) + "." if not parts[0].startswith("o peão") else f"{san}: " + ", ".join(parts) + "."


def explain_solution(fen, solution, themes):
    """[{'san', 'text', 'solver'}] for the whole solution plus the theme idea."""
    board = chess.Board(fen)
    steps = []
    for i, uci in enumerate(solution):
        move = chess.Move.from_uci(uci)
        if i % 2 == 0:
            steps.append({"san": board.san(move), "solver": True, "text": explain_move(board, move)})
        else:
            steps.append({"san": board.san(move), "solver": False,
                          "text": f"{board.san(move)}: a resposta do adversário (forçada ou a melhor que ele tem)."})
        board.push(move)
    idea = next((THEME_IDEA[t] for t in themes if t in THEME_IDEA), THEME_IDEA["material"])
    return {"steps": steps, "idea": idea}
