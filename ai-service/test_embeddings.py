import unittest
from unittest.mock import MagicMock, patch

import httpx
import psycopg
from fastapi.testclient import TestClient

from app.embeddings import EmbeddingUnavailable, embed
from app.ingestion import consume
from app.main import app


def answer(status, data=None):
    return httpx.Response(status, json={"data": data or []}, request=httpx.Request("POST", "http://test"))


class EmbeddingTests(unittest.TestCase):
    @patch("app.embeddings.httpx.post")
    def test_batches_keep_order(self, post):
        def reply(url, json, **kwargs):
            vectors = [{"index": i, "embedding": [float(text)]} for i, text in enumerate(json["input"])]
            return answer(200, vectors[::-1])

        post.side_effect = reply
        self.assertEqual(list(embed([str(i) for i in range(70)])), [f"[{i}.0]" for i in range(70)])
        self.assertEqual(post.call_count, 3)

    @patch("app.embeddings.httpx.post")
    def test_unavailable(self, post):
        for effect in (httpx.ConnectError("down"), [answer(404)], [answer(503)]):
            post.side_effect = effect
            with self.assertRaises(EmbeddingUnavailable):
                list(embed(["text"]))
        post.side_effect = [answer(400)]
        with self.assertRaises(httpx.HTTPStatusError):
            list(embed(["text"]))

    @patch("app.ingestion.ingest", side_effect=EmbeddingUnavailable)
    def test_document_waits_for_the_service(self, ingest):
        channel = MagicMock()
        with self.assertRaises(EmbeddingUnavailable):
            consume(channel, MagicMock(delivery_tag=7), None, b"12345678-1234-1234-1234-123456789abc")
        channel.basic_ack.assert_not_called()
        channel.basic_publish.assert_not_called()

    def test_chat_reports_unavailable_search(self):
        for error in (EmbeddingUnavailable(), psycopg.errors.DataException()):
            with patch("app.main.search", side_effect=error):
                response = TestClient(app).post("/api/chat", json={"question": "x"}, headers={"X-User-Id": "a"})
                self.assertEqual(response.status_code, 503)
