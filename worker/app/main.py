"""Indexing worker: consumes document.uploaded, extracts text (PyMuPDF), chunks,
embeds, stores in pgvector, then emits document.indexed / document.failed.

Rules (cahier des charges): events carry documentId only (never the PDF);
processing must be idempotent; ack after success; limited retries + DLQ.
"""
import os
import time

import pika

QUEUE = "document.uploaded"


def handle(document_id: str) -> None:
    # TODO (S4): read PDF from STORAGE_DIR, extract per page, chunk, embed, insert chunks, update status
    print(f"[worker] would index document {document_id}", flush=True)


def main() -> None:
    creds = pika.PlainCredentials(
        os.getenv("RABBITMQ_DEFAULT_USER", "edik"), os.getenv("RABBITMQ_DEFAULT_PASS", "change_me")
    )
    params = pika.ConnectionParameters(os.getenv("RABBIT_HOST", "localhost"), credentials=creds)
    while True:
        try:
            conn = pika.BlockingConnection(params)
            break
        except pika.exceptions.AMQPConnectionError:
            time.sleep(3)
    ch = conn.channel()
    ch.queue_declare(queue=QUEUE, durable=True)
    ch.basic_qos(prefetch_count=1)

    def on_message(channel, method, _props, body):
        handle(body.decode())
        channel.basic_ack(method.delivery_tag)

    ch.basic_consume(queue=QUEUE, on_message_callback=on_message)
    ch.start_consuming()


if __name__ == "__main__":
    main()
