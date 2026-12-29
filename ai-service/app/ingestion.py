import logging
import os
import time
from uuid import UUID

import pika

from .embeddings import EmbeddingUnavailable
from .pipeline import connect, ingest

QUEUE = "document.uploaded"


def consume(channel, method, props, body):
    try:
        document_id = UUID(body.decode())
    except ValueError:
        channel.basic_reject(method.delivery_tag, requeue=False)
        return
    for attempt in range(3):
        try:
            ingest(document_id)
            channel.basic_ack(method.delivery_tag)
            return
        except EmbeddingUnavailable:
            raise  # not acknowledged: RabbitMQ delivers it again once we reconnect
        except Exception:
            logging.exception("Indexing failed for %s", document_id)
            time.sleep(2 ** attempt)
    with connect() as db:
        db.execute("""UPDATE documents SET status='FAILED', error='Cannot index PDF'
                      WHERE id=%s AND status <> 'READY'""", (document_id,))
    channel.basic_publish("", QUEUE + ".failed", body, pika.BasicProperties(delivery_mode=2), mandatory=True)
    channel.basic_ack(method.delivery_tag)


def listen(stop):
    credentials = pika.PlainCredentials(os.environ["RABBITMQ_DEFAULT_USER"],
                                       os.environ["RABBITMQ_DEFAULT_PASS"])
    params = pika.ConnectionParameters(os.getenv("RABBIT_HOST", "localhost"),
                                       credentials=credentials, heartbeat=1800, socket_timeout=5, stack_timeout=8)
    while not stop.is_set():
        try:
            with pika.BlockingConnection(params) as connection:
                channel = connection.channel()
                channel.confirm_delivery()
                channel.queue_declare(queue=QUEUE, durable=True)
                channel.queue_declare(queue=QUEUE + ".failed", durable=True)
                channel.basic_qos(prefetch_count=1)
                for method, props, body in channel.consume(QUEUE, inactivity_timeout=1):
                    if stop.is_set():
                        break
                    if method:
                        consume(channel, method, props, body)
        except Exception:
            logging.exception("Ingestion interrupted, reconnecting in 5 seconds")
            stop.wait(5)
