import json
import time
from typing import Any, Dict

import pika

from LAB3.rabbitmq import USER_QUEUE, declare_topology, get_connection


def send_notification(event: Dict[str, Any]) -> None:
    """Consumer side: imitation of sending notification."""
    print(
        "NOTIFICATION SERVICE: notification sent for "
        f"user_id={event.get('id')}, name={event.get('name')}, email={event.get('email')}"
    )


def on_message(channel, method, properties, body: bytes) -> None:
    try:
        event = json.loads(body.decode("utf-8"))
        print(f"NOTIFICATION SERVICE: event received: {event}")
        send_notification(event)
        channel.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as error:
        print(f"NOTIFICATION SERVICE: event processing error: {error}")
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)


def start_consumer() -> None:
    while True:
        try:
            connection = get_connection()
            channel = connection.channel()
            declare_topology(channel)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue=USER_QUEUE, on_message_callback=on_message)
            print(f"NOTIFICATION SERVICE: waiting for messages from queue '{USER_QUEUE}'")
            channel.start_consuming()
        except pika.exceptions.AMQPConnectionError:
            print("NOTIFICATION SERVICE: RabbitMQ is unavailable, retry in 5 seconds...")
            time.sleep(5)


if __name__ == "__main__":
    start_consumer()
