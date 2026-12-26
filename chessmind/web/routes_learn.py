"""Learn API: tracks, lessons and the opening library (static content, see chessmind/study)."""
from ..study import catalog, repertoire
from ..study.learn import content
from .chessapi import ApiError


def register(router):
    @router.get("/api/learn/index")
    def index(req):
        return content.index()

    @router.get(r"/api/learn/lesson/([a-z0-9-]+)")
    def lesson(req):
        data = content.lesson(req.match.group(1))
        if data is None:
            raise ApiError(404, "Lição não encontrada.")
        return data

    @router.get(r"/api/learn/opening/([a-z0-9-]+)")
    def opening(req):
        data = content.opening(req.match.group(1))
        if data is None:
            raise ApiError(404, "Abertura não encontrada.")
        return data

    @router.get("/api/openings")
    def openings(req):
        return catalog.index()

    @router.get(r"/api/openings/([a-z0-9-]+)")
    def opening_one(req):
        data = catalog.detail(req.match.group(1))
        if data is None:
            raise ApiError(404, "Abertura não encontrada.")
        return data

    @router.get("/api/repertoire")
    def repertoires(req):
        return {"items": repertoire.index()}

    @router.get(r"/api/repertoire/([a-z0-9-]+)")
    def repertoire_one(req):
        data = repertoire.detail(req.match.group(1))
        if data is None:
            raise ApiError(404, "Abertura não encontrada.")
        return data
