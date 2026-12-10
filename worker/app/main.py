"""Indexing worker: consumes document.uploaded, extracts text (PyMuPDF), chunks,
embeds, stores in pgvector, then emits document.indexed / document.failed.

Rules (cahier des charges): events carry documentId only (never the PDF);
processing must be idempotent; ack after success; limited retries + DLQ.

Implemented so far: US4 (page-by-page extraction, explicit failure).
Next: US5 (chunks + embeddings), US6 (document.indexed, retries).
"""
from __future__ import annotations

import logging
import os
import time

import pika
import psycopg

from .extract import ExtractionError, Page, extract_pages
from .messages import FAILED_QUEUE, UPLOADED_QUEUE, InvalidMessage, failed_event, parse_document_id
from .storage import resolve_pdf_path

log = logging.getLogger("worker")

STORAGE_DIR = os.getenv("STORAGE_DIR", "./storage/pdfs")
DLQ = f"{UPLOADED_QUEUE}.dlq"


def db_connect() -> psycopg.Connection:
    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        dbname=os.getenv("POSTGRES_DB", "edik"),
        user=os.getenv("POSTGRES_USER", "edik"),
        password=os.getenv("POSTGRES_PASSWORD", "change_me"),
        autocommit=True,
    )


def find_file_path(db: psycopg.Connection, document_id: str) -> str:
    row = db.execute("SELECT file_path FROM documents WHERE id = %s", (document_id,)).fetchone()
    if row is None:
        raise ExtractionError("Document inconnu en base.")
    return row[0]


def handle(db: psycopg.Connection, document_id: str) -> list[Page]:
    path = resolve_pdf_path(find_file_path(db, document_id), STORAGE_DIR)
    pages = extract_pages(path)
    chars = sum(len(p.text) for p in pages)
    log.info("document %s: %d page(s) with text, %d characters", document_id, len(pages), chars)
    # US5: chunk pages, embed, insert into chunks. US6: publish document.indexed.
    return pages


def declare_queues(ch) -> None:
    # Shared contract with document-service (docs/contracts/events.md):
    # declaring with identical arguments on both sides is idempotent.
    ch.queue_declare(queue=DLQ, durable=True)
    ch.queue_declare(
        queue=UPLOADED_QUEUE,
        durable=True,
        arguments={"x-dead-letter-exchange": "", "x-dead-letter-routing-key": DLQ},
    )
    ch.queue_declare(queue=FAILED_QUEUE, durable=True)


def connect_rabbit() -> pika.BlockingConnection:
    creds = pika.PlainCredentials(
        os.getenv("RABBITMQ_DEFAULT_USER", "edik"), os.getenv("RABBITMQ_DEFAULT_PASS", "change_me")
    )
    params = pika.ConnectionParameters(os.getenv("RABBIT_HOST", "localhost"), credentials=creds)
    while True:
        try:
            return pika.BlockingConnection(params)
        except pika.exceptions.AMQPConnectionError:
            log.info("waiting for RabbitMQ...")
            time.sleep(3)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="[worker] %(levelname)s %(message)s")
    db = db_connect()
    conn = connect_rabbit()
    ch = conn.channel()
    declare_queues(ch)
    ch.basic_qos(prefetch_count=1)

    def publish_failed(document_id: str, error: str) -> None:
        ch.basic_publish(
            exchange="",
            routing_key=FAILED_QUEUE,
            body=failed_event(document_id, error),
            properties=pika.BasicProperties(content_type="application/json", delivery_mode=2),
        )

    def on_message(channel, method, _props, body):
        nonlocal db
        try:
            document_id = parse_document_id(body)
        except InvalidMessage as exc:
            log.error("rejected message: %s", exc)
            channel.basic_reject(method.delivery_tag, requeue=False)  # -> DLQ
            return

        log.info("received document %s", document_id)
        try:
            if db.closed:
                db = db_connect()
            handle(db, document_id)
        except ExtractionError as exc:
            # Expected failure (scanned, corrupt, missing...): report it, don't retry.
            log.warning("document %s failed: %s", document_id, exc)
            publish_failed(document_id, str(exc))
        except Exception:
            # Unexpected failure (database down...): keep the message in the DLQ.
            # Limited retries are part of US6.
            log.exception("document %s: unexpected error", document_id)
            db.close()  # reconnect on the next message
            channel.basic_reject(method.delivery_tag, requeue=False)
            return
        channel.basic_ack(method.delivery_tag)

    ch.basic_consume(queue=UPLOADED_QUEUE, on_message_callback=on_message)
    log.info("listening on %s", UPLOADED_QUEUE)
    ch.start_consuming()


if __name__ == "__main__":
    main()
