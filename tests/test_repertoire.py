import pytest
import chess

from chessmind import config
from chessmind.study import repertoire as rp

try:
    config.find_stockfish()
    HAS_ENGINE = True
except FileNotFoundError:
    HAS_ENGINE = False


def walk(node):
    for k in node["kids"]:
        yield node, k
        yield from walk(k)


def test_every_line_is_legal_and_builds():
    for r in rp.REPERTOIRES:
        tree = rp.build(r)                                  # raises on an illegal move
        assert rp.leaves(tree) >= 4, r["id"]


def test_ids_are_unique_and_sides_make_sense():
    assert len({r["id"] for r in rp.REPERTOIRES}) == len(rp.REPERTOIRES)
    for r in rp.REPERTOIRES:
        first = rp.build(r)["kids"][0]
        assert first["mine"] == (r["side"] == "white"), r["id"]


def test_your_side_always_has_a_book_move_and_few_alternatives():
    for r in rp.REPERTOIRES:
        for parent, kid in walk(rp.build(r)):
            mine = [k for k in parent["kids"] if k["mine"]]
            assert len(mine) in (0, len(parent["kids"])), "a position belongs to one side"
            assert len(mine) <= 2, (r["id"], kid["san"])
            assert len({k["uci"] for k in parent["kids"]}) == len(parent["kids"])


def test_detail_and_index():
    assert rp.detail("nope") is None
    d = rp.detail("italiana")
    assert d["lines"] == rp.leaves(d["tree"]) and d["tree"]["kids"][0]["uci"] == "e2e4"
    assert {i["id"] for i in rp.index()} == {r["id"] for r in rp.REPERTOIRES}
    assert chess.Board(rp.index()[0]["fen"]).is_valid()


def test_parse_keeps_notes_with_spaces():
    assert rp.parse("e4{o centro} e5 Nf3") == [("e4", "o centro"), ("e5", None), ("Nf3", None)]


@pytest.mark.skipif(not HAS_ENGINE, reason="Stockfish not installed")
def test_no_book_move_is_an_engine_mistake():
    from chessmind.web.chessapi import PracticeEngine
    engine = PracticeEngine()
    try:
        seen = set()
        for r in rp.REPERTOIRES:
            for parent, kid in walk(rp.build(r)):
                if (parent["fen"], kid["uci"]) in seen:
                    continue
                seen.add((parent["fen"], kid["uci"]))
                g = engine.grade(parent["fen"], kid["uci"], 0.1)
                assert g["label"] not in ("mistake", "blunder"), (r["id"], kid["san"], g)
    finally:
        engine.close()
