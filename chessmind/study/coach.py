"""The teacher in the game review: why a move was bad and what the better one did, in plain pt-BR.

Rules on the position only (no engine, no API). Every sentence has to be something the board proves; when no
rule applies, it says less instead of guessing.
"""
import chess

from .themes import PIECE_PT, VALUES, explain_move

TEACH = ("inaccuracy", "mistake", "blunder")


def _mine(piece):
    """'o seu cavalo' / 'a sua torre'."""
    article, noun = PIECE_PT[piece.piece_type].split(" ")
    return f"{article} {'sua' if article == 'a' else 'seu'} {noun}"


def _mate_reply(after):
    for move in after.legal_moves:
        if after.gives_check(move):
            after.push(move)
            mate = after.is_checkmate()
            after.pop()
            if mate:
                return move
    return None


def _free_capture(board, move):
    """(reply, victim) when the opponent now comes out at least 2 points ahead with one capture, else None."""
    taken = board.piece_at(move.to_square)
    already = VALUES[taken.piece_type] if taken else 0            # what the move itself won: a trade is not a loss
    after = board.copy()
    after.push(move)
    found, best = None, 1
    for reply in after.legal_moves:
        victim, hitter = after.piece_at(reply.to_square), after.piece_at(reply.from_square)
        if victim is None:
            continue
        test = after.copy()
        test.push(reply)
        recapture = any(m.to_square == reply.to_square for m in test.legal_moves)
        net = VALUES[victim.piece_type] - (VALUES[hitter.piece_type] if recapture else 0) - already
        if net > best:
            found, best = (reply, victim), net
    return found


def _problem(board, move, ev_best, ev_played, best):
    after = board.copy()
    after.push(move)
    mate = _mate_reply(after)
    if mate:
        return (f"Esse lance permite xeque-mate na hora: {after.san(mate)}.",
                "Antes de jogar, olhe todos os xeques que o adversário vai ter.")
    free = _free_capture(board, move)
    if free:
        reply, victim = free
        return (f"Depois dele, {after.san(reply)} ganha material: {_mine(victim)} em "
                f"{chess.square_name(reply.to_square)} fica sem proteção suficiente.",
                "Pergunte sempre: se eu jogar isso, o que o adversário captura?")
    if best is not None and ev_best >= 10 and ev_played < 10:
        return ("Havia um mate forçado e ele passou.", "Quando o rei adversário está exposto, calcule primeiro todos os xeques.")
    if best is not None and board.is_capture(best) and ev_best - ev_played >= 1.5:
        return ("Havia uma captura muito forte na posição e ela passou.", "Liste xeques e capturas antes de pensar em outra coisa.")
    piece = board.piece_at(move.from_square)
    if board.fullmove_number <= 10 and piece.piece_type == chess.QUEEN:
        return ("A dama saiu cedo: o adversário desenvolve peças atacando ela e você perde tempo.",
                "Na abertura, desenvolva cavalos e bispos antes da dama.")
    if board.fullmove_number <= 15 and piece.piece_type == chess.KING and not board.is_castling(move) and board.has_castling_rights(board.turn):
        return ("Mover o rei agora tira o direito de fazer o roque.", "Rocar cedo protege o rei e ativa a torre.")
    if ev_best >= 1.5 and ev_played <= 0.5:
        return ("Você estava melhor e este lance devolveu a vantagem.", "Com vantagem, jogue seguro e confira as ameaças.")
    return ("Não perde material na hora, mas piora a posição.", "Compare os dois lances: qual deixa suas peças mais ativas e o rei mais seguro?")


def _why(board, move):
    """What the better move does."""
    san = board.san(move)
    piece = board.piece_at(move.from_square)
    after = board.copy()
    after.push(move)
    text = explain_move(board, move)
    if "ameaça decisiva" not in text:                 # it captures, checks, mates, promotes or forks
        head, rest = text.split(": ", 1)                 # "exd5: o peão..." reads better after the colon
        return f"{head}: {rest[0].lower()}{rest[1:]}"
    home = 0 if board.turn == chess.WHITE else 7
    if board.is_castling(move):
        return f"{san}: o roque tira o rei do centro e põe a torre em jogo."
    if board.is_attacked_by(not board.turn, move.from_square) and not after.is_attacked_by(after.turn, move.to_square):
        return f"{san}: tira {PIECE_PT[piece.piece_type]} do ataque e leva para uma casa segura."
    if piece.piece_type in (chess.KNIGHT, chess.BISHOP) and chess.square_rank(move.from_square) == home:
        return f"{san}: desenvolve {PIECE_PT[piece.piece_type]}, que ainda estava parado."
    if piece.piece_type == chess.PAWN and move.to_square in (chess.D4, chess.E4, chess.D5, chess.E5):
        return f"{san}: ocupa o centro e abre espaço para as peças."
    targets = [after.piece_at(s) for s in after.attacks(move.to_square)]
    threat = next((t for t in targets if t and t.color != board.turn and VALUES[t.piece_type] > VALUES[piece.piece_type]), None)
    if threat:
        return f"{san}: ameaça {PIECE_PT[threat.piece_type]} e obriga o adversário a reagir."
    return f"{san}: mantém as peças coordenadas sem criar fraquezas."


def review(move):
    """`move`: a saved graded move (MoveReview as a dict). {problem, tip, best} or None when there is nothing to teach."""
    if move.get("label") not in TEACH:
        return None
    try:
        board = chess.Board(move["fen_before"])
        played = board.parse_san(move["san"])
    except (KeyError, ValueError):
        return None
    try:
        best = board.parse_san(move.get("best_san") or "")
    except ValueError:
        best = None
    problem, tip = _problem(board, played, move.get("ev_best", 0), move.get("ev_played", 0), best)
    return {"problem": problem, "tip": tip, "best": _why(board, best) if best is not None else None}
