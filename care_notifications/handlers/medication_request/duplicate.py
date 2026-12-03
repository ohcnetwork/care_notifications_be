from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_medication_request_duplicate


def handle_duplicate(medication_request) -> None:
    if not plugin_settings.MEDICATION_REQUEST_NOTIFY_DUPLICATE:
        return
    transaction.on_commit(
        lambda: notify_medication_request_duplicate.delay(medication_request.id)
    )
