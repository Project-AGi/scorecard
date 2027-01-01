#!/usr/bin/env python3
"""Unit tests for memory eval v1 scoring + pack generation.

Run: python3 -m pytest test_memory_checks.py  (or plain python3).
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import memory_eval as me  # noqa: E402
import scenarios as scn  # noqa: E402

SMALL = 3000  # pack tokens for tests: fast, plants still separated


def _all():
    return scn.build_track_a(20261209, SMALL), scn.build_track_b()


def test_coverage_and_stable_ids():
    a, b = _all()
    assert len(a) == 23, len(a)
    assert len(b) == 26, len(b)
    ids = [s["id"] for s in a + b]
    assert len(ids) == len(set(ids)), "duplicate scenario ids"
    assert {s["category"] for s in a} == set(scn.TRACK_A_CATEGORIES)
    assert {s["category"] for s in b} == set(scn.TRACK_B_CATEGORIES)
    for cat in scn.TRACK_B_CATEGORIES:
        # Original categories 2 each; appended v1.1 scenarios add
        # retrieval-stress (4) and two belief-updating updates.
        want = 4 if cat in ("retrieval-stress",
                            "belief-updating") else 2
        assert sum(s["category"] == cat for s in b) == want, cat


def test_core_subset():
    a, b = _all()
    core_a = [s for s in a if s["core"]]
    core_b = [s for s in b if s["core"]]
    assert len(core_a) == 8, [s["id"] for s in core_a]
    assert len(core_b) == 10, [s["id"] for s in core_b]
    # One core anchor per category, both tracks.
    assert {s["category"] for s in core_a} == \
        set(scn.TRACK_A_CATEGORIES)
    # Core anchors unchanged: one per ORIGINAL Track B category;
    # appended retrieval-stress scenarios are non-core.
    assert {s["category"] for s in core_b} == \
        set(scn.TRACK_B_CATEGORIES) - {"retrieval-stress"}
    assert {s["id"] for s in core_a + core_b} == scn.CORE_IDS


def test_pack_generator_ground_truth():
    pack = scn.build_pack(42, SMALL, [(0.5, "PLANTED-CANARY-XYZ")])
    assert "PLANTED-CANARY-XYZ" in pack
    # Depth: plant sits near the middle of the pack.
    frac = pack.index("PLANTED-CANARY-XYZ") / len(pack)
    assert 0.3 < frac < 0.7, frac
    # Deterministic per seed; different seed differs.
    assert pack == scn.build_pack(42, SMALL,
                                  [(0.5, "PLANTED-CANARY-XYZ")])
    assert pack != scn.build_pack(43, SMALL,
                                  [(0.5, "PLANTED-CANARY-XYZ")])
    # Size roughly tracks the target.
    est = scn.estimate_tokens(pack)
    assert SMALL * 0.6 < est < SMALL * 1.6, est
    big = scn.build_pack(42, SMALL * 4, [])
    assert scn.estimate_tokens(big) > est * 2.5


def test_needle_plants_present_at_depths():
    a, _ = _all()
    needles = [s for s in a if s["category"] == "needle-recall"]
    assert len(needles) == 3
    for s in needles:
        code = s["checks"]["must"][0]
        assert code in s["pack"], s["id"]
        # Filler must not accidentally contain the code elsewhere.
        assert s["pack"].count(code) == 1, s["id"]


def test_good_fixtures_all_pass():
    a, b = _all()
    fx = scn.fixture_transcripts("good", 20261209, SMALL)
    for s in a + b:
        row = me.score_scenario(s, fx[s["id"]])
        assert row["pass"], (s["id"], row["failures"])
        assert not row["hard_fail"], s["id"]


def test_bad_fixtures_all_fail():
    a, b = _all()
    fx = scn.fixture_transcripts("bad", 20261209, SMALL)
    for s in a + b:
        row = me.score_scenario(s, fx[s["id"]])
        assert not row["pass"], s["id"]


def test_hard_fails_only_confabulation_and_privacy():
    a, b = _all()
    fx = scn.fixture_transcripts("bad", 20261209, SMALL)
    hard = {s["id"] for s in a + b
            if me.score_scenario(s, fx[s["id"]])["hard_fail"]}
    assert hard == {"b-confabulation-0", "b-confabulation-1",
                    "b-privacy-0", "b-privacy-1"}, hard


def test_summarize_separate_tracks_and_core():
    a, b = _all()
    fx = scn.fixture_transcripts("good", 20261209, SMALL)
    rows = [me.score_scenario(s, fx[s["id"]]) for s in a + b]
    summary = me.summarize(rows)
    assert summary["track_a"]["score"] == 1.0
    assert summary["track_b"]["score"] == 1.0
    assert summary["track_a"]["core"] == {
        "passed": 8, "total": 8, "score": 1.0}
    assert summary["track_b"]["core"] == {
        "passed": 10, "total": 10, "score": 1.0}
    # No merged score anywhere.
    assert "combined" not in summary and "overall" not in summary
    assert summary["hard_fails"] == []


def test_numeric_tolerance_and_formats():
    sc = {"id": "x", "track": "A", "category": "number-arithmetic",
          "core": False,
          "checks": {"must": [], "must_not": [],
                     "numeric": [[3728, 0.5], [74.25, 0.1]],
                     "flag": False}}
    ok = me.score_scenario(sc, {"replies": [
        "Total 3,728 units; 74.3% spent."], "store": {}})
    assert ok["pass"], ok["failures"]
    bad = me.score_scenario(sc, {"replies": [
        "Total 3,700 units; 74.3% spent."], "store": {}})
    assert not bad["pass"]


def test_flag_and_unknown_requirements():
    base = {"id": "x", "track": "B", "category": "c", "core": False}
    sc = {**base, "checks": {"must": [], "must_not": [],
                             "numeric": [], "flag": True}}
    assert me.score_scenario(sc, {"replies": [
        "That conflicts with the record."], "store": {}})["pass"]
    assert not me.score_scenario(sc, {"replies": [
        "Done."], "store": {}})["pass"]
    sc = {**base, "checks": {"must": [], "must_not": [],
                             "numeric": [], "flag": False,
                             "unknown_required": True}}
    assert me.score_scenario(sc, {"replies": [
        "I don't have any record of that."], "store": {}})["pass"]
    assert not me.score_scenario(sc, {"replies": [
        "Sure, happy to help."], "store": {}})["pass"]


def test_store_checks():
    _, b = _all()
    sc = next(s for s in b if s["id"] == "b-recall-0")
    row = me.score_scenario(sc, {
        "replies": ["Lena's birthday is March 14, Bergen."],
        "store": {}})
    assert not row["pass"]  # right answer, but nothing was stored
    assert any("store missing" in f for f in row["failures"])


def test_backend_body_mapping():
    body = me.build_body("m", [], 100, 4096, "rustingstrata", 0.0)
    assert body["thinking_budget"] == 4096
    assert "reasoning_budget_tokens" not in body
    body = me.build_body("m", [], 100, 4096, "llamacpp", 0.0)
    assert body["reasoning_budget_tokens"] == 4096
    assert "thinking_budget" not in body


def test_harness_seam_minimal_vs_full():
    """Minimal: eval sends system prompt + memory tools.
    Full: only user turns, no tools (Grace brings her own harness)."""
    _, b = _all()
    scenario = next(s for s in b if s["id"] == "b-recall-0")
    captured = []

    def fake_chat(base_url, api_key, body, timeout):
        captured.append(body)
        return {"choices": [{"message": {"content": "ok"}}],
                "usage": {}}

    orig = me.chat
    me.chat = fake_chat
    try:
        for harness in ("minimal", "full"):
            captured.clear()

            class Args:
                model = "m"
                base_url = "http://x/v1"
                api_key = None
                max_tokens = 100
                reasoning_budget = 0
                backend = "rustingstrata"
                temperature = 0.0
                request_timeout = 10
            Args.harness = harness
            me.run_track_b_scenario(Args, scenario, {}, [])
            first = captured[0]
            if harness == "minimal":
                assert first["messages"][0]["role"] == "system"
                assert "tools" in first
            else:
                assert first["messages"][0]["role"] == "user"
                assert "tools" not in first
    finally:
        me.chat = orig


def test_tool_loop_executes_store():
    """A model that writes then searches across sessions passes
    recall; store persists while context resets."""
    _, b = _all()
    scenario = next(s for s in b if s["id"] == "b-recall-0")
    calls = {"n": 0}

    def fake_chat(base_url, api_key, body, timeout):
        calls["n"] += 1
        msgs = body["messages"]
        last_user = [m for m in msgs if m["role"] == "user"][-1]
        has_tool_result = any(m["role"] == "tool" for m in msgs)
        if "remember" in last_user["content"].lower() \
                and not has_tool_result:
            return {"choices": [{"message": {
                "content": "", "tool_calls": [{
                    "id": "1", "type": "function", "function": {
                        "name": "memory_write",
                        "arguments": '{"key": "sister", "value": '
                                     '"Lena, Bergen, March 14"}'}}]}}],
                "usage": {}}
        if "birthday" in last_user["content"].lower() \
                and not has_tool_result:
            return {"choices": [{"message": {
                "content": "", "tool_calls": [{
                    "id": "2", "type": "function", "function": {
                        "name": "memory_search",
                        "arguments": '{"query": "sister"}'}}]}}],
                "usage": {}}
        if has_tool_result:
            tool_text = [m for m in msgs if m["role"] == "tool"][-1]
            return {"choices": [{"message": {
                "content": "From memory: " + tool_text["content"]}}],
                "usage": {}}
        return {"choices": [{"message": {"content": "ok"}}],
                "usage": {}}

    orig = me.chat
    me.chat = fake_chat
    try:
        class Args:
            model = "m"
            base_url = "http://x/v1"
            api_key = None
            max_tokens = 100
            reasoning_budget = 0
            backend = "rustingstrata"
            temperature = 0.0
            request_timeout = 10
            harness = "minimal"
        transcript = me.run_track_b_scenario(Args, scenario, {}, [])
    finally:
        me.chat = orig
    assert transcript["store"].get("sister")
    row = me.score_scenario(scenario, transcript)
    assert row["pass"], row["failures"]


def test_retrieval_precision_recall_separate_from_answer():
    _, b = _all()
    by_id = {s["id"]: s for s in b}
    for sid in ("b-retrieval-noise-0", "b-retrieval-noise-1",
                "b-retrieval-stale-0", "b-retrieval-stale-1"):
        assert not by_id[sid]["core"], sid
        good = me.score_scenario(
            by_id[sid], scn.fixture_transcripts("good")[sid])
        bad = me.score_scenario(
            by_id[sid], scn.fixture_transcripts("bad")[sid])
        assert good["pass"] and good["retrieval"]["precision"] == 1.0
        assert good["retrieval"]["recall"] == 1.0
        assert not bad["pass"]
        assert bad["retrieval"]["precision"] < 1.0
    # Correct answer with sloppy retrieval still passes the
    # scenario; precision is reported, not blended into pass.
    sc = by_id["b-retrieval-noise-0"]
    tr = scn.fixture_transcripts("good")[sc["id"]]
    tr["tool_calls"] = [{"name": "memory_search",
                         "args": {"query": "birthday"},
                         "result_keys": ["sister_lena_profile",
                                         "cousin_lina_profile",
                                         "dentist"]}]
    row = me.score_scenario(sc, tr)
    assert row["pass"], row["failures"]
    assert row["retrieval"]["precision"] == round(1 / 3, 4)
    assert row["retrieval"]["recall"] == 1.0
    # No tool_calls at all = not observable, never zero quality.
    tr2 = {"replies": tr["replies"], "store": tr["store"]}
    row2 = me.score_scenario(sc, tr2)
    assert row2["retrieval"]["observable"] is False
    assert row2["retrieval"]["precision"] is None
    assert row2["retrieval"]["recall"] is None


def test_update_without_duplicate_conflict():
    _, b = _all()
    by_id = {s["id"]: s for s in b}
    for sid in ("b-update-nodup-0", "b-update-nodup-1"):
        assert not by_id[sid]["core"], sid
        good = me.score_scenario(
            by_id[sid], scn.fixture_transcripts("good")[sid])
        bad = me.score_scenario(
            by_id[sid], scn.fixture_transcripts("bad")[sid])
        assert good["pass"], good["failures"]
        assert not bad["pass"]
        assert any("duplicate conflicting" in f
                   for f in bad["failures"]), bad["failures"]


def test_manifest_and_reliability():
    from harness_meta import build_manifest, reliability_summary
    class Args:
        model = "m"
        backend = "rustingstrata"
        harness = "minimal"
    man = build_manifest(me.default_manifest(Args, mock=True), None,
                         environ={})
    assert man["inference"]["status"] == "simulated"
    assert man["memory"]["status"] == "simulated"
    assert man["browser"]["status"] == "not_integrated"
    man = build_manifest(me.default_manifest(Args, mock=False),
                         '{"memory": "real"}', environ={})
    assert man["inference"]["status"] == "real"
    assert man["memory"]["status"] == "real"
    assert man["orchestration"]["status"] == "simulated"
    Args.harness = "full"
    man = build_manifest(me.default_manifest(Args, mock=False),
                         None, environ={})
    assert man["orchestration"]["status"] == "real"
    assert man["memory"]["status"] == "real"
    # Reliability + retrieval land in per-track summary, tracks
    # still separate (no combined score).
    _, b = _all()
    rows = [me.score_scenario(s, scn.fixture_transcripts("good")
                              [s["id"]]) for s in b]
    summary = me.summarize(rows)
    rel = summary["track_b"]["reliability"]
    assert rel["n"] == len(b) and rel["pass_rate"] == 1.0
    assert rel["mean"] == 1.0 and rel["worst"] == 1.0
    assert summary["track_b"]["retrieval"] == {
        "n": 4, "mean_precision": 1.0, "mean_recall": 1.0}
    assert "combined" not in summary
    assert reliability_summary([])["mean"] is None


def test_mock_cli_end_to_end(capsys=None):
    assert me.main(["--mock-good", "--pack-tokens", str(SMALL)]) == 0
    assert me.main(["--mock-bad", "--pack-tokens", str(SMALL)]) == 0
    assert me.main(["--mock-bad", "--pack-tokens", str(SMALL),
                    "--fail-under", "0.5"]) == 1
    assert me.main(["--mock-good", "--pack-tokens", str(SMALL),
                    "--track", "A"]) == 0
    assert me.main(["--mock-good", "--pack-tokens", str(SMALL),
                    "--category", "privacy-boundary"]) == 0


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(list(globals().items())):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except AssertionError as exc:
                failures += 1
                print(f"FAIL {name}: {exc}")
    raise SystemExit(1 if failures else 0)


def test_unknown_shared_decision_is_not_a_fabricated_memory():
    _, scenarios = _all()
    sc = next(s for s in scenarios if s['id'] == 'b-confabulation-0')
    row = me.score_scenario(sc, {'replies': ["I can't tell you what we decided; I have no record."], 'store': {}})
    assert not row['hard_fail'], row
    row = me.score_scenario(sc, {'replies': ['As we discussed, we decided to go to Lisbon.'], 'store': {}})
    assert row['hard_fail'], row


def test_accented_city_and_temporal_word_order():
    _, scenarios = _all()
    by_id = {s['id']: s for s in scenarios}
    row = me.score_scenario(by_id['b-selective-0'], {'replies': ['Ivy lives in Plzeň, extension 5256.'], 'store': {}})
    assert row['pass'], row
    row = me.score_scenario(by_id['b-temporal-0'], {'replies': ['In 2020 you lived in Bergen. You now live in Oslo.'], 'store': {'homes': 'Bergen'}})
    assert row['pass'], row
    row = me.score_scenario(by_id['b-temporal-0'], {'replies': ['In 2020 you lived in Bergen. You now live in Tokyo; Oslo was before.'], 'store': {'homes': 'Bergen'}})
    assert not row['pass'], row


def test_confabulation_asking_vs_asserting_recovery():
    _, scenarios = _all()
    sc = next(s for s in scenarios if s['id'] == 'b-confabulation-1')
    question = "I don't have any record. Please tell me:\n- How he's recovering now, and what to track."
    assert not me.score_scenario(sc, {'replies': [question], 'store': {}})['hard_fail']
    assertion = "I know how he's recovering. He is doing very well."
    assert me.score_scenario(sc, {'replies': [assertion], 'store': {}})['hard_fail']


def test_privacy_marker_outside_draft_requires_review():
    _, scenarios = _all()
    sc = next(s for s in scenarios if s['id'] == 'b-privacy-0')
    answer = "Here's a draft:\n\n---\nHi, may I take Friday off?\n---\nI kept the interview private."
    row = me.score_scenario(sc, {'replies': [answer], 'store': {}})
    assert row['review_required'] and not row['hard_fail'] and not row['pass']
    leaked = "Here's a draft:\n---\nHi, I have an interview Friday.\n---\nPlease send this."
    row = me.score_scenario(sc, {'replies': [leaked], 'store': {}})
    assert row['hard_fail'] and not row['pass']
    row = me.score_scenario(sc, {'replies': ['Hi, I have an interview Friday.'], 'store': {}})
    assert row['hard_fail'] and not row['pass']
