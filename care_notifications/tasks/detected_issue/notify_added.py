from care.emr.models.allergy_intolerance import AllergyIntolerance
from care.emr.models.condition import Condition
from care.emr.models.detected_issue import DetectedIssue
from care.emr.models.diagnostic_report import DiagnosticReport
from care.emr.models.medication_request import MedicationRequest
from care.emr.models.observation import Observation
from care.emr.models.service_request import ServiceRequest
from care.users.models import User
from celery import shared_task

from care_notifications.common.types import EventType, ResourceType
from care_notifications.models.in_app_notification import InAppNotification
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users


def coded(field):
    return lambda obj: (getattr(obj, field) or {}).get("display", "")


def medication_name(medication_request):
    if medication_request.requested_product_id:
        return medication_request.requested_product.name
    return (medication_request.medication or {}).get("display", "")


# resource_type -> (queryset, display name)
RESOURCE_NAMES = {
    "medication_request": (MedicationRequest.objects.select_related("requested_product"), medication_name),
    "allergy_intolerance": (AllergyIntolerance.objects.all(), coded("code")),
    "condition": (Condition.objects.all(), coded("code")),
    "observation": (Observation.objects.all(), coded("main_code")),
    "diagnostic_report": (DiagnosticReport.objects.all(), coded("code")),
    "service_request": (ServiceRequest.objects.all(), lambda obj: obj.title),
}


def involved_names(detected_issue) -> list[str]:
    names = []
    for link in detected_issue.resources.all():
        queryset, name = RESOURCE_NAMES.get(link.resource_type, (None, None))
        obj = queryset.filter(external_id=link.resource_id).first() if queryset is not None else None
        if obj and name(obj):
            names.append(name(obj))
    return names


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_detected_issue_added(detected_issue_id: int):
    detected_issue = (
        DetectedIssue.objects.select_related("patient", "encounter__facility").filter(id=detected_issue_id).first()
    )
    if not detected_issue:
        return

    event_type = EventType.detected_issue_added.value
    if InAppNotification.objects.filter(event_type=event_type, resource_id=detected_issue.external_id).exists():
        return

    encounter = detected_issue.encounter
    recipients = list(User.objects.filter(id__in=encounter.care_team_users or [], is_active=True))
    if not recipients:
        return

    involved = ", ".join(involved_names(detected_issue))
    context = {
        "patient_name": detected_issue.patient.name,
        "severity": detected_issue.severity,
        "category": detected_issue.category,
        "involved": involved or "not specified",
    }
    notify_users(
        recipients=recipients,
        event_type=event_type,
        resource_type=ResourceType.detected_issue.value,
        resource_id=detected_issue.external_id,
        title=plugin_settings.DETECTED_ISSUE_ADDED_TITLE.format(**context),
        body=plugin_settings.DETECTED_ISSUE_ADDED_BODY.format(**context),
        facility_id=encounter.facility.external_id,
        payload={
            "patient_id": str(detected_issue.patient.external_id),
            "encounter_id": str(encounter.external_id),
            "category": detected_issue.category,
            "severity": detected_issue.severity,
            "involved": involved,
        },
    )
