from constructs import Construct

from infra.constants import FRONTEND_ALARM_EMAIL, PLATFORM_ALARM_EMAIL, AwsStage
from infra.constructs.b1.alarm_group import B1AlarmGroup
from infra.constructs.b1.billing_alarm import B1BillingAlarm


class B2Alarms(Construct):
    """Set up alarm topics and the billing alarm"""

    def __init__(self, scope: Construct, id: str, stage: AwsStage) -> None:
        super().__init__(scope, id)

        # Topics exist in every stage; subscriptions only where they should notify
        self.platform = B1AlarmGroup(
            scope=self,
            id="PlatformGroup",
            group_name="platform",
            subscription_enabled=stage in (AwsStage.PRODUCTION, AwsStage.MANAGEMENT),
            email_subscriptions=[PLATFORM_ALARM_EMAIL],
        )

        self.frontend = B1AlarmGroup(
            scope=self,
            id="FrontendGroup",
            group_name="frontend",
            subscription_enabled=stage == AwsStage.PRODUCTION,
            email_subscriptions=[FRONTEND_ALARM_EMAIL],
        )

        B1BillingAlarm(
            scope=self,
            id="200UsdBillingAlarm",
            notify_topic=self.platform.topic,
            threshold_usd=200,
        )
