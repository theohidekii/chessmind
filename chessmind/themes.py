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
