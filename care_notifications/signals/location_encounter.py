from care.emr.models.location import FacilityLocationEncounter
from care.emr.resources.location.spec import LocationEncounterAvailabilityStatusChoices
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from care_notifications.common.beds import occupied_beds
from care_notifications.handlers.encounter.bed_transferred import handle_bed_transferred
from care_notifications.settings import plugin_settings


@receiver(pre_save, sender=FacilityLocationEncounter)
def capture_status(sender, instance: FacilityLocationEncounter, **kwargs):
    if not plugin_settings.ENCOUNTER_NOTIFICATIONS_ENABLED:
        return

    if not instance.pk:
        instance._previous_status = None
        return
    try:
        instance._previous_status = sender.objects.only("status").get(pk=instance.pk).status
    except sender.DoesNotExist:
        instance._previous_status = None


@receiver(post_save, sender=FacilityLocationEncounter)
def handle_notification(sender, instance: FacilityLocationEncounter, created: bool, **kwargs):
    if not plugin_settings.ENCOUNTER_NOTIFICATIONS_ENABLED:
        return

    active = LocationEncounterAvailabilityStatusChoices.active.value
    if instance.status != active or getattr(instance, "_previous_status", None) == active:
        return

    if occupied_beds(instance.encounter_id).exclude(pk=instance.pk).exists():
        handle_bed_transferred(instance)
