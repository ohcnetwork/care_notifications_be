from django.utils import timezone

from care_notifications.common.sms import facility_context, resource_name
from care_notifications.common.types import EventType, ResourceType
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import send_patient_sms

TEXT_SETTING = {
    EventType.booking_confirmation: "BOOKING_CONFIRMATION_SMS_TEXT",
    EventType.booking_reminder: "BOOKING_REMINDER_SMS_TEXT",
    EventType.booking_cancellation: "BOOKING_CANCEL_SMS_TEXT",
    EventType.booking_reschedule: "BOOKING_RESCHEDULED_SMS_TEXT",
}


def booking_sms_context(booking) -> dict:
    resource = booking.token_slot.resource
    return {
        "patient_name": booking.patient.name,
        "slot_start": timezone.localtime(booking.token_slot.start_datetime),
        "resource_name": resource_name(resource),
        **facility_context(resource.facility),
    }


def send_booking_sms(booking, event_type: EventType) -> bool:
    return send_patient_sms(
        resource=booking,
        resource_type=ResourceType.booking,
        event_type=event_type,
        phone_number=booking.patient.phone_number,
        template=getattr(plugin_settings, TEXT_SETTING[event_type]),
        context=booking_sms_context(booking),
    )
