"""Builds the router with every API module."""
from . import routes_chesscom, routes_core, routes_games, routes_learn, routes_puzzles
from .server import Router


def build_router():
    router = Router()
    for module in (routes_core, routes_puzzles, routes_learn, routes_games, routes_chesscom):
        module.register(router)
    return router
