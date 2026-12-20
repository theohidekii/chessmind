"""chess.com API: sync your latest games and import them (analysed with Stockfish) into Partidas."""


def register(router):
    @router.post("/api/chesscom/sync")
    def sync(req):
        return req.ctx.chesscom_sync((req.json() or {}).get("user"))

    @router.post("/api/chesscom/import")
    def import_games(req):
        req.ctx.chesscom_import(list((req.json() or {}).get("ids", [])))
