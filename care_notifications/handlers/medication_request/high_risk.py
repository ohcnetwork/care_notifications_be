from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_medication_request_high_risk


def handle_high_risk(medication_request) -> None:
    if not plugin_settings.MEDICATION_REQUEST_NOTIFY_HIGH_RISK or not medication_request.requested_product_id:
        return
    if not (
        plugin_settings.MEDICATION_REQUEST_HIGH_RISK_CATEGORY_SLUGS
        or plugin_settings.MEDICATION_REQUEST_HIGH_RISK_TAGS
    ):
        return
    transaction.on_commit(lambda: notify_medication_request_high_risk.delay(medication_request.id))
