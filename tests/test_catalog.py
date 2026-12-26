"""Every opening once, and every training line with its own name."""
from chessmind.study import catalog, repertoire as rp


def test_each_opening_appears_once_and_every_repertoire_is_in_it():
    items = catalog.index()["items"]
    ids = [o["id"] for o in items]
    assert len(ids) == len(set(ids))
    assert {o["rep"] for o in items} == {r["id"] for r in rp.REPERTOIRES}


def test_variation_names_match_the_tree():
    for r in rp.REPERTOIRES:
        names = catalog.VARIATIONS[r["id"]]
        assert len(names) == len(set(names)) == len(r["lines"]) == rp.leaves(rp.build(r)), r["id"]


def test_detail_works_for_library_and_repertoire_only_openings():
    for o in catalog.index()["items"]:
        d = catalog.detail(o["id"])
        assert d["frames"] and d["side"] == o["side"], o["id"]
    assert catalog.detail("nada") is None
