from care.emr.models.account import Account
from care.emr.resources.account.spec import AccountBillingStatusOptions
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from care_notifications.handlers.account.billing import handle_billing
from care_notifications.settings import plugin_settings


@receiver(pre_save, sender=Account)
def capture_billing_status(sender, instance: Account, **kwargs):
    if not plugin_settings.ACCOUNT_SMS_BILLING:
        return
    instance._previous_billing_status = (
        sender.objects.filter(pk=instance.pk).values_list("billing_status", flat=True).first()
        if instance.pk
        else None
    )


@receiver(post_save, sender=Account)
def handle_notification(sender, instance: Account, created: bool, **kwargs):
    if not plugin_settings.ACCOUNT_SMS_BILLING:
        return
    billing = AccountBillingStatusOptions.billing.value
    if instance.billing_status == billing and getattr(instance, "_previous_billing_status", None) != billing:
        handle_billing(instance)
