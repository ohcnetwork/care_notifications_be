from datetime import timedelta

from care.emr.models.service_request import ServiceRequest
from care.emr.resources.service_request.spec import ServiceRequestStatusChoices
from celery import shared_task
from django.db.models import Q
from django.utils import timezone

from care_notifications.common.types import EventType, ResourceType
from care_notifications.recipients.order import order_alert_recipients
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users

OPEN = [ServiceRequestStatusChoices.active.value, ServiceRequestStatusChoices.on_hold.value]


def same_service(service_request) -> Q | None:
    if service_request.activity_definition_id:
        return Q(activity_definition_id=service_request.activity_definition_id)
    code = service_request.code or {}
    if code.get("code"):
        return Q(code__code=code["code"], code__system=code.get("system"))
    return None


def find_previous(service_request):
    same = same_service(service_request)
    if same is None:
        return None, None
    earlier = (
        ServiceRequest.objects.filter(same, patient_id=service_request.patient_id)
        .exclude(id=service_request.id)
        .order_by("-created_date")
    )
    if plugin_settings.SERVICE_REQUEST_NOTIFY_DUPLICATE:
        previous = earlier.filter(status__in=OPEN).first()
        if previous:
            return previous, EventType.service_request_duplicate
    if plugin_settings.SERVICE_REQUEST_NOTIFY_REPEAT:
        window = timedelta(days=int(plugin_settings.SERVICE_REQUEST_REPEAT_WINDOW_DAYS))
        previous = earlier.filter(
            status=ServiceRequestStatusChoices.completed.value,
            created_date__gte=timezone.now() - window,
        ).first()
        if previous:
            return previous, EventType.service_request_repeat
    return None, None


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_service_request_duplicate(service_request_id: int):
    try:
        service_request = ServiceRequest.objects.select_related(
            "patient", "facility", "encounter"
        ).get(id=service_request_id)
    except ServiceRequest.DoesNotExist:
        return

    previous, event_type = find_previous(service_request)
    if previous is None:
        return

    prefix = (
        "SERVICE_REQUEST_DUPLICATE"
        if event_type is EventType.service_request_duplicate
        else "SERVICE_REQUEST_REPEAT"
    )
    context = {
        "patient_name": service_request.patient.name,
        "service_request_title": service_request.title,
        "previous_date": timezone.localtime(previous.created_date).strftime("%d %b %Y"),
    }
    notify_users(
        recipients=order_alert_recipients(service_request, previous),
        event_type=event_type.value,
        resource_type=ResourceType.service_request.value,
        resource_id=service_request.external_id,
        title=getattr(plugin_settings, f"{prefix}_TITLE").format(**context),
        body=getattr(plugin_settings, f"{prefix}_BODY").format(**context),
        facility_id=service_request.facility.external_id,
        payload={
            "patient_id": str(service_request.patient.external_id),
            "previous_id": str(previous.external_id),
        },
    )
