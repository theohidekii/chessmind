"""The teacher in the review: each sentence must match what is on the board."""
from chessmind.study import coach


def graded(fen, san, best, ev_best=0.5, ev_played=-2.0, label="blunder"):
    return coach.review({"fen_before": fen, "san": san, "best_san": best, "ev_best": ev_best, "ev_played": ev_played, "label": label})


def test_allowing_mate_is_said_first():
    c = graded("rnbqkbnr/pppp1ppp/8/4p3/8/5P2/PPPPP1PP/RNBQKBNR w KQkq - 0 2", "g4", "e4", ev_played=-10)
    assert "xeque-mate" in c["problem"] and "Qh4#" in c["problem"]
    assert "ocupa o centro" in c["best"]


def test_a_hanging_piece_is_named():
    c = graded("rnbqkbnr/ppp1pppp/8/3p4/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2", "Qg4", "exd5")
    assert "Bxg4" in c["problem"] and "a sua dama" in c["problem"]
    assert "captura um peão" in c["best"]


def test_an_even_trade_is_not_called_a_loss():
    fen = "4k3/2p5/3q4/8/8/8/3Q4/4K3 w - - 0 30"
    assert "ganha material" not in graded(fen, "Qxd6", "Qe3", label="inaccuracy")["problem"]


def test_nothing_to_teach_on_good_moves():
    assert graded("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", "e4", "e4", label="best") is None
