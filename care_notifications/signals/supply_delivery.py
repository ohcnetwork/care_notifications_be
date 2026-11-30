from care.emr.models.supply_delivery import DeliveryOrder, SupplyDelivery
from care.emr.resources.inventory.supply_delivery.delivery_order import (
    SupplyDeliveryOrderStatusOptions,
)
from care.emr.resources.inventory.supply_delivery.spec import (
    SupplyDeliveryConditionOptions,
    SupplyDeliveryStatusOptions,
)
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from care_notifications.handlers.inventory.damaged import handle_damaged
from care_notifications.handlers.inventory.delivery_abandoned import handle_delivery_abandoned
from care_notifications.handlers.inventory.order_abandoned import handle_order_abandoned
from care_notifications.settings import plugin_settings


@receiver(pre_save, sender=SupplyDelivery)
def capture_delivery_state(sender, instance: SupplyDelivery, **kwargs):
    if not plugin_settings.STOCK_NOTIFICATIONS_ENABLED:
        return

    instance._previous_status = None
    instance._previous_condition = None
    if not instance.pk:
        return
    previous = (
        sender.objects.filter(pk=instance.pk)
        .values("status", "supplied_item_condition")
        .first()
    )
    if previous:
        instance._previous_status = previous["status"]
        instance._previous_condition = previous["supplied_item_condition"]


@receiver(post_save, sender=SupplyDelivery)
def handle_delivery_notification(sender, instance: SupplyDelivery, created: bool, **kwargs):
    if not plugin_settings.STOCK_NOTIFICATIONS_ENABLED:
        return

    damaged = SupplyDeliveryConditionOptions.damaged.value
    if (
        instance.supplied_item_condition == damaged
        and getattr(instance, "_previous_condition", None) != damaged
    ):
        handle_damaged(instance)

    abandoned = SupplyDeliveryStatusOptions.abandoned.value
    old_status = getattr(instance, "_previous_status", None)
    if not created and instance.status == abandoned and old_status != abandoned:
        handle_delivery_abandoned(instance)


@receiver(pre_save, sender=DeliveryOrder)
def capture_order_status(sender, instance: DeliveryOrder, **kwargs):
    if not plugin_settings.STOCK_NOTIFICATIONS_ENABLED:
        return

    if not instance.pk:
        instance._previous_status = None
        return
    try:
        instance._previous_status = sender.objects.only("status").get(pk=instance.pk).status
    except sender.DoesNotExist:
        instance._previous_status = None


@receiver(post_save, sender=DeliveryOrder)
def handle_order_notification(sender, instance: DeliveryOrder, created: bool, **kwargs):
    if not plugin_settings.STOCK_NOTIFICATIONS_ENABLED:
        return

    abandoned = SupplyDeliveryOrderStatusOptions.abandoned.value
    old_status = getattr(instance, "_previous_status", None)
    if not created and instance.status == abandoned and old_status != abandoned:
        handle_order_abandoned(instance)
