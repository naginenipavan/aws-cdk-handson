import aws_cdk as cdk
import pytest
from aws_cdk import aws_ec2 as ec2
from aws_cdk.assertions import Match, Template

from infra import constants as c
from infra.stack import MicroservicesStack


def build() -> Template:
    app = cdk.App()
    stack = MicroservicesStack(app, "Microservices-test", env=cdk.Environment(account=c.ACCOUNT, region=c.REGION))
    return Template.from_stack(stack)


def statements(t: Template) -> list[dict]:
    out = []
    for p in t.find_resources("AWS::IAM::Policy").values():
        out += p["Properties"]["PolicyDocument"]["Statement"]
    return out


def actions_of(stmt: dict) -> set[str]:
    a = stmt["Action"]
    return set([a] if isinstance(a, str) else a)


def test_http_api_has_the_custom_domain_and_access_logs():
    t = build()
    t.resource_count_is("AWS::ApiGatewayV2::Api", 1)
    t.has_resource_properties("AWS::ApiGatewayV2::DomainName", {"DomainName": "api.example.com"})
    t.has_resource_properties("AWS::ApiGatewayV2::Stage", {
        "StageName": "sandbox",
        "AccessLogSettings": Match.object_like({"Format": Match.any_value()}),
    })


def test_download_routes_go_through_a_vpc_link():
    t = build()
    t.resource_count_is("AWS::ApiGatewayV2::VpcLink", 1)
    routes = t.find_resources("AWS::ApiGatewayV2::Route")
    keys = sorted(r["Properties"]["RouteKey"] for r in routes.values())
    assert "ANY /download" in keys
    assert "ANY /download/{proxy+}" in keys


def test_aurora_is_encrypted_serverless_and_scales_to_zero():
    t = build()
    t.has_resource_properties("AWS::RDS::DBCluster", {
        "Engine": "aurora-postgresql",
        "EngineVersion": Match.string_like_regexp(r"^16\.13"),
        "StorageEncrypted": True,
        "ServerlessV2ScalingConfiguration": {"MinCapacity": 0, "MaxCapacity": 1},
    })


def test_only_the_vpn_and_the_two_services_can_reach_the_database_port():
    t = build()
    # The VPN rule is written inline on the database security group (same stack)
    db_sg = [sg["Properties"] for sg in t.find_resources("AWS::EC2::SecurityGroup").values()
             if sg["Properties"].get("GroupDescription") == "Security group for the database"]
    assert len(db_sg) == 1
    inline = db_sg[0].get("SecurityGroupIngress", [])
    vpn_rules = [r for r in inline if r.get("CidrIp") == c.VPN_CIDR_BLOCK and r.get("FromPort") == 5432]
    assert len(vpn_rules) == 1
    # The two service rules are separate resources, because the service groups live in another construct
    rules = [r["Properties"] for r in t.find_resources("AWS::EC2::SecurityGroupIngress").values()]
    sg_rules = [r for r in rules if r.get("FromPort") == 5432 and "SourceSecurityGroupId" in r]
    assert len(sg_rules) == 2  # download and email services


def test_download_lambda_is_a_container_image_with_its_environment():
    t = build()
    fns = [f["Properties"] for f in t.find_resources("AWS::Lambda::Function").values()
           if f["Properties"].get("PackageType") == "Image"]
    download = [f for f in fns if "DB_SECRET_NAME" in f["Environment"]["Variables"]
                and "EBOOK_OBJECT_KEY" in f["Environment"]["Variables"]]
    assert len(download) == 1
    assert download[0]["Environment"]["Variables"]["EBOOK_OBJECT_KEY"] == "real-life-iac-with-aws-cdk.pdf"


def test_download_lambda_can_read_the_ebook_and_put_events_but_not_write_it():
    t = build()
    stmts = statements(t)
    # CDK's grant_read emits s3:GetObject* (plus bucket read and list actions)
    ebook_reads = [s for s in stmts if any(a.startswith("s3:GetObject") for a in actions_of(s))]
    assert ebook_reads, "download service must read the ebook object"
    assert all("s3:PutObject" not in actions_of(s) for s in stmts), "no service should write the ebook"
    assert any("events:PutEvents" in actions_of(s) for s in stmts)


def test_email_lambda_is_allowed_to_send_mail_and_has_a_dead_letter_queue():
    t = build()
    assert any({"ses:SendEmail", "ses:SendRawEmail"} <= actions_of(s) for s in statements(t))
    fns = [f["Properties"] for f in t.find_resources("AWS::Lambda::Function").values()]
    assert any("DeadLetterConfig" in f for f in fns)
    t.resource_count_is("AWS::SQS::Queue", 1)


def test_trigger_rule_routes_only_the_two_download_events_to_the_email_lambda():
    t = build()
    t.has_resource_properties("AWS::Events::Rule", {
        "EventPattern": {
            "source": ["downloadService"],
            "detail-type": ["book.requested", "book.downloaded"],
        },
    })


def test_warm_up_rule_pings_every_four_minutes():
    t = build()
    t.has_resource_properties("AWS::Events::Rule", {"ScheduleExpression": "rate(4 minutes)"})


def test_error_path_min_capacity_above_max_is_rejected():
    # Error path: Aurora cannot scale from 2 ACU down to 1 ACU
    from infra.constructs.b1.aurora_db import B1AuroraDB
    app = cdk.App()
    stack = cdk.Stack(app, "Bad", env=cdk.Environment(account=c.ACCOUNT, region=c.REGION))
    vpc = ec2.Vpc.from_vpc_attributes(scope=stack, id="Vpc", vpc_id=c.VPC_ID,
                                      availability_zones=c.AVAILABILITY_ZONES, private_subnet_ids=c.PRIVATE_SUBNET_IDS)
    subnets = [ec2.Subnet.from_subnet_id(scope=stack, id=f"S{i}", subnet_id=s) for i, s in enumerate(c.PRIVATE_SUBNET_IDS)]
    import aws_cdk.aws_kms as kms
    key = kms.Key.from_key_arn(scope=stack, id="K", key_arn=c.KMS_KEY_ARN)
    with pytest.raises(RuntimeError, match="serverlessV2MaxCapacity must be greater than serverlessV2MinCapacity"):
        B1AuroraDB(scope=stack, id="Db", vpc=vpc, private_subnets=subnets, kms_key=key,
                   vpn_cidr_block=c.VPN_CIDR_BLOCK, service_name="x", database_name="y",
                   min_capacity=2, max_capacity=1)
        Template.from_stack(stack)
