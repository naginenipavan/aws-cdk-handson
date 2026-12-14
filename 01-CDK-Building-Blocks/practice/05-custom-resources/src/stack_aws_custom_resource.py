import aws_cdk as cdk

from aws_cdk import aws_batch as batch
from aws_cdk import aws_ec2 as ec2
from aws_cdk import custom_resources as cr
from constructs import Construct


class BatchStack(cdk.Stack):
    """AWS Batch compute environment with Container Insights set by a Custom Resource."""

    def __init__(self, scope: Construct, id: str, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)

        # Book uses a VPC lookup from SSM. That needs an AWS account at synth time,
        # so this practice creates a small VPC instead (see the note).
        vpc = ec2.Vpc(
            scope=self,
            id="Vpc",
            max_azs=2,
            nat_gateways=0,
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="public",
                    subnet_type=ec2.SubnetType.PUBLIC,
                ),
            ],
        )
        security_group = ec2.SecurityGroup(scope=self, id="BatchSg", vpc=vpc)

        # The book uses an L2 FargateComputeEnvironment (alpha). It is not in this
        # aws-cdk-lib version, so use the L1 CfnComputeEnvironment instead.
        compute_environment = batch.CfnComputeEnvironment(
            scope=self,
            id="ComputeEnvironment",
            type="MANAGED",
            compute_resources=batch.CfnComputeEnvironment.ComputeResourcesProperty(
                type="FARGATE",
                maxv_cpus=16,
                subnets=[subnet.subnet_id for subnet in vpc.public_subnets],
                security_group_ids=[security_group.security_group_id],
            ),
        )

        # Get the ECS Cluster ARN for the compute environment
        cluster = cr.AwsCustomResource(
            scope=self,
            id="BatchEcsCluster",
            policy=cr.AwsCustomResourcePolicy.from_sdk_calls(
                resources=cr.AwsCustomResourcePolicy.ANY_RESOURCE
            ),
            on_update=cr.AwsSdkCall(
                service="@aws-sdk/client-batch",
                action="DescribeComputeEnvironmentsCommand",
                parameters={
                    "computeEnvironments": [
                        compute_environment.attr_compute_environment_arn,
                    ],
                },
                physical_resource_id=cr.PhysicalResourceId.from_response(
                    "computeEnvironments.0.ecsClusterArn"
                ),
            ),
        )

        # Enable Container Insights for the ECS Cluster
        cr.AwsCustomResource(
            scope=self,
            id="ContainerInsights",
            policy=cr.AwsCustomResourcePolicy.from_sdk_calls(
                resources=cr.AwsCustomResourcePolicy.ANY_RESOURCE
            ),
            on_update=cr.AwsSdkCall(
                service="@aws-sdk/client-ecs",
                action="UpdateClusterCommand",
                parameters={
                    "cluster": cluster.get_response_field_reference(
                        "computeEnvironments.0.ecsClusterArn"
                    ),
                    "settings": [
                        {
                            "name": "containerInsights",
                            "value": "enabled",
                        },
                    ],
                },
                physical_resource_id=cr.PhysicalResourceId.of(
                    "compute-resource-insights"
                ),
            ),
        )
