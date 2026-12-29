import os
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from app.main import app

SOURCES = [{"documentId": "a", "title": "PDF", "page": 4, "content": "text", "score": .8}]
MAIN = {"LLM_BASE_URL": "http://main/v1", "LLM_API_KEY": "main-key", "LLM_MODEL": "main-model"}
LOCAL = {"LLM_FALLBACK_BASE_URL": "http://local/v1/", "LLM_FALLBACK_API_KEY": "local-key",
         "LLM_FALLBACK_MODEL": "local-model"}


def reply(status=200, content="Answer [1]"):
    return httpx.Response(status, json={"choices": [{"message": {"content": content}}]},
                          request=httpx.Request("POST", "http://test"))


class LlmTests(unittest.TestCase):
    def chat(self, env, replies, sources=SOURCES):
        clean = {k: v for k, v in os.environ.items() if not k.startswith("LLM_")}
        with patch.dict(os.environ, {**clean, **env}, clear=True), \
                patch("app.main.search", return_value=sources), \
                patch("app.llm.httpx.post", side_effect=replies) as post:
            response = TestClient(app).post("/api/chat", json={"question": "q"}, headers={"X-User-Id": "alice"})
        self.assertEqual(response.status_code, 200)
        return response.json(), post

    def test_primary_answers(self):
        body, post = self.chat(MAIN | LOCAL, [reply()])
        self.assertEqual((body["answer"], body["mode"], body["model"]), ("Answer [1]", "primary", "main-model"))
        post.assert_called_once()

    def test_fallback_uses_its_own_settings(self):
        for failure in (reply(503), httpx.ReadTimeout("slow"), reply(content=None), reply(content=" ")):
            with self.subTest(failure=failure), self.assertLogs(level="WARNING") as logs:
                body, post = self.chat(MAIN | LOCAL, [failure, reply()])
                self.assertEqual((body["mode"], body["model"]), ("fallback", "local-model"))
                self.assertEqual(post.call_args.args[0], "http://local/v1/chat/completions")
                self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer local-key")
                self.assertNotIn("main-key", "".join(logs.output))

    def test_both_fail_keeps_sources(self):
        with self.assertLogs(level="WARNING"):
            body, _ = self.chat(MAIN | LOCAL, [reply(503), httpx.ConnectError("down")])
        self.assertEqual((body["answer"], body["mode"], body["sources"]), (None, "unavailable", SOURCES))

    def test_no_provider(self):
        body, post = self.chat({}, [])
        self.assertEqual((body["mode"], body["sources"]), ("excerpts", SOURCES))
        post.assert_not_called()

    def test_no_evidence_skips_llm(self):
        body, post = self.chat(MAIN | LOCAL, [], sources=[])
        self.assertTrue(body["insufficient_evidence"])
        post.assert_not_called()
