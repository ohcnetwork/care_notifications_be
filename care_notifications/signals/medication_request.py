from care.emr.models.medication_request import MedicationRequest
from care.emr.resources.medication.request.spec import MedicationRequestStatus
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from care_notifications.handlers.medication_request.duplicate import handle_duplicate
from care_notifications.handlers.medication_request.high_risk import handle_high_risk
from care_notifications.settings import plugin_settings


@receiver(pre_save, sender=MedicationRequest)
def capture_status(sender, instance: MedicationRequest, **kwargs):
    if not plugin_settings.MEDICATION_REQUEST_NOTIFICATIONS_ENABLED:
        return

    if not instance.pk:
        instance._previous_status = None
        return
    try:
        instance._previous_status = sender.objects.only("status").get(pk=instance.pk).status
    except sender.DoesNotExist:
        instance._previous_status = None


@receiver(post_save, sender=MedicationRequest)
def handle_notification(sender, instance: MedicationRequest, created: bool, **kwargs):
    if not plugin_settings.MEDICATION_REQUEST_NOTIFICATIONS_ENABLED:
        return

    active = MedicationRequestStatus.active.value
    if instance.status != active or getattr(instance, "_previous_status", None) == active:
        return

    handle_duplicate(instance)
    handle_high_risk(instance)
