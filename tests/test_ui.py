"""The web UI in a real (headless) Chrome: navigation, a puzzle, a lesson step, the opening trainer."""
import time

import chess
import pytest

from chessmind import puzzles as pz
from chessmind.pwsource import CHROME_PATHS
from chessmind.web.controller import Controller
from chessmind.web.routes import build_router
from chessmind.web.server import WebApp

pw_api = pytest.importorskip("playwright.sync_api")
CHROME = next((p for p in CHROME_PATHS if p and __import__("os").path.exists(p)), None)
pytestmark = pytest.mark.skipif(CHROME is None, reason="Chrome not installed")


@pytest.fixture(scope="module")
def browser():
    with pw_api.sync_playwright() as p:          # one Playwright per module: a second start breaks on Windows
        b = p.chromium.launch(executable_path=CHROME, headless=True)
        yield b
        b.close()


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("ui")
    bank = pz.PuzzleBank(progress=pz.Progress(tmp / "puz.json"))
    ctrl = Controller(settings_path=tmp / "s.json", puzzle_bank=bank)
    web = WebApp(ctrl, build_router(), keep_alive=True)
    web.start(0)
    yield web
    web.stop()


@pytest.fixture
def page(browser, app):
    pg = browser.new_page(viewport={"width": 1380, "height": 900})
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and pg.errors.append(m.text))
    yield pg
    assert not pg.errors, pg.errors
    pg.close()


def xy(page, sq, flipped):
    box = page.locator(".board svg").first.bounding_box()
    f, r = "abcdefgh".index(sq[0]), int(sq[1]) - 1
    col, row = (7 - f, r) if flipped else (f, 7 - r)
    return box["x"] + (col + .5) * box["width"] / 8, box["y"] + (row + .5) * box["height"] / 8


def move(page, uci, flipped=False):
    page.mouse.click(*xy(page, uci[:2], flipped))
    time.sleep(0.2)
    page.mouse.click(*xy(page, uci[2:4], flipped))


def test_every_tab_opens(page, app):
    for route, marker in [("jogar", ".statusline"), ("puzzles", "[data-state=ready]"), ("aprender", ".trackrow"),
                          ("partidas", ".learn, .split"), ("ajustes", ".setsec")]:
        page.goto(f"{app.url()}#/{route}")
        page.wait_for_selector(marker, timeout=8000)
        assert page.locator(f"[data-route={route}]").get_attribute("aria-current") == "page"


def test_puzzle_wrong_then_right(page, app):
    page.goto(app.url() + "#/puzzles")
    page.wait_for_selector("[data-state=ready]", timeout=8000)
    pid = page.locator("section.split").get_attribute("data-puzzle")
    p = app.controller.puzzles.get(pid)
    flipped = p["to_move"] == "b"
    board = chess.Board(p["fen"])
    wrong = next(m.uci() for m in board.legal_moves if m.uci() != p["solution"][0])
    move(page, wrong, flipped)
    page.wait_for_selector(".feedback.bad", timeout=3000)
    for i in range(0, len(p["solution"]), 2):
        move(page, p["solution"][i], flipped)
        time.sleep(1.2)
    page.wait_for_selector("[data-state=solved]", timeout=5000)
    assert page.locator("text=Próximo puzzle").is_visible()
    assert app.controller.puzzles.progress.data["items"][pid]["failed"] == 1   # the wrong try counted


def test_lesson_try_step(page, app):
    page.goto(app.url() + "#/aprender/licao/cavalo")
    page.wait_for_selector(".lessontext")
    page.click("text=Continuar")                       # explore -> try (g1f3)
    move(page, "b1c3")
    page.wait_for_selector(".feedback.bad")
    move(page, "g1f3")
    page.wait_for_selector(".feedback.good")
    assert page.locator("button.primary").is_enabled()


def test_opening_trainer_rejects_off_book_and_follows_book(page, app):
    page.goto(app.url() + "#/aprender/abertura/caro-kann")
    page.wait_for_selector(".moveline .mv")
    page.click("text=Treinar esta abertura")
    time.sleep(1.2)                                   # the book plays 1.e4 for white
    move(page, "g8f6", True)                          # off book
    page.wait_for_selector(".feedback.bad")
    move(page, "c7c6", True)
    page.wait_for_selector(".feedback.good")
