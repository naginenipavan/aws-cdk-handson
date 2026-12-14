from constructs import Construct
from aws_cdk import Duration, RemovalPolicy
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_events as events
from aws_cdk import aws_s3 as s3

from infra.constructs.b1.api_gateway import B1ApiGateway
from infra.constructs.b1.aurora_db import B1AuroraDB
from infra.constructs.b1.docker_lambda import B1DockerLambdaFunction


class B2DownloadService(Construct):
    """Download service: API Lambda, ebook bucket, and the permissions it needs"""

    def __init__(
        self,
        scope: Construct,
        id: str,
        *,
        vpc: ec2.IVpc,
        event_bus: events.IEventBus,
        api_gateway: B1ApiGateway,
        aurora_db: B1AuroraDB,
        ebook_object_key: str = "real-life-iac-with-aws-cdk.pdf",
    ) -> None:
        super().__init__(scope, id)

        self.security_group = ec2.SecurityGroup(scope=self, id="SecurityGroup", vpc=vpc,
                                                description="Security group for the download service")

        self.bucket = s3.Bucket(
            scope=self, id="Bucket",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            versioned=True,
            removal_policy=RemovalPolicy.RETAIN,
        )

        api_lambda = B1DockerLambdaFunction(
            scope=self, id="ApiLambda",
            timeout_seconds=90, memory_size=256,
            directory="functions/download_service", dockerfile="Dockerfile.lambda",
            cmd=["code.api_handler.handler"],
            vpc=vpc, security_group=self.security_group,
            environment_vars={
                "EVENT_BUS_NAME": event_bus.event_bus_name,
                "DB_SECRET_NAME": aurora_db.cluster.secret.secret_name,
                "BUCKET_NAME": self.bucket.bucket_name,
                "EBOOK_OBJECT_KEY": ebook_object_key,
                "FRONTEND_URL": api_gateway.hosted_zone.zone_name,
                "CORS_ORIGINS": ",".join(api_gateway.cors_options.allow_origins),
            },
        )

        # The five permissions from the book, all from construct helpers (no hand-written policy)
        aurora_db.security_group.add_ingress_rule(peer=self.security_group, connection=ec2.Port.tcp(5432))
        aurora_db.cluster.secret.grant_read(api_lambda.function)
        self.bucket.grant_read(api_lambda.function, objects_key_pattern=ebook_object_key)
        event_bus.grant_put_events_to(api_lambda.function)
        api_gateway.add_lambda_route(path="download", handler=api_lambda.function)
