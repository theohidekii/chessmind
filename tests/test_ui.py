"""The web UI in a real (headless) Chrome: navigation, a puzzle, a lesson step, the opening trainer."""
import json
import time

import chess
import pytest

from chessmind import config
from chessmind.analysis import review
from chessmind.study import puzzles as pz
from chessmind.bot.pwsource import CHROME_PATHS
from chessmind.web.controller import Controller
from chessmind.web.routes import build_router
from chessmind.web.server import WebApp


try:
    config.find_stockfish()
    HAS_ENGINE = True
except FileNotFoundError:
    HAS_ENGINE = False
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
    for route, marker in [("inicio", ".nextstep"), ("jogar", ".statusline"), ("puzzles", ".pr-side.lobby"), ("aprender", ".trackrow"),
                          ("partidas", ".learn, .split"), ("ajustes", ".setsec")]:
        page.goto(f"{app.url()}#/{route}")
        page.wait_for_selector(marker, timeout=8000)
        assert page.locator(f"[data-route={route}]").get_attribute("aria-current") == "page"


def test_puzzle_wrong_then_right(page, app):
    page.goto(app.url() + "#/puzzles")
    page.wait_for_selector(".pr-side.lobby")            # the opening screen comes first
    page.click("text=Começar a treinar")
    page.wait_for_selector("[data-state=ready]", timeout=8000)
    pid = page.locator("section.split").get_attribute("data-puzzle")
    p = app.controller.puzzles.get(pid)
    flipped = p["to_move"] == "b"
    board = chess.Board(p["fen"])
    wrong = next(m.uci() for m in board.legal_moves if m.uci() != p["solution"][0])
    move(page, wrong, flipped)
    page.wait_for_selector(".feedback.bad", timeout=3000)
    if HAS_ENGINE:                                    # the wrong move is explained by the opponent's best reply
        page.wait_for_function("document.querySelector('.feedback.bad').innerText.includes('o adversário')", timeout=4000)
    for i in range(0, len(p["solution"]), 2):
        move(page, p["solution"][i], flipped)
        time.sleep(1.2)
    page.wait_for_selector("[data-state=solved]", timeout=5000)
    assert page.locator("text=Próximo puzzle").is_visible()
    assert page.locator(".explain .mv").count() >= 1 and page.locator(".movenote").inner_text()
    assert page.evaluate("window.scrollY") == 0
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


def test_opening_page_tabs_and_one_variation(page, app):
    page.goto(app.url() + "#/aprender/aberturas")
    page.wait_for_selector(".opgroup .rep-card")
    assert page.locator(".opgroup h2").all_inner_texts() == ["Com as brancas", "Contra 1.e4", "Contra 1.d4"]
    page.click(".rep-card:has-text('Ruy Lopez')")
    page.click(".subnav a:has-text('Variações')")
    page.wait_for_selector(".varrow")
    assert page.locator(".varrow").count() == 4 and "Berlinense" in page.locator(".varlist").inner_text()
    page.click(".varrow:has-text('Berlinense') >> text=Estudar")
    page.wait_for_selector(".sheet:has-text('Variação: Berlinense')")


def test_lesson_completes_with_a_recap_and_line_autoplays(page, app):
    from chessmind.study.learn import content
    page.goto(app.url() + "#/aprender/licao/cavalo")
    page.wait_for_selector(".lessontext p")
    for st in content.lesson("cavalo")["steps"]:
        if st["kind"] == "try":
            move(page, st["answers"][0], bool(st.get("flip")))
            page.wait_for_selector(".feedback.good")
        elif st["kind"] == "play":
            return                                    # needs the engine to reply; covered by the API tests
        page.click("button.primary")
    page.wait_for_selector(".complete")
    assert "Lição concluída" in page.locator(".complete").inner_text()
    page.goto(app.url() + "#/aprender/abertura/caro-kann")
    page.wait_for_selector(".moveline .mv")
    page.click("text=Reproduzir")
    page.wait_for_selector(".moveline .mv.on", timeout=4000)


def sit(page, app, mode):
    """Open Praticar in the lobby and start a game in `mode` ('Jogar sozinho' or 'Contra o bot')."""
    page.goto(app.url() + "#/jogar/mesa")
    page.click(f".tile:has-text('{mode}')")
    page.click("text=Começar partida")
    page.wait_for_selector("text=Opções da partida")


def test_practice_solo_and_bot_with_opening(page, app):
    sit(page, app, "Jogar sozinho")
    move(page, "e2e4")                                # both sides by hand
    page.wait_for_function("document.querySelectorAll('.moveline .mv').length == 1")
    move(page, "e7e5")
    page.wait_for_function("document.querySelectorAll('.moveline .mv').length == 2")
    page.click("text=Desfazer")
    page.wait_for_function("document.querySelectorAll('.moveline .mv').length == 1")
    page.click("text=Mudar configurações")
    page.click(".tile:has-text('Contra o bot')")
    page.click(".tile:has-text('Pretas')")             # you are Black, so the bot is White
    page.select_option("select[aria-label='Abertura do bot']", "italiana")
    page.click("text=Começar partida")
    page.wait_for_function("document.querySelectorAll('.moveline .mv').length == 1", timeout=8000)   # 1.e4 from the book
    assert page.locator(".moveline .mv").first.inner_text().endswith("e4")
    move(page, "e7e5", True)
    page.wait_for_function("document.querySelectorAll('.moveline .mv').length >= 3", timeout=8000)
    assert page.locator(".moveline .mv").nth(2).inner_text().endswith("Nf3")     # still in the book


def test_checkmate_topples_the_king_and_announces_it(page, app):
    sit(page, app, "Jogar sozinho")
    for n, uci in enumerate(("f2f3", "e7e5", "g2g4", "d8h4"), 1):
        move(page, uci)
        page.wait_for_function(f"document.querySelectorAll('.moveline .mv').length == {n}")   # a slow machine must not drop a click
    page.wait_for_selector(".callout:has-text('Xeque-mate')")
    assert "Xeque-mate" in page.locator(".callout").inner_text()
    assert page.locator(".mate-ring").count() == 1
    page.click("text=Desfazer")                      # leaving the position clears the effects
    page.wait_for_function("document.querySelectorAll('.mate-ring').length == 0")


def test_brilliant_lesson_awards_the_badge(page, app):
    page.goto(app.url() + "#/aprender/licao/brilhante-o-que-e")
    page.wait_for_selector(".lessontext p")
    page.click("button.primary")
    page.wait_for_selector(".moveline .mv")
    for _ in range(3):
        if page.locator(".feedback, .board .badge").count():
            break
        page.click("button.primary")
    while not page.locator(".board").first.get_attribute("class") or page.locator("text=Ache o sacrifício").count() == 0:
        page.click("button.primary")
    move(page, "f3e5")
    page.wait_for_selector(".board .badge")
    page.wait_for_selector(".callout:has-text('Brilhante')")


def test_profile_page_and_tab_order(page, app):
    page.goto(app.url() + "#/perfil")
    page.wait_for_selector(".profile .nextstep")
    assert page.locator(".profile .statrow").count() == 2
    assert page.locator("nav.tabs a").all_inner_texts() == ["Início", "Jogar", "Aprender", "Puzzles", "Partidas"]
    assert page.locator("nav.tabs a[aria-current=page]").inner_text() == "Início"


def test_repertoire_study_then_drill(page, app):
    page.goto(app.url() + "#/aprender/aberturas/caro-kann/praticar")
    page.wait_for_selector(".feedback:has-text('Jogue o lance indicado')")     # white played 1.e4 by itself
    move(page, "c7c6", True)
    page.wait_for_selector(".feedback:has-text('No livro')")
    page.wait_for_selector(".rep-guide")                                        # 2...d5, with the reason
    move(page, "d7d5", True)
    page.wait_for_selector(".rep-choice")                                       # 3.Nc3, 3.e5 or 3.exd5: you pick the reply
    assert page.locator(".rep-choice").count() == 3
    page.locator(".rep-choice").first.click()
    page.wait_for_selector(".rep-guide:has-text('dxe4')")
    page.click(".seg button:has-text('De memória')")                               # drill: no arrows, off-book moves are refused
    page.wait_for_selector(".feedback:has-text('Sua vez')", timeout=8000)
    move(page, "g8f6", True)
    page.wait_for_selector(".feedback.bad")
    move(page, "c7c6", True)
    page.wait_for_selector(".feedback.good")


@pytest.mark.skipif(not HAS_ENGINE, reason="Stockfish not installed")
def test_review_teaches_and_lets_you_try_again(page, app, tmp_path, monkeypatch):
    fen = chess.STARTING_FEN
    moves = [{"number": "1.", "san": "g4", "best_san": "e4", "ev_best": 0.3, "ev_played": -1.0, "loss": 12.0,
              "label": "mistake", "fen_before": fen, "line": [], "uci": "g2g4"}]
    summary = {"moves": 1, "accuracy": 50.0, "counts": {"mistake": 1}, "worst": moves, "user_color": "white", "outcome": None}
    (tmp_path / "20260101-101010.json").write_text(json.dumps({"date": "20260101-101010", "summary": summary, "moves": moves}))
    (tmp_path / "20260101-101010.pgn").write_text("1. g4 *\n")
    monkeypatch.setattr(review, "GAMES_DIR", tmp_path)
    page.goto(app.url() + "#/partidas/20260101-101010")
    page.click(".moveline .mv >> nth=0")
    page.wait_for_selector(".coach")
    page.click("text=Tentar de novo")
    move(page, "g2g4")                                  # the same mistake is refused
    page.wait_for_selector(".gdetail .feedback.bad", timeout=8000)
    time.sleep(1)
    move(page, "e2e4")
    page.wait_for_selector(".gdetail .feedback.good", timeout=8000)
