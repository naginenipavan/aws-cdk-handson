"""
Publish random test events to the custom Event Bus (book code 14.4).

Run after `aws sso login`, with AWS_PROFILE, AWS_REGION and EVENT_BUS_NAME set:
    python -m scripts.put_events
The book's version ran its loop at import time. Here the loop is in main(), so tests can call it.
"""

import json
import os
import sys

from mimesis import Generic
from mimesis.locales import Locale


def main(client, event_bus_name: str, count: int = 2000) -> int:
    """Put `count` random events on the bus. Returns how many were sent."""
    generic = Generic(locale=Locale.EN)
    sent = 0
    for _ in range(count):
        data = {
            "email": generic.person.email(),
            "name": generic.person.full_name(),
            "created_at": generic.datetime.datetime(),
        }
        client.put_events(
            Entries=[
                {
                    "Source": "localTest",
                    "EventBusName": event_bus_name,
                    "DetailType": "eventTested",
                    "Detail": json.dumps(data, default=str),
                }
            ]
        )
        sent += 1
        if sent % 100 == 0:
            print(f"Sent {sent} events")  # noqa: T201
    return sent


if __name__ == "__main__":
    import boto3

    bus = os.getenv("EVENT_BUS_NAME", "")
    if not bus:
        sys.exit("Set EVENT_BUS_NAME (see SSM /pubsub/event-bus/name)")
    main(boto3.client("events"), bus, count=2000)
