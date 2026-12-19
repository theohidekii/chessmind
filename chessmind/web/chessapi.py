"""Chess helpers behind the API: legal moves, applying a move, SAN lines, engine replies.

Everything here is plain python-chess, so the front end never needs its own chess rules.
"""
import chess
import chess.engine

from ..config import find_stockfish


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status, self.message = status, message


def board_from(fen):
    try:
        return chess.Board(fen)
    except ValueError:
        raise ApiError(400, "Posição inválida (FEN).")


def legal_map(fen):
    """{'e2': ['e3', 'e4'], ...} plus the squares that need a promotion choice."""
    board = board_from(fen)
    moves, promos = {}, set()
    for m in board.legal_moves:
        frm, to = chess.square_name(m.from_square), chess.square_name(m.to_square)
        if to not in moves.setdefault(frm, []):
            moves[frm].append(to)
        if m.promotion:
            promos.add(frm + to)
    return {"moves": moves, "promotions": sorted(promos), "turn": "w" if board.turn else "b"}


def parse_uci(board, uci):
    try:
        move = chess.Move.from_uci(uci)
    except ValueError:
        raise ApiError(400, "Lance inválido.")
    # a pawn reaching the last rank without a piece letter means "promote to queen"
    piece = board.piece_at(move.from_square)
    if piece and piece.piece_type == chess.PAWN and chess.square_rank(move.to_square) in (0, 7) and not move.promotion:
        move = chess.Move(move.from_square, move.to_square, chess.QUEEN)
    if move not in board.legal_moves:
        raise ApiError(400, "Lance ilegal.")
    return move


def describe(board, move):
    """Facts about `move` played on `board` (before it is pushed)."""
    san = board.san(move)
    captured = board.piece_at(move.to_square)
    if board.is_en_passant(move):
        captured = chess.Piece(chess.PAWN, not board.turn)
    after = board.copy()
    after.push(move)
    return {
        "uci": move.uci(), "san": san, "fen": after.fen(),
        "capture": captured is not None,
        "castle": board.is_castling(move),
        "check": after.is_check(),
        "checkmate": after.is_checkmate(),
        "stalemate": after.is_stalemate(),
        "over": after.is_game_over(claim_draw=False),
        "insufficient": after.is_insufficient_material(),
        "turn": "w" if after.turn else "b",
    }


def apply_move(fen, uci):
    board = board_from(fen)
    return describe(board, parse_uci(board, uci))


def play_line(fen, sans):
    """Plays a list of SAN moves; returns [{san, uci, fen}] (fen AFTER each move). Raises on a bad move."""
    board = board_from(fen)
    out = []
    for san in sans:
        try:
            move = board.parse_san(san)
        except ValueError:
            raise ApiError(400, f"Lance inválido na linha: {san}")
        info = describe(board, move)
        board.push(move)
        out.append({"san": info["san"], "uci": info["uci"], "fen": info["fen"]})
    return out


class PracticeEngine:
    """A small Stockfish for practice positions (endgames, lessons). Created on first use."""

    def __init__(self):
        self._engine = None

    def _get(self):
        if self._engine is None:
            flags = 0x4000 | 0x08000000
            self._engine = chess.engine.SimpleEngine.popen_uci(find_stockfish(), creationflags=flags)
            self._engine.configure({"Threads": 1, "Hash": 32})
        return self._engine

    def reply(self, fen, elo=None, seconds=0.25):
        board = board_from(fen)
        if board.is_game_over():
            raise ApiError(409, "A partida terminou.")
        engine = self._get()
        if elo:
            engine.configure({"UCI_LimitStrength": True, "UCI_Elo": max(1320, min(3190, int(elo)))})
        else:
            engine.configure({"UCI_LimitStrength": False})
        move = engine.play(board, chess.engine.Limit(time=seconds)).move
        return describe(board, move)

    def evaluate(self, fen, seconds=0.2):
        """Score in pawns from the side to move's point of view."""
        board = board_from(fen)
        info = self._get().analyse(board, chess.engine.Limit(time=seconds))
        return info["score"].pov(board.turn).score(mate_score=1000) / 100

    def close(self):
        if self._engine is not None:
            try:
                self._engine.quit()
            except Exception:
                pass
            self._engine = None
