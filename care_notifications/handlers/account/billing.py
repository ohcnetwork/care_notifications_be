from django.db import transaction

from care_notifications.tasks import notify_account_billing


def handle_billing(account) -> None:
    transaction.on_commit(lambda: notify_account_billing.delay(account.id))
