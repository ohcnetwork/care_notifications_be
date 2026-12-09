from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_diagnostic_report_ready, notify_diagnostic_report_ready_sms


def handle_ready(diagnostic_report) -> None:
    if plugin_settings.DIAGNOSTIC_REPORT_NOTIFY_READY:
        transaction.on_commit(lambda: notify_diagnostic_report_ready.delay(diagnostic_report.id))
    if plugin_settings.DIAGNOSTIC_REPORT_SMS_READY:
        transaction.on_commit(lambda: notify_diagnostic_report_ready_sms.delay(diagnostic_report.id))
