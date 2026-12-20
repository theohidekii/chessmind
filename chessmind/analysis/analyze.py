"""Analyses a finished game (e.g. imported from chess.com) with Stockfish and saves it like a coached game.

Every position is analysed once. The evaluation of position i+1 is also the value of the move that led
to it, so a game of N plies costs N+1 short analyses, and every move gets an advantage figure for the
replay, not only yours.
"""
import io
import json
import time
from dataclasses import asdict

import chess
import chess.engine
import chess.pgn

from . import review
from ..config import find_stockfish
from ..theory.openings import opening_name

MATE_PAWNS = 10.0


def _white_pawns(board, info):
    """Evaluation in pawns from White's point of view (mate = +-10)."""
    if board.is_checkmate():
        return -MATE_PAWNS if board.turn == chess.WHITE else MATE_PAWNS
    if board.is_game_over():
        return 0.0
    return max(-MATE_PAWNS, min(MATE_PAWNS, info["score"].white().score(mate_score=1000) / 100))


def _text(board, info, pawns):
    if not board.is_game_over() and info["score"].white().is_mate():
        return f"#{info['score'].white().mate()}"
    return f"{pawns:+.2f}"


def analyze(pgn_text, me_white, engine, seconds=0.2, tick=None):
    """(MoveReview list, eval texts per ply, final board, PGN game)."""
    game = chess.pgn.read_game(io.StringIO(pgn_text))
    moves = list(game.mainline_moves())
    boards = [game.board()]
    for m in moves:
        b = boards[-1].copy()
        b.push(m)
        boards.append(b)
    mine = chess.WHITE if me_white else chess.BLACK
    infos, white, seconds_best = [], [], {}
    for i, b in enumerate(boards):
        info = None
        if not b.is_game_over():
            if i < len(moves) and b.turn == mine:            # your positions: two lines, to tell a "great" move apart
                lines = engine.analyse(b, chess.engine.Limit(time=seconds), multipv=2)
                info = lines[0]
                if len(lines) > 1:
                    seconds_best[i] = lines[1]["score"].pov(mine).score(mate_score=1000) / 100
            else:
                info = engine.analyse(b, chess.engine.Limit(time=seconds))
        infos.append(info)
        white.append(_white_pawns(b, info))
        if tick:
            tick(i + 1, len(boards))
    out = []
    for i, move in enumerate(moves):
        before = boards[i]
        if before.turn != mine:
            continue
        sign = 1 if mine == chess.WHITE else -1
        top = infos[i]["pv"][0]
        ev_best, ev_played = sign * white[i], sign * white[i + 1]
        ev_best = max(ev_best, ev_played)                       # search noise must not make a move "better than best"
        label, loss = review.classify(ev_best, ev_played, move == top)
        label = review.refine(before, move, label, ev_best, ev_played, seconds_best.get(i))
        number = f"{before.fullmove_number}." if before.turn == chess.WHITE else f"{before.fullmove_number}..."
        out.append(review.MoveReview(number=number, san=before.san(move), best_san=before.san(top),
                                     ev_best=round(ev_best, 2), ev_played=round(ev_played, 2), loss=round(loss, 1),
                                     label=label, fen_before=before.fen(),
                                     line=[before.variation_san(infos[i]["pv"][:6])], uci=move.uci()))
    texts = [_text(b, infos[i], white[i]) for i, b in enumerate(boards)]
    return out, texts, boards[-1], game


def import_game(row, engine, seconds=0.2, tick=None, games_dir=None):
    """Analyses `row` (from chesscom.normalize) and writes games/<stamp>.json + .pgn. Returns the stamp."""
    games_dir = games_dir or review.GAMES_DIR
    games_dir.mkdir(exist_ok=True)
    me_white = row["color"] == "white"
    moves, texts, board, game = analyze(row["pgn"], me_white, engine, seconds, tick)
    rev = review.GameReview(me_white)
    rev.moves = moves
    rev.opponent = row["opponent"]
    rev.outcome = row["outcome"]
    summary = rev.summary(board)
    summary["result"] = game.headers.get("Result") if game.headers.get("Result") != "*" else None
    summary["opening"] = row.get("opening") or summary.get("opening")
    k = 0
    while (games_dir / f"{time.strftime('%Y%m%d-%H%M%S', time.localtime(row['end'] + k))}.json").exists():
        k += 1                                               # two games finished in the same second
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(row["end"] + k))
    by_fen = {m.fen_before: m for m in moves}
    node, b = game, game.board()
    i = 0
    while node.variations:
        node = node.variations[0]
        i += 1
        mr = by_fen.get(b.fen())
        label = f" {review.LABELS_PT[mr.label]}" if mr and mr.san == b.san(node.move) else ""
        node.comment = f"[%eval {texts[i]}]{label}"
        if label and mr.label in review.NAG:
            node.nags.add(review.NAG[mr.label])
        b.push(node.move)
    game.headers["Event"] = "chess.com"
    data = dict(date=stamp, summary=summary, moves=[asdict(m) for m in moves],
                source={"site": "chess.com", "id": row["id"], "url": row.get("url"),
                        "time_class": row.get("time_class"), "rating": row.get("rating")})
    (games_dir / f"{stamp}.pgn").write_text(str(game), encoding="utf-8")
    (games_dir / f"{stamp}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return stamp


def open_engine():
    flags = 0x4000 | 0x08000000                 # below-normal priority, no console window: never starves the coach
    engine = chess.engine.SimpleEngine.popen_uci(find_stockfish(), creationflags=flags)
    engine.configure({"Threads": 1, "Hash": 64})
    return engine
