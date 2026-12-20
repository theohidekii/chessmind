"""Generates the built-in tactics puzzles (chessmind/data/puzzles.json).

    python scripts/generate_puzzles.py --target 360 --workers 6

How: two weak Stockfish players (UCI_Elo 1320-1750) play each other from random openings and blunder
a lot. After every move the position is analysed at full strength. A position becomes a puzzle when
  1. the side to move now has a clearly winning line (>= +3.00 or mate),
  2. the previous move was the blunder (the mover was not already lost before it),
  3. the winning move is the ONLY good move (second best is >= 2.00 worse) or it is a mate,
and the line is followed for up to 3 solver moves, as long as every solver move stays unique.
Themes and difficulty come from chessmind.themes. Nothing is copied from any puzzle database.
"""
import argparse
import hashlib
import json
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import chess  # noqa: E402
import chess.engine  # noqa: E402

from chessmind import config, themes  # noqa: E402
from chessmind.theory.openings import _OPENINGS  # noqa: E402

DEPTH = 14
SCAN_DEPTH = 10          # quick scan of every position; candidates are re-checked deeper
WIN_CP = 300             # the solver must be winning by at least this much
UNIQUE_GAP = 200         # best move must beat the 2nd best by this much (unless it mates)
STEP_GAP = 150           # same, for the later solver moves
MATE = 9000
OUT = ROOT / "chessmind" / "data" / "puzzles.json"


def cp(info, pov):
    return info["score"].pov(pov).score(mate_score=10000)


def placement_key(fen):
    return fen.split(" ")[0] + " " + fen.split(" ")[1]


def build_solution(engine, board, first_infos):
    """Follows the engine's best line; returns the solution (solver first, odd length) or None."""
    solver = board.turn
    sol, b, infos = [], board.copy(), first_infos
    for _ in range(3):
        move = infos[0]["pv"][0]
        sol.append(move)
        b.push(move)
        if b.is_game_over():
            break
        reply = engine.analyse(b, chess.engine.Limit(depth=DEPTH))["pv"][0]
        sol.append(reply)
        b.push(reply)
        if b.is_game_over():
            break
        infos = engine.analyse(b, chess.engine.Limit(depth=DEPTH), multipv=2)
        best = cp(infos[0], solver)
        second = cp(infos[1], solver) if len(infos) > 1 else -99999
        if best < WIN_CP or (best < MATE and best - second < STEP_GAP):
            break
    if len(sol) % 2 == 0:
        sol.pop()
    if not sol:
        return None
    # the solution must end with a solver move that leaves the opponent still to play, or mate
    check = board.copy()
    for m in sol:
        if m not in check.legal_moves:
            return None
        check.push(m)
    if check.is_stalemate():
        return None
    return sol


TACTICAL = {"fork", "pin", "promotion", "sacrifice", "discoveredCheck", "backRankMate", "smotheredMate"}


def interesting(p):
    """Worth keeping: a mate, a tactic with a name, or a line of 2+ solver moves.
    (A one-move 'take the loose piece' puzzle is kept only occasionally.)"""
    th = set(p["themes"])
    return bool(th & TACTICAL) or any(t.startswith("mate") for t in th) or p["solver_moves"] >= 2


def make_puzzle(board_before, lead, board, solution):
    th = themes.detect_themes(board, solution)
    return {
        "id": hashlib.sha1(board.fen().encode()).hexdigest()[:10],
        "fen": board.fen(),
        "lead": {"fen": board_before.fen(), "move": lead.uci()},   # the opponent's last move (the blunder)
        "solution": [m.uci() for m in solution],
        "themes": th,
        "level": themes.difficulty(board, solution, th),
        "to_move": "w" if board.turn == chess.WHITE else "b",
        "solver_moves": (len(solution) + 1) // 2,
    }


def play_game(engine, rng, found):
    """One self-play game. Players mostly play the engine's best move, but sometimes a worse one or a
    random one, so tactics appear often. Every position is analysed once (depth 10, 4 lines): the
    same analysis picks the move and looks for a puzzle."""
    b = chess.Board()
    _, line = rng.choice(_OPENINGS)
    for san in line.split()[:rng.randint(2, 8)]:
        b.push_san(san)
    prev_eval = None                       # eval (for the side that just moved) before its move
    last_candidate_ply = -99
    while not b.is_game_over(claim_draw=True) and b.ply() < 100:
        infos = [i for i in engine.analyse(b, chess.engine.Limit(depth=SCAN_DEPTH), multipv=4) if "pv" in i]
        if not infos:
            break
        solver = b.turn
        best = cp(infos[0], solver)
        second = cp(infos[1], solver) if len(infos) > 1 else -99999
        quick_ok = best >= WIN_CP and (best >= MATE or best - second >= UNIQUE_GAP)
        if (quick_ok and prev_eval is not None and prev_eval >= -150 and b.move_stack
                and b.ply() - last_candidate_ply >= 6 and b.legal_moves.count() >= 2):
            # confirm at a higher depth before spending time on the solution
            deep = [i for i in engine.analyse(b, chess.engine.Limit(depth=16), multipv=3) if "pv" in i]
            dbest = cp(deep[0], solver)
            dsecond = cp(deep[1], solver) if len(deep) > 1 else -99999
            if dbest >= WIN_CP and (dbest >= MATE or dbest - dsecond >= UNIQUE_GAP):
                lead, before = b.peek(), b.copy()
                before.pop()
                sol = build_solution(engine, b, deep)
                if sol:
                    puzzle = make_puzzle(before, lead, b, sol)
                    if interesting(puzzle) or rng.random() < 0.10:
                        found.append(puzzle)
                        last_candidate_ply = b.ply()
        prev_eval = best
        r = rng.random()
        moves = [i["pv"][0] for i in infos]
        if r < 0.02:
            move = rng.choice(list(b.legal_moves))          # a rare real blunder
        elif r < 0.34 and len(moves) > 1:
            move = rng.choice(moves[1:])                     # a worse but plausible move: hides real tactics
        else:
            move = moves[0]
        b.push(move)
    return found


def worker(seed, games):
    rng = random.Random(seed)
    engine = chess.engine.SimpleEngine.popen_uci(config.find_stockfish(), creationflags=0x4000 | 0x08000000)
    engine.configure({"Threads": 1, "Hash": 32})
    found = []
    try:
        for _ in range(games):
            play_game(engine, rng, found)
    finally:
        engine.quit()
    return found


def select(puzzles, target):
    """Removes duplicates and caps each theme/level so the set is varied."""
    seen, unique = set(), []
    for p in puzzles:
        k = placement_key(p["fen"])
        if k not in seen:
            seen.add(k)
            unique.append(p)
    random.Random(7).shuffle(unique)
    caps = {"mateIn1": 0.10, "hangingPiece": 0.12, "material": 0.12}
    out, count = [], {}
    for p in unique:
        main = p["themes"][0]
        if count.get(main, 0) >= max(3, int(target * caps.get(main, 0.18))):
            continue
        count[main] = count.get(main, 0) + 1
        out.append(p)
        if len(out) >= target:
            break
    return sorted(out, key=lambda p: (p["level"], p["id"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", type=int, default=360)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--chunk", type=int, default=4, help="games per task")
    ap.add_argument("--max-minutes", type=float, default=90)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--raw", type=Path, help="also dump every candidate here (and reuse it with --from-raw)")
    ap.add_argument("--from-raw", type=Path, help="skip playing: select from a previous --raw dump")
    args = ap.parse_args()
    start, seed, found = time.time(), int(time.time()), []
    wanted = int(args.target * 2.2)                 # collect extra, then pick a varied subset
    if args.from_raw:
        found = json.loads(args.from_raw.read_text(encoding="utf-8"))
        wanted = 0
    with ProcessPoolExecutor(args.workers) as pool:
        pending = {pool.submit(worker, seed + i, args.chunk) for i in range(args.workers)} if wanted else set()
        n = args.workers
        while pending:
            for fut in as_completed(pending):
                pending.discard(fut)
                found += fut.result()
                print(f"[{(time.time() - start) / 60:5.1f} min] {len(found)} candidates", flush=True)
                if args.raw:
                    args.raw.write_text(json.dumps(found), encoding="utf-8")
                if len(found) < wanted and (time.time() - start) / 60 < args.max_minutes:
                    n += 1
                    pending.add(pool.submit(worker, seed + n, args.chunk))
                break
    chosen = select(found, args.target)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"version": 1, "engine": "Stockfish", "puzzles": chosen},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    by_theme = {}
    for p in chosen:
        by_theme[p["themes"][0]] = by_theme.get(p["themes"][0], 0) + 1
    print(f"saved {len(chosen)} puzzles to {args.out}\nby main theme: {by_theme}")
    print("by level:", {lv: sum(1 for p in chosen if p['level'] == lv) for lv in range(1, 6)})


if __name__ == "__main__":
    main()
