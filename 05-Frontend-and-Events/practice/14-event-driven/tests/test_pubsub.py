import json

import aws_cdk as cdk
import pytest
from aws_cdk.assertions import Match, Template

from infra import constants as c
from infra.stack import PubSubStack
from scripts.put_events import main as put_events


def build(**kwargs) -> Template:
    app = cdk.App()
    stack = PubSubStack(app, "PubSub-test", env=cdk.Environment(account=c.SANDBOX_ACCOUNT, region=c.REGION), **kwargs)
    return Template.from_stack(stack)


def test_bucket_sends_events_to_eventbridge_and_moves_to_intelligent_tiering():
    t = build()
    # CDK sets S3 notifications with a custom resource, not on the bucket itself
    t.has_resource_properties("Custom::S3BucketNotifications", {
        "NotificationConfiguration": {"EventBridgeConfiguration": {}},
    })
    t.has_resource_properties("AWS::S3::Bucket", {
        "LifecycleConfiguration": Match.object_like({
            "Rules": Match.array_with([Match.object_like({
                "Transitions": [{"StorageClass": "INTELLIGENT_TIERING", "TransitionInDays": 60}],
            })]),
        }),
    })


def test_custom_bus_has_a_90_day_archive_and_a_schema_discoverer():
    t = build()
    t.resource_count_is("AWS::Events::EventBus", 1)
    t.has_resource_properties("AWS::Events::Archive", {"RetentionDays": 90})
    t.resource_count_is("AWS::EventSchemas::Discoverer", 1)


def test_firehose_is_direct_put_to_s3_with_gzip_and_partitioning():
    t = build()
    t.has_resource_properties("AWS::KinesisFirehose::DeliveryStream", {
        "DeliveryStreamType": "DirectPut",
        "ExtendedS3DestinationConfiguration": Match.object_like({
            "CompressionFormat": "GZIP",
            "BufferingHints": {"IntervalInSeconds": 60, "SizeInMBs": 64},
            "DynamicPartitioningConfiguration": {"Enabled": True},
        }),
    })


def test_firehose_adds_newline_and_extracts_source_and_detail_type():
    t = build()
    t.has_resource_properties("AWS::KinesisFirehose::DeliveryStream", {
        "ExtendedS3DestinationConfiguration": Match.object_like({
            "ProcessingConfiguration": {"Enabled": True, "Processors": [
                {"Type": "AppendDelimiterToRecord", "Parameters": [{"ParameterName": "Delimiter", "ParameterValue": "\\n"}]},
                {"Type": "MetadataExtraction", "Parameters": Match.array_with([
                    {"ParameterName": "JsonParsingEngine", "ParameterValue": "JQ-1.6"},
                ])},
            ]},
        }),
    })


def test_rule_sends_this_accounts_events_to_firehose():
    t = build()
    t.has_resource_properties("AWS::Events::Rule", {
        "EventPattern": {"account": [{"Ref": "AWS::AccountId"}]},  # Aws.ACCOUNT_ID resolves to a Ref
        "Targets": Match.array_with([Match.object_like({"Arn": Match.object_like({"Fn::GetAtt": Match.any_value()})})]),
    })


def test_put_events_sends_one_call_per_event_with_the_expected_shape():
    class FakeClient:
        def __init__(self):
            self.calls = []

        def put_events(self, Entries):
            self.calls.append(Entries)
            return {"Entries": [{"EventId": "x"}]}

    fake = FakeClient()
    sent = put_events(fake, "my-bus", count=5)
    assert sent == 5 and len(fake.calls) == 5
    entry = fake.calls[0][0]
    assert entry["Source"] == "localTest"
    assert entry["EventBusName"] == "my-bus"
    assert entry["DetailType"] == "eventTested"
    detail = json.loads(entry["Detail"])
    assert set(detail) == {"email", "name", "created_at"}


def test_bad_buffer_interval_is_a_synth_time_error_only_if_cfn_lint_runs():
    # Error path: Firehose allows 60-900 seconds. CDK does not check this range.
    # The template builds; the range is checked by cfn-lint (see the note).
    t = build(buffer_interval_in_seconds=30)
    t.has_resource_properties("AWS::KinesisFirehose::DeliveryStream", {
        "ExtendedS3DestinationConfiguration": Match.object_like({"BufferingHints": {"IntervalInSeconds": 30, "SizeInMBs": 64}}),
    })
