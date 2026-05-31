import json
import os
from typing import Any, Dict

import pika

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD", "guest")

USER_EXCHANGE = "user.exchange"
USER_QUEUE = "user.events"
USER_ROUTING_KEY = "user.created"
USER_BINDING_KEY = "user.#"


def get_connection() -> pika.BlockingConnection:
    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASSWORD)
    parameters = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials,
        heartbeat=60,
        blocked_connection_timeout=30,
    )
    return pika.BlockingConnection(parameters)


def declare_topology(channel: pika.adapters.blocking_connection.BlockingChannel) -> None:
    """Creates exchange, queue and binding for application events."""
    channel.exchange_declare(exchange=USER_EXCHANGE, exchange_type="topic", durable=True)
    channel.queue_declare(queue=USER_QUEUE, durable=True)
    channel.queue_bind(exchange=USER_EXCHANGE, queue=USER_QUEUE, routing_key=USER_BINDING_KEY)


def publish_user_created_event(event: Dict[str, Any]) -> None:
    """Producer side: sends UserCreated event to RabbitMQ."""
    connection = get_connection()
    try:
        channel = connection.channel()
        declare_topology(channel)
        channel.basic_publish(
            exchange=USER_EXCHANGE,
            routing_key=USER_ROUTING_KEY,
            body=json.dumps(event, ensure_ascii=False).encode("utf-8"),
            properties=pika.BasicProperties(
                delivery_mode=2,
                content_type="application/json",
            ),
        )
    finally:
        connection.close()
