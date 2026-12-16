from care.emr.models.diagnostic_report import DiagnosticReport
from care.emr.models.observation import Observation
from celery import shared_task

from care_notifications.common.tags import normalise
from care_notifications.common.types import EventType, ResourceType
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users
from care_notifications.tasks.diagnostic_report.notify_ready import report_name


def format_value(value) -> str:
    value = value or {}
    unit = value.get("unit") or {}
    unit_name = unit.get("code") or unit.get("display") or ""
    return f"{value.get('value', '')} {unit_name}".strip()


def flagged_results(diagnostic_report) -> list[str]:
    """Results (and components) whose interpretation is one of SERVICE_REQUEST_INTERPRETATION_NOTIFY_VALUES."""
    watched = {normalise(value) for value in plugin_settings.SERVICE_REQUEST_INTERPRETATION_NOTIFY_VALUES}
    lines = []
    observations = Observation.objects.filter(diagnostic_report=diagnostic_report).exclude(
        status="entered_in_error"
    )
    for observation in observations.order_by("created_date"):
        name = (observation.main_code or {}).get("display", "")
        label = (observation.interpretation or {}).get("display", "")
        if normalise(label) in watched:
            lines.append(f"{name} {format_value(observation.value)} ({label})".strip())
        for component in observation.component or []:
            label = (component.get("interpretation") or {}).get("display", "")
            if isinstance(component.get("interpretation"), dict) and normalise(label) in watched:
                part = (component.get("code") or {}).get("display", "")
                lines.append(f"{part} {format_value(component.get('value'))} ({label})".strip())
    return lines


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_service_request_result_abnormal(diagnostic_report_id: int):
    diagnostic_report = (
        DiagnosticReport.objects.select_related(
            "patient", "facility", "encounter__facility", "service_request__requester"
        )
        .filter(id=diagnostic_report_id)
        .first()
    )
    if not diagnostic_report:
        return
    service_request = diagnostic_report.service_request
    requester = service_request.requester
    if requester is None or not requester.is_active:
        return

    results = flagged_results(diagnostic_report)
    if not results:
        return

    facility = diagnostic_report.facility or diagnostic_report.encounter.facility
    context = {
        "patient_name": diagnostic_report.patient.name,
        "report_name": report_name(diagnostic_report),
        "results": "; ".join(results),
    }
    notify_users(
        recipients=[requester],
        event_type=EventType.service_request_result_abnormal.value,
        resource_type=ResourceType.service_request.value,
        resource_id=service_request.external_id,
        title=plugin_settings.SERVICE_REQUEST_RESULT_ABNORMAL_TITLE.format(**context),
        body=plugin_settings.SERVICE_REQUEST_RESULT_ABNORMAL_BODY.format(**context),
        facility_id=facility.external_id,
        payload={
            "patient_id": str(diagnostic_report.patient.external_id),
            "diagnostic_report_id": str(diagnostic_report.external_id),
        },
    )
