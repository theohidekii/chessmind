"""Puzzle API: choose a puzzle, check moves, hints, solution, results."""
import chess

from ..study import puzzles as pz
from ..study import themes
from .chessapi import ApiError


def refute(ctx, bank, pid, step, uci):
    """Why a wrong move fails: the opponent's best reply to it (needs Stockfish; None when unavailable)."""
    try:
        puzzle = bank.get(pid)
        board = chess.Board(puzzle["fen"])
        for m in puzzle["solution"][:step]:
            board.push_uci(m)
        move = chess.Move.from_uci(uci)
        if move.promotion is None and board.piece_type_at(move.from_square) == chess.PAWN and chess.square_rank(move.to_square) in (0, 7):
            move.promotion = chess.QUEEN
        san = board.san(move)
        board.push(move)
        if board.is_game_over():
            return None
        reply = ctx.practice.reply(board.fen())
        gain = themes.VALUES.get(chess.Board(board.fen()).piece_type_at(chess.Move.from_uci(reply["uci"]).to_square), 0)
        text = f"Depois de {san}, o adversário responde {reply['san']}."
        if reply.get("checkmate"):
            text = f"Depois de {san}, o adversário dá mate com {reply['san']}."
        elif gain:
            text += " Você perde material."
        return text
    except Exception:
        return None


def register(router):
    def banks(req):
        return req.ctx.puzzles, req.ctx.mistakes()

    def wrap(fn):
        try:
            return fn()
        except pz.PuzzleError as e:
            raise ApiError(404 if "não encontrado" in str(e) else 400, str(e))
        except KeyError:
            raise ApiError(404, "Puzzle não encontrado.")

    @router.get("/api/puzzles/catalogue")
    def catalogue(req):
        return req.ctx.puzzles.catalogue()

    @router.get("/api/puzzles/next")
    def next_puzzle(req):
        bank, mistakes = banks(req)
        q = req.query
        exclude = tuple(x for x in q.get("exclude", "").split(",") if x)

        def pick():
            if q.get("mode") == "mistakes":
                return mistakes.public(mistakes.pick(exclude))
            level = int(q["level"]) if q.get("level") else None
            return bank.public(bank.pick(q.get("theme") or None, level, q.get("mode", "mix"), exclude))
        return wrap(pick)

    @router.post("/api/puzzles/check")
    def check(req):
        d = req.json()
        bank, mistakes = banks(req)
        pid = d.get("id", "")
        if pid.startswith(pz.MISTAKE_PREFIX):
            return wrap(lambda: mistakes.check(pid, d.get("uci", "")))
        res = wrap(lambda: bank.check(pid, int(d.get("step", 0)), d.get("uci", "")))
        if not res["correct"]:
            res["refutation"] = refute(req.ctx, bank, pid, int(d.get("step", 0)), d.get("uci", ""))
        return res

    @router.post("/api/puzzles/hint")
    def hint(req):
        d = req.json()
        bank, mistakes = banks(req)
        pid = d.get("id", "")
        if pid.startswith(pz.MISTAKE_PREFIX):
            return wrap(lambda: mistakes.hint(pid))
        return wrap(lambda: bank.hint(pid, int(d.get("step", 0))))

    @router.post("/api/puzzles/solution")
    def solution(req):
        d = req.json()
        bank, mistakes = banks(req)
        pid = d.get("id", "")
        if pid.startswith(pz.MISTAKE_PREFIX):
            return wrap(lambda: mistakes.solution(pid))
        return wrap(lambda: bank.solution(pid, int(d.get("step", 0))))

    @router.post("/api/puzzles/result")
    def result(req):
        d = req.json()
        bank, mistakes = banks(req)
        pid = d.get("id", "")
        if pid.startswith(pz.MISTAKE_PREFIX):
            return wrap(lambda: {"mistakes": mistakes.record(pid, bool(d.get("solved")))})
        return wrap(lambda: {"stats": bank.record(pid, bool(d.get("solved")), int(d.get("hints", 0)), int(d.get("tries", 1)))})
