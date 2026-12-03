from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_service_request_duplicate


def handle_duplicate(service_request) -> None:
    if not (
        plugin_settings.SERVICE_REQUEST_NOTIFY_DUPLICATE
        or plugin_settings.SERVICE_REQUEST_NOTIFY_REPEAT
    ):
        return
    transaction.on_commit(lambda: notify_service_request_duplicate.delay(service_request.id))
