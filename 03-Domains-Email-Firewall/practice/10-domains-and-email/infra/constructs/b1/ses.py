from constructs import Construct
from aws_cdk import aws_iam as iam
from aws_cdk import aws_route53 as route53
from aws_cdk import aws_ses as ses


class B1EmailService(Construct):
    """
    Simple Email Service resources for one domain.

    - Email identities send mail from this domain.
    - SMTP users let third-party services send mail through SES.
    """

    def __init__(
        self,
        scope: Construct,
        id: str,
        domain_name: str,
        mail_from_subdomain: str,
        public_hosted_zone: route53.IPublicHostedZone,
        email_usernames: list[str],
        smtp_usernames: list[str],
    ) -> None:
        super().__init__(scope, id)

        configuration_set = ses.ConfigurationSet(
            scope=self,
            id="ConfigurationSet",
            reputation_metrics=True,
            sending_enabled=True,
            suppression_reasons=ses.SuppressionReasons.BOUNCES_AND_COMPLAINTS,
            tls_policy=ses.ConfigurationSetTlsPolicy.REQUIRE,
        )

        # Verify the domain: adds MX and DKIM records to the public zone
        domain_identity = ses.EmailIdentity(
            scope=self,
            id="DomainIdentity",
            identity=ses.Identity.public_hosted_zone(hosted_zone=public_hosted_zone),
            configuration_set=configuration_set,
            dkim_identity=ses.DkimIdentity.easy_dkim(
                signing_key_length=ses.EasyDkimSigningKeyLength.RSA_2048_BIT
            ),
            dkim_signing=True,
            feedback_forwarding=True,
            mail_from_behavior_on_mx_failure=ses.MailFromBehaviorOnMxFailure.REJECT_MESSAGE,
            mail_from_domain=f"{mail_from_subdomain}.{domain_name}",
        )

        for username in email_usernames:
            email_identity = ses.EmailIdentity(
                scope=self,
                id=f"{username}AT{domain_name.replace('.', '')}EmailIdentity",
                identity=ses.Identity.email(email=f"{username}@{domain_name}"),
                configuration_set=configuration_set,
                dkim_identity=ses.DkimIdentity.easy_dkim(
                    signing_key_length=ses.EasyDkimSigningKeyLength.RSA_2048_BIT
                ),
                dkim_signing=True,
                feedback_forwarding=True,
                mail_from_behavior_on_mx_failure=ses.MailFromBehaviorOnMxFailure.REJECT_MESSAGE,
                mail_from_domain=f"{mail_from_subdomain}.{domain_name}",
            )
            # Wait for the domain's DKIM records before creating address identities
            email_identity.node.add_dependency(domain_identity)

        for username in smtp_usernames:
            # Book bug fixed: the book builds this ID from domain_name twice, so two
            # SMTP users would collide. The ID now includes the username.
            smtp_user = iam.User(
                scope=self,
                id=f"{username}SmtpUser",
                user_name=f"SES-SMTP-{username}-{domain_name}",
            )
            smtp_user.add_to_policy(
                statement=iam.PolicyStatement(
                    actions=["ses:SendRawEmail"],
                    resources=["*"],
                    effect=iam.Effect.ALLOW,
                )
            )
