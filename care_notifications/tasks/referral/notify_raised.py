from care.emr.models.referral import Referral
from celery import shared_task

from care_notifications.common.types import EventType, ResourceType
from care_notifications.recipients.referral import referral_assignees, referral_facility
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_referral_raised(referral_id: int):
    try:
        referral = Referral.objects.select_related(
            "patient",
            "encounter__facility",
            "availability__facility",
            "availability__internal_organization__facility",
        ).get(id=referral_id)
    except Referral.DoesNotExist:
        return

    recipients = list(referral_assignees(referral))
    if not recipients:
        return

    context = {
        "patient_name": referral.patient.name,
        "referral_title": referral.title,
        "referral_to": referral.availability.name,
    }
    facility = referral_facility(referral)
    notify_users(
        recipients=recipients,
        event_type=EventType.referral_raised.value,
        resource_type=ResourceType.referral.value,
        resource_id=referral.external_id,
        title=plugin_settings.REFERRAL_RAISED_TITLE.format(**context),
        body=plugin_settings.REFERRAL_RAISED_BODY.format(**context),
        facility_id=facility.external_id if facility else None,
        payload={"patient_id": str(referral.patient.external_id)},
    )
