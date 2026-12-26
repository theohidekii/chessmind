"""Renders the README screenshots (docs/images/*.png) from the real web UI with sample data.

    python scripts/make_screenshots.py

Uses Playwright with the installed Chrome (headless). No real games, accounts or paths are used:
the sample games, opponents and coach messages below are made up, and the Settings page (which
shows local paths) is deliberately not captured.
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHESSMIND_LOG_DIR", tempfile.mkdtemp(prefix="chessmind-shots-"))

import chess  # noqa: E402
import chess.pgn  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

from chessmind.study import puzzles
from chessmind import review  # noqa: E402
from chessmind.bot.pwsource import CHROME_PATHS  # noqa: E402
from chessmind.web.controller import Controller  # noqa: E402
from chessmind.web.routes import build_router  # noqa: E402
from chessmind.web.server import WebApp  # noqa: E402

OUT = ROOT / "docs" / "images"
SIZE = {"width": 1380, "height": 900}
ITALIAN = "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d3 d6 O-O O-O Re1 a6 Bb3 Ba7 h3 h6 Nbd2 Re8".split()
GRADES = {0: "best", 2: "best", 4: "best", 6: "excellent", 8: "good", 10: "best", 12: "excellent", 14: "good",
          16: "inaccuracy", 18: "best"}
BEST_INSTEAD = {16: "Nbd2"}


def write_sample_games(folder):
    """Twelve made-up games (so the trend chart has something to show) plus one full replay."""
    folder.mkdir(parents=True, exist_ok=True)
    board, moves, replay = chess.Board(), [], chess.Board()
    for i, san in enumerate(ITALIAN):
        if i in GRADES:
            fen = replay.fen()
            best = BEST_INSTEAD.get(i, san)
            moves.append(dict(number=f"{i // 2 + 1}.", san=san, best_san=best, ev_best=0.35, loss=0.0 if best == san else 0.12,
                              ev_played=0.35 if best == san else 0.23, label=GRADES[i], fen_before=fen, line=[f"{i // 2 + 1}. {best} Re8"]))
        replay.push_san(san)
    game = chess.pgn.Game()
    game.headers.update(Event="ChessMind", Date="2026.01.12", White="?", Black="Bot A")
    node = game
    evals = [0.2, 0.2, 0.3, 0.2, 0.3, 0.3, 0.4, 0.3, 0.35, 0.3, 0.4, 0.4, 0.5, 0.4, 0.5, 0.5, 0.45, 0.55, 0.6, 0.6]
    for i, san in enumerate(ITALIAN):
        node = node.add_variation(board.parse_san(san))
        node.comment = f"[%eval {evals[i]}]"
        board.push(node.move)
    stamp = "20260112-201500"
    worst = [m for m in moves if m["label"] == "inaccuracy"]
    (folder / f"{stamp}.pgn").write_text(str(game), encoding="utf-8")
    summary = dict(moves=len(moves), accuracy=96.4, counts=dict(best=5, excellent=2, good=2, inaccuracy=1, mistake=0, blunder=0),
                   worst=worst, opening="Italian Game", result="1-0", outcome="win",
                   opponent={"name": "Bot A", "rating": 1600}, user_color="white")
    (folder / f"{stamp}.json").write_text(json.dumps(dict(date=stamp, summary=summary, moves=moves)), encoding="utf-8")
    accs = [88, 91, 84, 93, 90, 95, 92, 97, 94, 96, 93]
    names = [("Bot B", 1200), ("Bot A", 1600), ("Bot C", 1900)]
    for i, acc in enumerate(accs):
        s = dict(moves=24, accuracy=acc, counts={}, worst=[], opening=["Sicilian Defense", "Queen's Gambit", "Caro-Kann Defense"][i % 3],
                 outcome="win" if i % 4 else "loss", opponent={"name": names[i % 3][0], "rating": names[i % 3][1]}, user_color="white")
        date = f"202601{i + 1:02d}-18{i:02d}00"
        (folder / f"{date}.json").write_text(json.dumps(dict(date=date, summary=s, moves=[])), encoding="utf-8")


def coach_messages(ctrl):
    fen = "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4"
    ctrl.state["running"] = True
    ctrl.q.put(("orient", True))
    ctrl.q.put(("status", "Sua vez."))
    ctrl.q.put(("sugg", fen, [("h5f7", "Qxf7#", "#1"), ("c4f7", "Bxf7+", "+3.10"), ("h5f3", "Qf3", "+0.40")]))
    ctrl.q.put(("line", "4. Qxf7#  (livro de aberturas)"))
    ctrl.q.put(("lastmove", "3.", "Bc4", "excellent", 0.4, "Bc4"))
    ctrl.q.put(("strength", 2400, "Bot A"))
    ctrl.q.put(("alive", time.time()))


def main():
    tmp = Path(tempfile.mkdtemp(prefix="chessmind-shots-"))
    games = tmp / "games"
    write_sample_games(games)
    review.GAMES_DIR = games
    progress = puzzles.Progress(tmp / "puzzles.json")
    bank = puzzles.PuzzleBank(progress=progress)
    for i, pid in enumerate(list(bank.puzzles)[:8]):
        progress.record(pid, True, now=time.time() - 60 * i)
    ctrl = Controller(settings_path=tmp / "settings.json", puzzle_bank=bank)
    app = WebApp(ctrl, build_router(), keep_alive=True)
    app.start(0)
    chrome = next(p for p in CHROME_PATHS if p and os.path.exists(p))
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=chrome, headless=True)
            page = browser.new_page(viewport=SIZE, device_scale_factor=1)

            def shot(name, hash_, ready, settle=1.0, after=None):
                page.goto(f"{app.url()}#/{hash_}")
                page.reload()
                page.wait_for_selector(ready, timeout=10000)
                if after:
                    after()
                time.sleep(settle)
                page.screenshot(path=str(OUT / name))
                print("saved", name)

            coach_messages(ctrl)
            shot("main.png", "jogar", ".moves li", settle=1.6)
            shot("puzzles.png", "puzzles", ".pr-side.lobby", settle=1.4)
            shot("learn.png", "aprender", ".trackrow", settle=1.2)

            def to_move_eight():
                for _ in range(8):
                    page.keyboard.press("ArrowRight")
                    time.sleep(0.12)
            shot("opening.png", "aprender/aberturas/italiana", ".moveline .mv", settle=1.0, after=to_move_eight)
            shot("games.png", "partidas", ".gamerow", settle=1.0)
            shot("profile.png", "inicio", ".profile .wk-card, .profile .statrow", settle=1.2)
            shot("repertoire.png", "aprender/aberturas", ".rep-card", settle=0.8)

            def to_critical():
                page.locator(".sheet .tools button").first.click()
            shot("review.png", "partidas/20260112-201500", ".moveline .mv", settle=1.0, after=to_critical)
            browser.close()
    finally:
        app.stop()


if __name__ == "__main__":
    main()
