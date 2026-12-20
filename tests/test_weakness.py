import chess

from chessmind.study import weakness


def mv(fen, san, best, label, ev_best, ev_played, loss, number="10."):
    return dict(fen_before=fen, san=san, best_san=best, label=label, ev_best=ev_best, ev_played=ev_played, loss=loss, number=number)


def test_hanging_detection():
    b = chess.Board("rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2")
    assert weakness.leaves_piece_hanging(b, b.parse_san("Qh4")) is True         # Nxh4 takes the queen
    assert weakness.leaves_piece_hanging(b, b.parse_san("Nc6")) is False


def test_analyze_ranks_recurring_causes():
    hang = "4k3/8/8/8/3n4/8/8/R3K3 w - - 0 1"
    fork = "r3k3/8/8/3N4/8/8/PPP5/4K3 w - - 0 1"
    games = [{"date": f"2026010{i}-120000", "moves": [
        mv(fork, "Nb4", "Nc7+", "blunder", 5.0, 0.2, 30.0), mv(hang, "Ra4", "Kd2", "mistake", 0.3, -3.0, 14.0)]} for i in range(1, 4)]
    r = weakness.analyze(games)
    assert r["games"] == 3 and r["bad"] == 6
    ids = [w["id"] for w in r["weaknesses"]]
    assert "missed_tactic" in ids or "threw_away" in ids
    assert all(w["lessons"] for w in r["weaknesses"])
    ex = r["weaknesses"][0]["examples"][0]
    assert ex["best_uci"] and ex["uci"]                       # the profile draws both on a board
    assert [p["id"] for p in r["phases"]] == ["opening", "middle", "end"] and sum(p["bad"] for p in r["phases"]) == 6
    assert sum(m["count"] for m in r["mix"]) == 6


def test_no_games_no_weaknesses():
    assert weakness.analyze([])["weaknesses"] == []
