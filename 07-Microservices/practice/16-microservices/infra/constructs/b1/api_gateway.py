import json

from constructs import Construct
from aws_cdk import Duration
from aws_cdk import aws_apigatewayv2 as apigwv2
from aws_cdk import aws_apigatewayv2_integrations as integrations
from aws_cdk import aws_certificatemanager as acm
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_route53 as route53
from aws_cdk import aws_route53_targets as route53_targets


class B1ApiGateway(Construct):
    """HTTP API with a custom domain, a VPC link to private Lambdas, access logs and a DNS record"""

    def __init__(
        self,
        scope: Construct,
        id: str,
        *,
        vpc: ec2.IVpc,
        private_subnets: list[ec2.ISubnet],
        hosted_zone: route53.IHostedZone,
        certificate: acm.ICertificate,
        subdomain_name: str,
        stage_name: str,
        throttling_rate_limit: int = 20,
        throttling_burst_limit: int = 40,
    ) -> None:
        super().__init__(scope, id)

        self.hosted_zone = hosted_zone
        self.security_group = ec2.SecurityGroup(
            scope=self, id="SecurityGroup", vpc=vpc, description="Security group for the API Gateway",
        )

        log_group = logs.LogGroup(scope=self, id="LogGroup", retention=logs.RetentionDays.ONE_MONTH)

        self.cors_options = apigwv2.CorsPreflightOptions(
            allow_origins=[f"https://{hosted_zone.zone_name}", f"https://www.{hosted_zone.zone_name}"],
            allow_methods=[apigwv2.CorsHttpMethod.ANY],
            allow_headers=["*"],
            allow_credentials=True,
        )

        api_domain_name = apigwv2.DomainName(
            scope=self, id="DomainName",
            certificate=certificate,
            domain_name=f"{subdomain_name}.{hosted_zone.zone_name}",
            security_policy=apigwv2.SecurityPolicy.TLS_1_2,
        )

        self.http_api = apigwv2.HttpApi(
            scope=self, id="HttpApi",
            cors_preflight=self.cors_options,
            default_domain_mapping=apigwv2.DomainMappingOptions(domain_name=api_domain_name),
            description="API Gateway aggregating all microservices",
            disable_execute_api_endpoint=True,
        )

        self.http_api.add_vpc_link(
            vpc=vpc,
            security_groups=[self.security_group],
            subnets=ec2.SubnetSelection(subnets=private_subnets),
        )

        stage = self.http_api.add_stage(
            id="Stage",
            stage_name=stage_name,
            auto_deploy=True,
            throttle=apigwv2.ThrottleSettings(burst_limit=throttling_burst_limit, rate_limit=throttling_rate_limit),
        )

        # Access logs are an L1 setting, so the property is set on the CfnStage
        cfn_stage: apigwv2.CfnStage = stage.node.default_child
        cfn_stage.access_log_settings = apigwv2.CfnStage.AccessLogSettingsProperty(
            destination_arn=log_group.log_group_arn,
            format=json.dumps({
                "requestId": "$context.requestId",
                "sourceIp": "$context.identity.sourceIp",
                "requestTime": "$context.requestTime",
                "httpMethod": "$context.httpMethod",
                "path": "$context.path",
                "status": "$context.status",
                "responseLength": "$context.responseLength",
                "domainName": "$context.domainName",
            }),
        )

        # Role that API Gateway assumes to write access logs
        logs_role = iam.Role(scope=self, id="LogsRole", assumed_by=iam.ServicePrincipal("apigateway.amazonaws.com"))
        log_group.grant_write(logs_role)

        route53.ARecord(
            scope=self, id="ARecord",
            zone=hosted_zone,
            record_name=subdomain_name,
            target=route53.RecordTarget.from_alias(route53_targets.ApiGatewayv2DomainProperties(
                regional_domain_name=api_domain_name.regional_domain_name,
                regional_hosted_zone_id=api_domain_name.regional_hosted_zone_id,
            )),
        )

    def add_lambda_route(self, *, path: str, handler: lambda_.IFunction) -> None:
        """Send {path} and everything under it to a Lambda, through the VPC link"""
        self.http_api.add_routes(
            path=f"/{path}",
            methods=[apigwv2.HttpMethod.ANY],
            integration=integrations.HttpLambdaIntegration(id=f"{path}Integration", handler=handler),
        )
        self.http_api.add_routes(
            path=f"/{path}/{{proxy+}}",
            methods=[apigwv2.HttpMethod.ANY],
            integration=integrations.HttpLambdaIntegration(id=f"{path}ProxyIntegration", handler=handler),
        )
