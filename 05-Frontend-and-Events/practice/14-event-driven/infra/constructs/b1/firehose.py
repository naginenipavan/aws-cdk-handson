from typing import Optional

from constructs import Construct
from aws_cdk import Aws
from aws_cdk import aws_events as events
from aws_cdk import aws_events_targets as targets
from aws_cdk import aws_iam as iam
from aws_cdk import aws_logs as logs
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_kinesisfirehose as firehose


class B1Firehose(Construct):
    """Buffer events from the Event Bus into S3 with Kinesis Data Firehose (L1: no L2 yet)"""

    def __init__(
        self,
        scope: Construct,
        id: str,
        *,
        bucket: s3.IBucket,
        event_bus: events.IEventBus,
        buffer_interval_in_seconds: int = 60,
        buffer_size_in_mbs: int = 64,
    ) -> None:
        super().__init__(scope, id)

        log_group = logs.LogGroup(scope=self, id="S3DeliveryStreamLogGroup", retention=logs.RetentionDays.ONE_MONTH)
        log_stream = logs.LogStream(scope=self, id="S3DeliveryStreamLogStream", log_group=log_group)

        delivery_role = iam.Role(
            scope=self, id="DeliveryRole",
            assumed_by=iam.ServicePrincipal(service="firehose.amazonaws.com"),
        )
        bucket.grant_write(delivery_role)
        log_group.grant_write(delivery_role)

        # Add a newline after each record, and pull source and detail-type out of each event
        processing_configuration = firehose.CfnDeliveryStream.ProcessingConfigurationProperty(
            enabled=True,
            processors=[
                firehose.CfnDeliveryStream.ProcessorProperty(
                    type="AppendDelimiterToRecord",
                    parameters=[
                        firehose.CfnDeliveryStream.ProcessorParameterProperty(
                            parameter_name="Delimiter", parameter_value="\\n",
                        ),
                    ],
                ),
                firehose.CfnDeliveryStream.ProcessorProperty(
                    type="MetadataExtraction",
                    parameters=[
                        firehose.CfnDeliveryStream.ProcessorParameterProperty(
                            parameter_name="MetadataExtractionQuery",
                            parameter_value='{source:.source, detail_type:."detail-type"}',
                        ),
                        firehose.CfnDeliveryStream.ProcessorParameterProperty(
                            parameter_name="JsonParsingEngine", parameter_value="JQ-1.6",
                        ),
                    ],
                ),
            ],
        )

        s3_destination = firehose.CfnDeliveryStream.ExtendedS3DestinationConfigurationProperty(
            bucket_arn=bucket.bucket_arn,
            role_arn=delivery_role.role_arn,
            buffering_hints=firehose.CfnDeliveryStream.BufferingHintsProperty(
                interval_in_seconds=buffer_interval_in_seconds,
                size_in_m_bs=buffer_size_in_mbs,
            ),
            cloud_watch_logging_options=firehose.CfnDeliveryStream.CloudWatchLoggingOptionsProperty(
                enabled=True,
                log_group_name=log_group.log_group_name,
                log_stream_name=log_stream.log_stream_name,
            ),
            compression_format="GZIP",
            dynamic_partitioning_configuration=firehose.CfnDeliveryStream.DynamicPartitioningConfigurationProperty(
                enabled=True,
                retry_options=firehose.CfnDeliveryStream.RetryOptionsProperty(duration_in_seconds=10),
            ),
            processing_configuration=processing_configuration,
            error_output_prefix="errors/!{firehose:error-output-type}/date=!{timestamp:yyyy}-!{timestamp:MM}-!{timestamp:dd}/",
            prefix="!{partitionKeyFromQuery:source}/!{partitionKeyFromQuery:detail_type}/date=!{timestamp:yyyy}-!{timestamp:MM}-!{timestamp:dd}/",
        )

        delivery_stream = firehose.CfnDeliveryStream(
            scope=self,
            id="S3DeliveryStream",
            delivery_stream_type="DirectPut",
            delivery_stream_encryption_configuration_input=firehose.CfnDeliveryStream.DeliveryStreamEncryptionConfigurationInputProperty(
                key_type="AWS_OWNED_CMK",
            ),
            extended_s3_destination_configuration=s3_destination,
        )
        # The role, log stream and log group must exist before the stream
        delivery_stream.node.add_dependency(delivery_role)
        delivery_stream.node.add_dependency(log_stream)
        delivery_stream.node.add_dependency(log_group)

        # Send every event from this account on the custom bus to the stream
        events.Rule(
            scope=self,
            id="S3DeliveryStreamRule",
            event_bus=event_bus,
            event_pattern=events.EventPattern(account=[Aws.ACCOUNT_ID]),
            targets=[targets.KinesisFirehoseStream(stream=delivery_stream)],
        )
