from constructs import Construct
from aws_cdk import Duration, RemovalPolicy
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_kms as kms
from aws_cdk import aws_logs as logs
from aws_cdk import aws_rds as rds


class B1AuroraDB(Construct):
    """Serverless Aurora PostgreSQL in private subnets. Scales to 0 ACU when idle (book: pauses after a few minutes)."""

    def __init__(
        self,
        scope: Construct,
        id: str,
        *,
        vpc: ec2.IVpc,
        private_subnets: list[ec2.ISubnet],
        kms_key: kms.IKey,
        vpn_cidr_block: str,
        service_name: str,
        database_name: str,
        port: int = 5432,
        max_capacity: float = 1,
        min_capacity: float = 0,
    ) -> None:
        super().__init__(scope, id)

        self.database_name = database_name
        self.security_group = ec2.SecurityGroup(
            scope=self, id="SecurityGroup", vpc=vpc, description="Security group for the database",
        )
        # Lets clients on the VPN reach the database (chapter 15)
        self.security_group.add_ingress_rule(
            peer=ec2.Peer.ipv4(vpn_cidr_block),
            connection=ec2.Port.tcp(port),
            description="Allow access to the database from VPN",
        )

        self.credentials = rds.Credentials.from_generated_secret(
            username="postgres",
            secret_name=f"/{service_name}/storage/cluster/credentials",
            exclude_characters="%+~`#$&*()|[]{} :;<>?!'/@\"",
        )

        self.cluster = rds.DatabaseCluster(
            scope=self, id="Database",
            engine=rds.DatabaseClusterEngine.aurora_postgres(version=rds.AuroraPostgresEngineVersion.VER_16_13),
            backup=rds.BackupProps(retention=Duration.days(15)),
            cloudwatch_logs_exports=["postgresql"],
            cloudwatch_logs_retention=logs.RetentionDays.ONE_MONTH,
            credentials=self.credentials,
            default_database_name=database_name,
            deletion_protection=False,  # book: usually true in real life
            iam_authentication=True,
            port=port,
            removal_policy=RemovalPolicy.DESTROY,  # book: usually RETAIN in real life
            serverless_v2_max_capacity=max_capacity,
            serverless_v2_min_capacity=min_capacity,
            security_groups=[self.security_group],
            storage_encrypted=True,
            storage_encryption_key=kms_key,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(subnets=private_subnets),
            writer=rds.ClusterInstance.serverless_v2(
                id="Writer",
                allow_major_version_upgrade=False,
                auto_minor_version_upgrade=True,
                enable_performance_insights=False,
                publicly_accessible=False,
            ),
        )
