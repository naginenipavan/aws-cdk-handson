# Practice 14 - Event-driven architecture

Companion to [`05-Frontend-and-Events/14-event-driven-architecture.md`](../../14-event-driven-architecture.md).

| Path | What it is |
|------|-----------|
| `infra/constructs/b1/storage.py` | `B1Storage`: S3 bucket with EventBridge on, Intelligent-Tiering after 60 days |
| `infra/constructs/b1/eventbus.py` | `B1EventBus`: custom bus, 90-day archive, schema discoverer, SSM parameters |
| `infra/constructs/b1/firehose.py` | `B1Firehose`: Firehose to S3 (L1), processors, dynamic partitioning, rule |
| `infra/stack.py`, `app.py` | `PubSub-sandbox` stack |
| `scripts/put_events.py` | Publishes events with `mimesis`. The loop is in `main()` (the book's version ran at import). |
| `tests/test_pubsub.py` | 7 tests, including the publish script with a fake client |

**Run:**

```bash
pip install -r requirements-dev.txt
python -m pytest                      # expect 7 passed
cdk synth                             # expect rc 0
cfn-lint cdk.out/PubSub-sandbox.template.json   # expect rc 4 (warnings only)

# Only with a real sandbox account (not run here):
export AWS_PROFILE=sandbox EVENT_BUS_NAME=<name from /pubsub/event-bus/name>
python -m scripts.put_events
```

**Not included:** any `put_events` call to AWS, Firehose delivery to S3, archive replay, and the schema discoverer output.
