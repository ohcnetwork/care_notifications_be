from celery import shared_task

from care_notifications.common.types import EventType
from care_notifications.tasks.booking.sms import send_booking_sms
from care_notifications.tasks.common import get_booking


@shared_task
def send_reminder(booking_id: int):
    booking = get_booking(booking_id)
    if booking is None:
        return
    if booking.status != "booked":
        return
    send_booking_sms(booking, EventType.booking_reminder)
