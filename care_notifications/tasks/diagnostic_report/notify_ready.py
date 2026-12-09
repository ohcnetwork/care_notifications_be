from care.emr.models.diagnostic_report import DiagnosticReport
from celery import shared_task

from care_notifications.common.sms import facility_context
from care_notifications.common.types import EventType, ResourceType
from care_notifications.recipients.encounter import care_team_members
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users, send_patient_sms


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_diagnostic_report_ready(diagnostic_report_id: int):
    try:
        diagnostic_report = DiagnosticReport.objects.select_related(
            "service_request__requester", "patient", "encounter__facility"
        ).get(id=diagnostic_report_id)
    except DiagnosticReport.DoesNotExist:
        return

    recipients = set(care_team_members(diagnostic_report.encounter))
    if diagnostic_report.service_request.requester is not None:
        recipients.add(diagnostic_report.service_request.requester)
    if not recipients:
        return

    context = {"patient_name": diagnostic_report.patient.name}
    title = plugin_settings.DIAGNOSTIC_REPORT_READY_TITLE.format(**context)
    body = plugin_settings.DIAGNOSTIC_REPORT_READY_BODY.format(**context)

    notify_users(
        recipients=recipients,
        event_type=EventType.diagnostic_report_ready.value,
        resource_type=ResourceType.diagnostic_report.value,
        resource_id=diagnostic_report.external_id,
        title=title,
        body=body,
        facility_id=diagnostic_report.encounter.facility.external_id,
        payload={"patient_id": str(diagnostic_report.patient.external_id)},
    )


def report_name(diagnostic_report) -> str:
    code = diagnostic_report.code or {}
    if code.get("display"):
        return code["display"]
    service_request = diagnostic_report.service_request
    return service_request.title or (service_request.code or {}).get("display", "")


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_diagnostic_report_ready_sms(diagnostic_report_id: int):
    diagnostic_report = (
        DiagnosticReport.objects.select_related("patient", "facility", "encounter__facility", "service_request")
        .filter(id=diagnostic_report_id)
        .first()
    )
    if not diagnostic_report:
        return
    send_patient_sms(
        resource=diagnostic_report,
        resource_type=ResourceType.diagnostic_report,
        event_type=EventType.diagnostic_report_ready,
        phone_number=diagnostic_report.patient.phone_number,
        template=plugin_settings.DIAGNOSTIC_REPORT_READY_SMS_TEXT,
        context={
            "patient_name": diagnostic_report.patient.name,
            "report_name": report_name(diagnostic_report),
            **facility_context(diagnostic_report.facility or diagnostic_report.encounter.facility),
        },
    )
