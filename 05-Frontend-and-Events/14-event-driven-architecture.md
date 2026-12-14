<a id="top"></a>

# ⚡ 14 - Event-Driven Architecture

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 14, book pages 201–216. Code repo: <https://github.com/Real-Life-IaC/ch-event-driven-architecture>
> **Priority:** high. Later chapters (the eBook email flow) publish to this bus, so the pattern matters.
> **Running example:** a custom event bus that stores every event in S3 through Kinesis Firehose, then a script that publishes 2,000 fake events.
> **Status:** chapter read in full. Practice in [`practice/14-event-driven`](practice/14-event-driven): synth, cfn-lint and 7 tests **pass**. **Not run:** any `put_events` call to AWS, Firehose delivery to S3, the archive or the schema discoverer.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Why events](#s1) | Lesson |
| 2 | [The event bus, archive and schemas](#s2) | Lesson |
| 3 | [Storing events in S3 with Firehose](#s3) | Lesson |
| 4 | [Bucket events into EventBridge](#s4) | Lesson |
| 5 | [Publishing test events](#s5) | Lesson |
| 6 | [Example: what was built and tested](#s6) | Example |
| 7 | [Problems found in the book](#s7) | Lesson |
| 8 | [What was not run](#s8) | Lesson |
| — | [Interview lines](#say-this) · [Cheat sheet](#cheat-sheet) | |

<br>

---

<br>

<a id="s1"></a>
## 1. Why events

> **Event** = a message that says something happened (`book.requested`). The producer does not know who listens.

In an event-driven system, services talk through a bus. A new consumer can be added later without touching the producer. The cost is that you must track events yourself: what was sent, what was received, and what failed.

```mermaid
flowchart LR
    P[Producer] -->|put_events| BUS[Custom event bus]
    BUS --> ARC[(Archive, 90 days)]
    BUS --> RULE[Rule]
    RULE --> FH[Firehose]
    FH --> S3[(S3, gzip, partitioned)]
```

> 👉 The bus decouples services. The archive lets you replay past events.

<br>

---

<br>

<a id="s2"></a>
## 2. The event bus, archive and schemas

The book's `B1EventBus` construct makes three things:

| Piece | Setting | Use |
|-------|---------|-----|
| Custom bus | `events.EventBus` | Keeps app events apart from the default bus |
| Archive | 90 days, filtered to this account | Replay events after a bug fix |
| Schema discoverer | `schemas.CfnDiscoverer` | Records the shape of each event type |

The bus name and ARN go into SSM (`/pubsub/event-bus/name` and `/arn`), so the download and email services in later chapters can find it.

> ⚠️ **Pitfall:** the archive stores only what matches its event pattern. An empty pattern stores everything, but it costs more to keep.

<br>

---

<br>

<a id="s3"></a>
## 3. Storing events in S3 with Firehose

Firehose buffers events and writes them to S3 in batches. The book's `B1Firehose` construct:

- **Buffering:** 60 seconds or 64 MiB, whichever comes first.
- **Compression:** GZIP.
- **Processors:** `AppendDelimiterToRecord` (adds a newline per record), then `MetadataExtraction` with a JQ query that reads `source` and `detail-type`.
- **Dynamic partitioning:** the S3 prefix is built from those two fields plus the date, so events sort into folders such as `downloadService/book.requested/date=…/`.
- **Logging:** a CloudWatch log group and stream for delivery errors.

The book uses an L1 resource (`CfnDeliveryStream`) for these options. It does not say why.

```python
processing = firehose.CfnDeliveryStream.ProcessingConfigurationProperty(
    enabled=True,
    processors=[
        firehose.CfnDeliveryStream.ProcessorProperty(
            type="AppendDelimiterToRecord",
            parameters=[firehose.CfnDeliveryStream.ProcessorParameterProperty(
                parameter_name="Delimiter", parameter_value="\\n")],
        ),
        # ... MetadataExtraction with JQ-1.6 ...
    ],
)
```

> 👉 The S3 bucket has `event_bridge_enabled=True`. Every object the bucket receives also becomes an event on the default bus.

<br>

---

<br>

<a id="s4"></a>
## 4. Bucket events into EventBridge

A rule sends every event from this account on the custom bus to the Firehose stream. The book uses the `KinesisFirehoseStream` target.

> ⚠️ **Pitfall:** in this CDK version the `KinesisFirehoseStream` target is deprecated (`Use FirehoseDeliveryStream`). It still synthesizes, so the practice keeps the book's target and records the warning.

<br>

---

<br>

<a id="s5"></a>
## 5. Publishing test events

The book's script publishes 2,000 random events with `mimesis`, one `put_events` call each.

The book's version runs its loop at import time. The practice moves the loop into `main(client, bus, count)`, so a test can pass a fake client. The script reads `EVENT_BUS_NAME` and exits with a message if it is missing.

```bash
export AWS_PROFILE=sandbox          # after aws sso login
export EVENT_BUS_NAME=<bus name from /pubsub/event-bus/name>
python -m scripts.put_events
```

> 👉 Publishing 2,000 events is cheap, but the archive and Firehose still bill per event. Use a sandbox account.

<br>

---

<br>

<a id="s6"></a>
## 6. Example: what was built and tested

| Check | Result |
|-------|--------|
| Unit tests (`pytest`) | **7 passed** |
| S3 bucket: EventBridge on, Intelligent-Tiering after 60 days | passes |
| Custom bus: one archive with 90 days, one schema discoverer | passes |
| Firehose: DirectPut, GZIP, 60 s / 64 MiB buffer, dynamic partitioning | passes |
| Firehose processors: newline delimiter and JQ-1.6 metadata | passes |
| Rule sends this account's events to Firehose | passes |
| `put_events` sends one call per event with the right shape (fake client) | passes |
| `cdk synth` (CLI) | rc 0 |
| `cfn-lint` | rc 0 |

**Error path:** a buffer interval of 30 seconds. Firehose's documented range is 60 to 900 seconds (**not re-checked in the AWS docs for this note**), but CDK and cfn-lint accept 30 without a warning. The service would reject it at deploy time (**not verified**: no deploy was run).

<br>

---

<br>

<a id="s7"></a>
## 7. Problems found in the book

| Problem | What was done |
|---------|---------------|
| The publish script runs its loop when imported | Moved into `main()` so tests can run it |
| The book uses a deprecated Firehose target without a note | Kept, with the deprecation warning recorded |
| Buffer ranges are not checked by CDK or cfn-lint | Noted as a deploy-time check |

<br>

---

<br>

<a id="s8"></a>
## 8. What was not run

- **No deploy.** No bus, bucket, archive or Firehose stream was created.
- **No `put_events` call** to AWS. The test uses a fake client only.
- **No Firehose delivery** check: no files were written to S3, so gzip and partitioning are untested.
- **Unverified:** the archive replay and the schema discoverer output.

<br>

---

<br>

<a id="say-this"></a>
## 🎯 Interview lines ("Say this")

**Why use an event bus instead of direct calls?**
Producers do not need to know their consumers, so you can add a consumer without changing the producer.

**How do you keep events for later replay?**
An EventBridge archive with a retention period, here 90 days.

**How do events get into S3 without code?**
A rule sends them to Firehose, which buffers, compresses and writes them to S3 with partitioned prefixes.

**Why use Firehose and not write each event to S3 yourself?**
Firehose batches, compresses and retries, so you make far fewer S3 writes and do not manage the batching.

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
BUS
custom EventBus, name and ARN in SSM (/pubsub/event-bus/...)
archive 90 days, filtered by account
schema discoverer on the bus

STORAGE
S3 event_bridge_enabled=True
Intelligent-Tiering after 60 days

FIREHOSE
DirectPut -> S3, GZIP
buffer 60 s or 64 MiB
processors: AppendDelimiterToRecord, MetadataExtraction (JQ-1.6)
prefix from source and detail-type, plus date

RULE
events from this account -> Firehose target

GOTCHAS
KinesisFirehoseStream target is deprecated here
buffer 30 s passes synth, fails only at deploy (unverified)
script loop must not run on import

NOT RUN
put_events to AWS, Firehose delivery, archive replay, schema output
```

<br>

[⬆ Back to top](#top) · [⬅ Section index](README.md)
