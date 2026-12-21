"""The public website and README must match the saved results and must not leak anything."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCKED = json.loads((ROOT / "experiments/007-locked-test-a/result.json").read_text())
SITE = json.loads((ROOT / "web/data/results.json").read_text())
SKIES = json.loads((ROOT / "web/data/boards.json").read_text())


def test_site_results_match_the_locked_test():
    assert SITE["fifths"] == LOCKED["human_fail_rate_from_safest_to_riskiest_fifth"]
    assert SITE["ai_alone"] == LOCKED["ai_alone_auc_and_95"]
    assert SITE["tries"][-1]["gain"] == LOCKED["setups"]["locked-a"]["gain_and_95"]


def test_written_numbers_match_the_locked_test():
    gain, low, high = LOCKED["setups"]["locked-a"]["gain_and_95"]
    page, readme = (ROOT / "web/index.html").read_text(), (ROOT / "README.md").read_text()
    for number in (f"{LOCKED['features_auc']:.3f}", f"{LOCKED['ai_alone_auc_and_95'][0]:.3f}", f"{gain:.3f}", str(LOCKED["boards"])):
        assert number in page and number in readme, number
    assert f"{low:+.3f} to {high:+.3f}" in readme
    safest, *_, riskiest = LOCKED["human_fail_rate_from_safest_to_riskiest_fifth"]
    assert f"{safest:.0%}" in readme and f"{riskiest:.0%}" in readme


def test_every_sky_is_complete_and_adds_up():
    for b in SKIES:
        a, c = ({s[0]: s for s in view} for view in b["v"])
        shared = a.keys() & c.keys()
        assert len(a) == len(c) == 7 and 4 <= len(shared) <= 6
        assert len({(a[i][1] - c[i][1], a[i][2] - c[i][2]) for i in shared}) == 1, "shared stars must line up with one shift"
        assert all(a[i][3:] == c[i][3:] for i in shared), "a shared star looks the same to both"
        assert [sum(p) for p in b["picks"]] == [b["of"], b["of"]] and 0 <= b["won"] <= b["of"]
        for g in b["games"]:
            picks = {who: what for who, what in g["e"] if isinstance(what, int)}
            assert picks[0] in a and picks[1] in c


def test_chats_hold_no_links_numbers_or_contact_details():
    said = [what for b in SKIES for g in b["games"] for _, what in g["e"] if isinstance(what, str)]
    assert said and not [m for m in said if re.search(r"@|http|www\.|\d{5,}|\bmy name\b", m, re.I)]


def test_why_it_misses_matches_experiment_009():
    why, r = SITE["why"], json.loads((ROOT / "experiments/009-why-it-misses/result.json").read_text())
    like_ai = r["ai_world"]["14B"]["extra_variation_facts_miss"]
    assert why["best"] == next(p["ceiling_auc"] for p in r["people_simulated"] if p["extra_variation"] == like_ai)
    assert why["lost"]["ai"] == r["loss_types"]["14B"] and why["lost"]["people"] == r["loss_types"]["people"]
    assert why["facts"] < why["with_ai"] < why["bar"] < why["best"]
