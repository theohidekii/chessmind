"""Puzzle API: choose a puzzle, check moves, hints, solution, results."""
from .. import puzzles as pz
from .chessapi import ApiError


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
        return wrap(lambda: bank.check(pid, int(d.get("step", 0)), d.get("uci", "")))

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
