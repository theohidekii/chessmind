"""Core API routes: live state, coach controls, settings, installation, chess helpers."""
from dataclasses import asdict

from ..study import explain
from .. import setup_check
from . import chessapi
from .chessapi import ApiError


def register(router):
    @router.get("/api/state")
    def state(req):
        return req.ctx.snapshot()

    @router.post("/api/start")
    def start(req):
        req.ctx.start()

    @router.post("/api/stop")
    def stop(req):
        req.ctx.stop()

    @router.post("/api/settings")
    def settings(req):
        req.ctx.update_settings(req.json())
        return req.ctx.snapshot()["settings"]

    @router.post("/api/chrome/open")
    def chrome(req):
        req.ctx.open_chrome()

    @router.post("/api/calibrate")
    def calibrate(req):
        req.ctx.calibrate()

    @router.get("/api/setup/checks")
    def checks(req):
        return {"checks": [asdict(c) for c in setup_check.run_checks()], "ready": setup_check.ready(),
                "busy": req.ctx.state["busy"]["installing"]}

    @router.post("/api/setup/install")
    def install(req):
        req.ctx.install(req.json().get("fix", ""))

    @router.get("/api/strength")
    def strength_table(req):
        return {"levels": req.ctx.strength_table()}

    @router.post("/api/strength/reset")
    def strength_reset(req):
        req.ctx.reset_strength()

    @router.post("/api/folder")
    def folder(req):
        req.ctx.open_folder(req.json().get("which", ""))

    @router.post("/api/quit")
    def quit_app(req):
        req.app.quit.set()

    @router.get("/api/ai")
    def ai_status(req):
        ok, why = explain.available()
        return {"available": ok, "reason": why}

    @router.post("/api/explain")
    def explain_move(req):
        d = req.json()
        for key in ("fen", "best_san"):
            if not d.get(key):
                raise ApiError(400, f"Falta o campo {key}.")
        board = chessapi.board_from(d["fen"])
        prompt = explain.build_prompt(
            d["fen"], "brancas" if board.turn else "pretas", d["best_san"], d.get("line") or d["best_san"],
            d.get("eval") or "", d.get("played_san"), d.get("label"), d.get("loss"))
        return {"text": req.ctx.explain(prompt)}

    # ---------- chess helpers (the front end has no rules of its own) ----------
    @router.get("/api/legal")
    def legal(req):
        return chessapi.legal_map(req.query.get("fen", ""))

    @router.post("/api/apply")
    def apply(req):
        d = req.json()
        return chessapi.apply_move(d.get("fen", ""), d.get("uci", ""))

    @router.post("/api/line")
    def line(req):
        d = req.json()
        return {"moves": chessapi.play_line(d.get("fen", ""), list(d.get("sans", [])))}

    @router.post("/api/practice/eval")
    def practice_eval(req):
        fen = req.json().get("fen", "")
        pawns = req.ctx.practice.evaluate(fen)                 # from the side to move
        return {"pawns": round(pawns if chessapi.board_from(fen).turn else -pawns, 2)}     # White's point of view

    @router.post("/api/practice/grade")
    def practice_grade(req):
        d = req.json()
        return req.ctx.practice.grade(d.get("fen", ""), d.get("uci", ""))

    @router.post("/api/practice/reply")
    def practice_reply(req):
        d = req.json()
        return req.ctx.practice.reply(d.get("fen", ""), d.get("elo"))
