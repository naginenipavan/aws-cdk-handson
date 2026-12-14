<a id="top"></a>

# ⚡ 05 - Frontend and Events

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapters 13 (React frontend) and 14 (event-driven architecture), book pages 188–216.
> **Why this matters:** the site visitors see is a static bucket behind CloudFront (13). The events that connect services are a bus with an archive and a Firehose to S3 (14). Chapter 16 publishes to that bus.

| # | Note | Status |
|---|------|--------|
| 13 | [React frontend](13-react-frontend.md) | ✅ read · synth and 8 tests pass · **no deploy, no React build** |
| 14 | [Event-driven architecture](14-event-driven-architecture.md) | ✅ read · synth, cfn-lint and 7 tests pass · **no deploy, no `put_events` to AWS** |

Practice: [`13-react-frontend`](practice/13-react-frontend) · [`14-event-driven`](practice/14-event-driven)

<br>

[↑ Back to top](#top) · [⬅ Course index](../README.md)
