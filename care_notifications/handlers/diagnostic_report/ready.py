from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import (
    notify_diagnostic_report_ready,
    notify_diagnostic_report_ready_sms,
    notify_service_request_result_abnormal,
)


def handle_ready(diagnostic_report) -> None:
    if plugin_settings.DIAGNOSTIC_REPORT_NOTIFY_READY:
        transaction.on_commit(lambda: notify_diagnostic_report_ready.delay(diagnostic_report.id))
    if plugin_settings.DIAGNOSTIC_REPORT_SMS_READY:
        transaction.on_commit(lambda: notify_diagnostic_report_ready_sms.delay(diagnostic_report.id))
    if plugin_settings.SERVICE_REQUEST_NOTIFY_RESULT_ABNORMAL and plugin_settings.SERVICE_REQUEST_INTERPRETATION_NOTIFY_VALUES:
        transaction.on_commit(lambda: notify_service_request_result_abnormal.delay(diagnostic_report.id))
