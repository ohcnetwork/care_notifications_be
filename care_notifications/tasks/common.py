import logging

from care.emr.models.scheduling.booking import TokenBooking
from care.utils.models.base import BaseModel

from care_notifications.channels.inapp import dispatch_inapp
from care_notifications.channels.sms import send_sms
from care_notifications.channels.webpush import dispatch_webpush
from care_notifications.common.types import EventType, ResourceType
from care_notifications.models.outbound_notification import OutboundNotification
from care_notifications.settings import plugin_settings

logger = logging.getLogger(__name__)


def get_booking(booking_id: int):
    try:
        return TokenBooking.objects.select_related(
            "patient",
            "token_slot__resource__facility",
            "token_slot__resource__user",
            "token_slot__resource__location",
            "token_slot__resource__healthcare_service",
        ).get(id=booking_id)
    except TokenBooking.DoesNotExist:
        return None


def send_patient_sms(
    *,
    resource: BaseModel,
    resource_type: ResourceType,
    event_type: EventType,
    phone_number: str | None,
    template: str,
    context: dict,
) -> bool:
    """Send one SMS per resource and event. OutboundNotification is the send log and the dedupe key."""
    if not phone_number:
        logger.info(
            "No phone number for %s %s, skipping %s SMS",
            resource_type.value,
            resource.external_id,
            event_type.value,
        )
        return False
    try:
        content = template.format(**context)
    except (KeyError, IndexError, ValueError, AttributeError):
        logger.exception("Invalid SMS template for %s", event_type.value)
        return False

    notif, created = OutboundNotification.objects.get_or_create(
        resource_type=resource_type.value,
        resource_id=resource.external_id,
        event_type=event_type.value,
    )
    if not created:
        return False
    try:
        send_sms([phone_number], content)
    except Exception:
        logger.exception(
            "SMS send failed for %s %s (%s)", resource_type.value, resource.external_id, event_type.value
        )
        notif.delete()
        raise
    return True


def notify_users(
    *,
    recipients,
    event_type: str,
    resource_type: str,
    resource_id,
    title: str,
    body: str = "",
    facility_id=None,
    payload: dict | None = None,
) -> None:
    recipients = list(recipients)
    dispatch_inapp(
        recipients=recipients,
        event_type=event_type,
        resource_type=resource_type,
        resource_id=resource_id,
        title=title,
        body=body,
        facility_id=facility_id,
        payload=payload,
    )
    if plugin_settings.WEBPUSH_NOTIFICATIONS_ENABLED:
        dispatch_webpush(
            recipients=recipients,
            title=title,
            body=body,
            payload={
                # Browsers replace a notification that has the same tag. Low stock and
                # near expiry share a resource, so the tag must include the event.
                "external_id": f"{event_type}:{resource_id}",
                "event_type": event_type,
                "resource_type": resource_type,
                "resource_id": str(resource_id),
                "facility_id": str(facility_id) if facility_id else None,
                "payload": payload or {},
            },
        )
