import os
import unittest
from unittest.mock import patch, MagicMock
from tempfile import TemporaryDirectory
from pathlib import Path

import pymupdf
from fastapi.testclient import TestClient
from app.main import app
from app.pipeline import extract, search
from app.ingestion import consume


class PipelineTests(unittest.TestCase):
    def test_pdf_pages(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.pdf"
            with pymupdf.open() as pdf:
                pdf.new_page().insert_text((30, 30), "Hello   world")
                pdf.new_page().insert_text((30, 30), "Second page")
                pdf.save(path)
            self.assertEqual(list(extract(path)), [(1, "Hello world"), (2, "Second page")])

    @patch("app.pipeline.connect")
    @patch("app.pipeline.embed", return_value=iter(["[1]"]))
    def test_search(self, embed, connect):
        db = connect.return_value.__enter__.return_value
        db.execute.return_value.fetchall.return_value = [
            ("a", "PDF", 4, "relevant", .8), ("b", "Other", 1, "weak", .1)]
        sources = search("alice", "query", 2)
        embed.assert_called_once_with(["query"])
        self.assertEqual(db.execute.call_args.args[1], ("alice", "[1]", 2))
        self.assertEqual([s["page"] for s in sources], [4])

    @patch("app.main.search", return_value=[])
    def test_chat(self, search):
        client = TestClient(app)
        body = {"question": "example"}
        self.assertEqual(client.post("/api/chat", json=body).status_code, 422)
        response = client.post("/api/chat", json=body, headers={"X-User-Id": "alice"})
        self.assertTrue(response.json()["insufficient_evidence"])
        search.assert_called_once_with("alice", "example", 5)

    @patch("app.ingestion.ingest")
    def test_ack_after_ingestion(self, ingest):
        channel = MagicMock()
        consume(channel, MagicMock(delivery_tag=7), None, b"12345678-1234-1234-1234-123456789abc")
        ingest.assert_called_once()
        channel.basic_ack.assert_called_once_with(7)

    @patch("app.pipeline.connect")
    @patch("app.pipeline.embed", return_value=iter(["[1]", "[2]"]))
    def test_ingest_real_pdf(self, embed, connect):
        from app.pipeline import ingest
        db = connect.return_value.__enter__.return_value
        db.execute.return_value.fetchone.return_value = ("sample.pdf",)
        with TemporaryDirectory() as folder, patch.dict(os.environ, STORAGE_DIR=folder):
            with pymupdf.open() as pdf:
                for line in ["First page", "Second page"]:
                    pdf.new_page().insert_text((30, 30), line)
                pdf.save(Path(folder) / "sample.pdf")
            ingest("doc")
        embed.assert_called_once_with(["First page", "Second page"])
        calls = db.execute.call_args_list
        self.assertIn("PROCESSING", calls[0].args[0])
        self.assertIn("DELETE FROM chunks", calls[1].args[0])
        self.assertEqual(calls[2].args[1], ("doc", 0, 1, "First page", "[1]"))
        self.assertEqual(calls[3].args[1], ("doc", 1, 2, "Second page", "[2]"))
        self.assertIn("READY", calls[4].args[0])

    @patch("app.main.listen")
    def test_api_manages_listener(self, listen):
        from threading import Event
        started = Event()

        def run(stop):
            started.set()
            stop.wait(3)

        listen.side_effect = run
        with TestClient(app) as client:
            self.assertTrue(started.wait(2))
            self.assertEqual(client.get("/health").status_code, 200)
            stop = listen.call_args.args[0]
            self.assertFalse(stop.is_set())
        self.assertTrue(stop.is_set())
        listen.assert_called_once()
