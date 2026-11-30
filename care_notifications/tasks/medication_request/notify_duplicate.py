from care.emr.models.medication_request import MedicationRequest
from care.emr.resources.medication.request.spec import MedicationRequestStatus
from celery import shared_task
from django.db.models import Q
from django.utils import timezone

from care_notifications.common.types import EventType, ResourceType
from care_notifications.recipients.order import order_alert_recipients
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users

OPEN = [MedicationRequestStatus.active.value, MedicationRequestStatus.on_hold.value]


def same_medication(medication_request) -> Q | None:
    if medication_request.requested_product_id:
        return Q(requested_product_id=medication_request.requested_product_id)
    medication = medication_request.medication or {}
    if medication.get("code"):
        return Q(medication__code=medication["code"], medication__system=medication.get("system"))
    return None


def medication_name(medication_request) -> str:
    if medication_request.requested_product_id:
        return medication_request.requested_product.name
    return (medication_request.medication or {}).get("display", "")


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_medication_request_duplicate(medication_request_id: int):
    try:
        medication_request = MedicationRequest.objects.select_related(
            "patient", "encounter__facility", "requested_product"
        ).get(id=medication_request_id)
    except MedicationRequest.DoesNotExist:
        return

    same = same_medication(medication_request)
    if same is None:
        return
    previous = (
        MedicationRequest.objects.filter(
            same, patient_id=medication_request.patient_id, status__in=OPEN
        )
        .exclude(id=medication_request.id)
        .order_by("-created_date")
        .first()
    )
    if previous is None:
        return

    context = {
        "patient_name": medication_request.patient.name,
        "medication_name": medication_name(medication_request),
        "previous_date": timezone.localtime(
            previous.authored_on or previous.created_date
        ).strftime("%d %b %Y"),
    }
    encounter = medication_request.encounter
    notify_users(
        recipients=order_alert_recipients(medication_request, previous),
        event_type=EventType.medication_request_duplicate.value,
        resource_type=ResourceType.medication_request.value,
        resource_id=medication_request.external_id,
        title=plugin_settings.MEDICATION_REQUEST_DUPLICATE_TITLE.format(**context),
        body=plugin_settings.MEDICATION_REQUEST_DUPLICATE_BODY.format(**context),
        facility_id=encounter.facility.external_id,
        payload={
            "patient_id": str(medication_request.patient.external_id),
            "encounter_id": str(encounter.external_id),
            "previous_id": str(previous.external_id),
        },
    )
