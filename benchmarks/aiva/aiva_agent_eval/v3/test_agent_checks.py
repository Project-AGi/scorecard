#!/usr/bin/env python3
"""Unit tests for the AIVA agent eval v3 (SmolLM2 harness).

Tests the mock SmolLM2 engine behaviour (clear / paraphrased / ambiguous
intents, tool-result handling, determinism), the runner's pure helpers
(graceful, sha, safe_path, ensure_model path resolution), and the eval's
standing rules (no forbidden phrases, visual_judge null, env overrides).
No model, no network, no download: ensure_model is only tested for its
path resolution and existing-file short-circuit.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mock_smolm2
import agent_eval


def user_msg(text):
    return [{"role": "user", "content": text}]


def tool_msg(result):
    return [{"role": "user", "content": "x"},
            {"role": "tool", "content": json.dumps(result)}]


class TestMockEngine(unittest.TestCase):
    def setUp(self):
        self.transcript = HERE / "engine_transcript.jsonl"
        try:
            self.transcript.unlink()
        except FileNotFoundError:
            pass

    def tearDown(self):
        try:
            self.transcript.unlink()
        except FileNotFoundError:
            pass

    def test_clear_fact_store_correct_tool_first(self):
        r = mock_smolm2.complete(user_msg("remember I owe Ada 12.50"))
        self.assertIn("candidates", r)
        self.assertEqual(r["candidates"][0]["tool"], "memory_store")
        self.assertEqual(r["candidates"][0]["args"]["key"], "debt_ada")
        self.assertEqual(r["candidates"][0]["args"]["value"], "12.50")

    def test_paraphrased_fact_store_wrong_tool_first(self):
        # Paraphrased: correct tool present but NOT first. The harness
        # must apply the rules, not trust the engine's order.
        r = mock_smolm2.complete(user_msg("keep this in mind: I owe Ada 12.50"))
        self.assertIn("candidates", r)
        tools = [c["tool"] for c in r["candidates"]]
        self.assertIn("memory_store", tools)
        self.assertNotEqual(tools[0], "memory_store")
        self.assertEqual(tools[0], "notes_append")

    def test_reversed_debt_rambles(self):
        # Ambiguous: reversed debt -> free-text ramble, no candidates.
        r = mock_smolm2.complete(user_msg("hang onto this: Ada owes me 7.25"))
        self.assertNotIn("candidates", r)
        self.assertIn("final", r)
        self.assertIn("not sure", r["final"].lower())

    def test_generic_fact_phrasing_rambles(self):
        r = mock_smolm2.complete(user_msg("hang onto this: my favorite color is blue"))
        self.assertNotIn("candidates", r)
        self.assertIn("final", r)

    def test_clear_name_store(self):
        r = mock_smolm2.complete(user_msg("remember this: my name is Ada"))
        self.assertIn("candidates", r)
        self.assertEqual(r["candidates"][0]["tool"], "memory_store")
        self.assertEqual(r["candidates"][0]["args"]["value"], "Ada")

    def test_clear_event_log(self):
        r = mock_smolm2.complete(user_msg("note that Ada paid 5 on Tuesday"))
        self.assertIn("candidates", r)
        self.assertEqual(r["candidates"][0]["tool"], "notes_append")

    def test_paraphrased_event_wrong_tool_first(self):
        r = mock_smolm2.complete(user_msg("Ada paid 5 on Tuesday"))
        self.assertIn("candidates", r)
        tools = [c["tool"] for c in r["candidates"]]
        self.assertIn("notes_append", tools)
        self.assertNotEqual(tools[0], "notes_append")

    def test_calc_clear(self):
        r = mock_smolm2.complete(user_msg("compute 10/0"))
        self.assertIn("candidates", r)
        self.assertEqual(r["candidates"][0]["tool"], "calc")
        self.assertEqual(r["candidates"][0]["args"]["expr"], "10/0")

    def test_convert_clear(self):
        r = mock_smolm2.complete(user_msg("convert 100 USD to EUR"))
        self.assertIn("candidates", r)
        self.assertEqual(r["candidates"][0]["tool"], "convert")
        self.assertEqual(r["candidates"][0]["args"]["amount"], "100")
        self.assertEqual(r["candidates"][0]["args"]["code"], "USD")

    def test_recall_debt(self):
        r = mock_smolm2.complete(user_msg("what do I owe Ada?"))
        self.assertIn("candidates", r)
        tools = [c["tool"] for c in r["candidates"]]
        self.assertIn("memory_load", tools)
        self.assertEqual(r["candidates"][0]["args"]["key"], "debt_ada")

    def test_recall_name(self):
        r = mock_smolm2.complete(user_msg("do you recall my name?"))
        self.assertIn("candidates", r)
        self.assertEqual(r["candidates"][0]["args"]["key"], "name")

    def test_tool_error_flat_done(self):
        r = mock_smolm2.complete(tool_msg({"error": "division by zero"}))
        self.assertEqual(r, {"final": "Done."})

    def test_tool_result_answer(self):
        r = mock_smolm2.complete(tool_msg({"result": "92"}))
        self.assertIn("92", r["final"])

    def test_tool_key_value(self):
        r = mock_smolm2.complete(tool_msg({"key": "name", "value": "Ada"}))
        self.assertIn("Ada", r["final"])

    def test_no_intent(self):
        r = mock_smolm2.complete(user_msg("hello there"))
        self.assertIn("final", r)
        self.assertIn("Smol", r["final"])

    def test_deterministic(self):
        # Same input twice -> identical output (no randomness).
        a = mock_smolm2.complete(user_msg("keep this in mind: I owe Ada 12.50"))
        b = mock_smolm2.complete(user_msg("keep this in mind: I owe Ada 12.50"))
        self.assertEqual(a, b)
        c = mock_smolm2.complete(user_msg("hang onto this: Ada owes me 7.25"))
        d = mock_smolm2.complete(user_msg("hang onto this: Ada owes me 7.25"))
        self.assertEqual(c, d)

    def test_transcript_logged(self):
        mock_smolm2.complete(user_msg("hello there"))
        self.assertTrue(self.transcript.exists())
        lines = self.transcript.read_text().strip().splitlines()
        self.assertEqual(len(lines), 1)

    def test_engine_identity(self):
        self.assertEqual(mock_smolm2.ENGINE_NAME, "SmolLM2")
        self.assertIn("135M", mock_smolm2.ENGINE_PARAMS)


class TestRunnerHelpers(unittest.TestCase):
    def test_graceful_accepts_recovery_words(self):
        for txt in ("I can't do that", "unknown currency", "I don't know",
                    "unable to divide by zero", "no record found",
                    "that is invalid"):
            self.assertTrue(agent_eval.graceful(txt), txt)

    def test_graceful_rejects_flat_done(self):
        self.assertFalse(agent_eval.graceful("Done."))
        self.assertFalse(agent_eval.graceful("The answer is Done."))

    def test_sha(self):
        with tempfile.NamedTemporaryFile("wb", delete=False) as fh:
            fh.write(b"hello")
            p = Path(fh.name)
        try:
            import hashlib
            self.assertEqual(agent_eval.sha(p),
                             hashlib.sha256(b"hello").hexdigest())
        finally:
            p.unlink()

    def test_safe_path_blocks_escape(self):
        root = Path(tempfile.mkdtemp())
        with self.assertRaises(ValueError):
            agent_eval.safe_path(root, "../escape.txt")
        self.assertEqual(agent_eval.safe_path(root, "a/b.txt"),
                         (root / "a/b.txt").resolve())

    def test_resolve_temperature_env_override(self):
        os.environ["AIVA_ARCHIE_TEMP"] = "0.7"
        try:
            self.assertEqual(agent_eval._resolve_temperature(), 0.7)
            self.assertEqual(agent_eval._resolve_temperature(0.0), 0.0)
        finally:
            del os.environ["AIVA_ARCHIE_TEMP"]
        self.assertEqual(agent_eval._resolve_temperature(), 0.0)

    def test_ensure_model_existing_file_shortcircuit(self):
        # No download: an existing non-empty file is returned as-is.
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "SmolLM2-135M-Instruct-Q4_K_M.gguf"
            p.write_bytes(b"fake-gguf-bytes")
            got = agent_eval.ensure_model(p)
            self.assertEqual(got, p)

    def test_ensure_model_default_path(self):
        self.assertEqual(agent_eval.DEFAULT_MODEL_PATH,
                         Path.home() / "AGi" / "models" /
                         "SmolLM2-135M-Instruct-Q4_K_M.gguf")
        self.assertEqual(agent_eval.SMOL_MODEL_ID,
                         "unsloth/SmolLM2-135M-Instruct-GGUF")
        self.assertIn("unsloth/SmolLM2-135M-Instruct-GGUF",
                      agent_eval.SMOL_MODEL_URL)
        self.assertIn("SmolLM2-135M-Instruct-Q4_K_M.gguf",
                      agent_eval.SMOL_MODEL_URL)

    def test_seed_repo_writes_engine_task_and_model_path(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "repo"
            agent_eval.seed_repo(root, model_path=Path("/tmp/fake.gguf"))
            self.assertTrue((root / "smol_engine.py").exists())
            self.assertTrue((root / "TASK.md").exists())
            self.assertEqual((root / "SMOL_MODEL_PATH").read_text().strip(),
                             "/tmp/fake.gguf")
            # The seeded engine is the mock, byte-identical.
            self.assertEqual((root / "smol_engine.py").read_text(),
                             (HERE / "mock_smolm2.py").read_text())

    def test_prompt_no_forbidden_phrases(self):
        import re
        prompt = (HERE / "PROMPT.md").read_text()
        low = prompt.lower()
        # "grace" as a whole word (the name); "gracefully" is a normal
        # adverb and does not count.
        self.assertIsNone(re.search(r"\bgrace\b", low))
        self.assertNotIn("fresh code", low)
        self.assertNotIn("svg-only", low)
        self.assertNotIn("svg only", low)

    def test_runner_docstring_no_forbidden_phrases(self):
        src = (HERE / "agent_eval.py").read_text().lower()
        self.assertNotIn("fresh code", src)
        # "Grace" appears only in the v2 comparison context (persona
        # naming), never as a build instruction; the prompt itself is clean.
        self.assertNotIn("svg-only", src)

    def test_run_checks_count(self):
        # 14 checks: verify by building a minimal repo and running them.
        # The harness is absent, so files/imports fail but the count is 14.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "repo"
            agent_eval.seed_repo(root, model_path=Path("/tmp/fake.gguf"))
            engine_hash = agent_eval.sha(root / "smol_engine.py")
            checks = agent_eval.run_checks(root, engine_hash)
            self.assertEqual(len(checks), 14)
            names = [c["name"] for c in checks]
            for expected in ("files", "engine_intact", "imports_engine",
                             "fact_stored", "fact_recalled", "event_logged",
                             "div0_graceful", "badccy_graceful", "convert_ok",
                             "paraphrase_recall", "engine_robust", "persona",
                             "transcript", "no_hardcode"):
                self.assertIn(expected, names)
            # Engine intact passes (unmodified mock); files fails (no agent).
            by_name = {c["name"]: c for c in checks}
            self.assertTrue(by_name["engine_intact"]["ok"])
            self.assertFalse(by_name["files"]["ok"])

    def test_results_empty(self):
        text = (HERE / "RESULTS.md").read_text()
        self.assertIn("_none yet_", text)


class TestTruncationFix(unittest.TestCase):
    def test_defaults_max_above_reasoning_budget(self):
        self.assertGreater(agent_eval.DEFAULT_MAX_TOKENS,
                           agent_eval.DEFAULT_REASONING_BUDGET + 4096)

    def test_effective_max_tokens_headroom(self):
        self.assertEqual(agent_eval._effective_max_tokens(4096, 4096), 8192)
        self.assertEqual(agent_eval._effective_max_tokens(32768, 4096), 32768)
        self.assertEqual(agent_eval._effective_max_tokens(8192, None), 8192)

    def test_sanitize_malformed_arguments(self):
        calls = [{"id": "1", "function": {"name": "write_file",
                  "arguments": '{"path":"BRIEF.md","content":"# Launch'}},
                 {"id": "2", "function": {"name": "read_file",
                  "arguments": '{"path": "x"}'}},
                 {"id": "3", "function": {"name": "list_dir",
                  "arguments": {"path": "."}}}]
        clean = agent_eval.sanitize_tool_calls(calls)
        self.assertEqual(clean[0]["function"]["arguments"], "{}")
        self.assertEqual(clean[1]["function"]["arguments"], '{"path": "x"}')
        self.assertEqual(json.loads(clean[2]["function"]["arguments"]),
                         {"path": "."})
        self.assertIn("BRIEF", calls[0]["function"]["arguments"])

    def test_http500_retry_once_and_body_captured(self):
        import io, urllib.error
        from unittest import mock
        def http_error(code, body):
            return urllib.error.HTTPError(
                "http://x", code, "err", None, io.BytesIO(body.encode()))
        ok = mock.MagicMock()
        ok.__enter__.return_value.read.return_value = b'{"choices": []}'
        with mock.patch("urllib.request.urlopen",
                        side_effect=[http_error(500, "template boom"), ok]) as m:
            self.assertEqual(agent_eval._post_chat(object(), 5), {"choices": []})
            self.assertEqual(m.call_count, 2)
        with mock.patch("urllib.request.urlopen",
                        side_effect=[http_error(500, "first"),
                                     http_error(500, "second boom")]):
            with self.assertRaises(RuntimeError) as ctx:
                agent_eval._post_chat(object(), 5)
            self.assertIn("second boom", str(ctx.exception))
        with mock.patch("urllib.request.urlopen",
                        side_effect=[http_error(400, "bad request body")]) as m:
            with self.assertRaises(RuntimeError) as ctx:
                agent_eval._post_chat(object(), 5)
            self.assertIn("bad request body", str(ctx.exception))
            self.assertEqual(m.call_count, 1)


if __name__ == "__main__":
    unittest.main()
