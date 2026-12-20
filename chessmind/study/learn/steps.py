"""Small constructors for lesson steps (kept terse so the content stays readable)."""
START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
LONE = "7k/8/8/8/8/8/8/K7 w - - 0 1"        # kings in the corners (for lone-piece diagrams)


def show(text="", fen=None, line=None, title="", arrows=(), marks=None, flip=False):
    """Static diagram. `line` = SAN moves played from the start position (instead of a FEN)."""
    return {"kind": "show", "fen": fen, "line": line, "title": title, "text": text,
            "arrows": [list(a) for a in arrows], "marks": marks or {}, "flip": flip}


def explore(text, fen, side=None, flip=False):
    """The learner may move any legal piece of the side to move, just to see how it goes."""
    return {"kind": "explore", "fen": fen, "text": text, "side": side, "flip": flip}


def try_(prompt, fen, answers, ok="", hint="", wrong="Tente de novo.",
         wrong_by=None, reply=None, flip=False, title=""):
    """The learner must play one of `answers` (UCI). `reply` is played back by the opponent afterwards."""
    return {"kind": "try", "fen": fen, "text": prompt, "answers": list(answers), "ok": ok, "hint": hint,
            "wrong": wrong, "wrong_by": wrong_by or {}, "reply": reply, "flip": flip, "title": title}


def play(text, fen, goal="mate", elo=None, ok="", fail="", flip=False, title=""):
    """Play it out against the engine. goal: 'mate' (deliver checkmate) or 'promote'."""
    return {"kind": "play", "fen": fen, "text": text, "goal": goal, "elo": elo, "ok": ok, "fail": fail,
            "flip": flip, "title": title}


def line(moves, text="", comments=None, fen=None, title="", flip=False):
    moves = moves.split() if isinstance(moves, str) else list(moves)
    """Step through a sequence of moves (SAN) with a comment at chosen plies (0-based)."""
    return {"kind": "line", "fen": fen, "moves": moves, "text": text, "comments": comments or {},
            "title": title, "flip": flip}


def lesson(id, title, summary, steps, minutes=None):
    return {"id": id, "title": title, "summary": summary, "steps": steps,
            "minutes": minutes or max(2, len(steps))}


def after(fen, *ucis):
    """FEN after playing `ucis` from `fen` (so a lesson can chain positions without hand-typing them)."""
    import chess
    b = chess.Board(fen)
    for u in ucis:
        b.push_uci(u)
    return b.fen()
