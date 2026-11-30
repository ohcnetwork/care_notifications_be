from care.emr.models.referral import Referral
from django.db.models.signals import post_save
from django.dispatch import receiver

from care_notifications.handlers.referral.raised import handle_raised
from care_notifications.settings import plugin_settings


@receiver(post_save, sender=Referral)
def handle_notification(sender, instance: Referral, created: bool, **kwargs):
    if not plugin_settings.REFERRAL_NOTIFICATIONS_ENABLED:
        return
    if created:
        handle_raised(instance)
