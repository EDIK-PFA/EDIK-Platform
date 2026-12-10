import json

import pytest

from app.extract import ExtractionError
from app.messages import InvalidMessage, failed_event, parse_document_id
from app.storage import resolve_pdf_path

ID = "3f2b8c1e-4d5a-4b6c-9e7f-0a1b2c3d4e5f"


def test_parses_json_contract():
    assert parse_document_id(json.dumps({"documentId": ID}).encode()) == ID


def test_accepts_bare_uuid():
    assert parse_document_id(ID.upper().encode()) == ID


@pytest.mark.parametrize("body", [b"", b"{}", b'{"documentId": "nope"}', b"not-a-uuid", b"[1,2]"])
def test_rejects_invalid_messages(body):
    with pytest.raises(InvalidMessage):
        parse_document_id(body)


def test_failed_event_carries_id_and_error_only():
    assert json.loads(failed_event(ID, "PDF scanné")) == {"documentId": ID, "error": "PDF scanné"}


def test_resolves_relative_and_absolute_paths(tmp_path):
    assert resolve_pdf_path("a.pdf", tmp_path) == (tmp_path / "a.pdf").resolve()
    assert resolve_pdf_path(str(tmp_path / "b.pdf"), tmp_path) == (tmp_path / "b.pdf").resolve()


@pytest.mark.parametrize("bad", ["../secret.pdf", "/etc/passwd"])
def test_refuses_paths_outside_storage(tmp_path, bad):
    with pytest.raises(ExtractionError):
        resolve_pdf_path(bad, tmp_path)
