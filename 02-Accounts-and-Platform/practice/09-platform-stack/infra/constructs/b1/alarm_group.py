from constructs import Construct
from aws_cdk import aws_sns as sns
from aws_cdk import aws_sns_subscriptions as sub


class B1AlarmGroup(Construct):
    """Create a topic to fan out alarms to subscribers"""

    def __init__(
        self,
        scope: Construct,
        id: str,
        group_name: str,
        subscription_enabled: bool,
        email_subscriptions: list[str],
    ) -> None:
        super().__init__(scope, id)

        self.topic = sns.Topic(
            scope=self,
            id="Topic",
            display_name=f"{group_name}-alarm-topic",
        )

        if subscription_enabled:
            for email in email_subscriptions:
                self.topic.add_subscription(
                    topic_subscription=sub.EmailSubscription(email_address=email)
                )
