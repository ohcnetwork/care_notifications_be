from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_referral_raised


def handle_raised(referral) -> None:
    if not plugin_settings.REFERRAL_NOTIFY_RAISED:
        return
    transaction.on_commit(lambda: notify_referral_raised.delay(referral.id))
