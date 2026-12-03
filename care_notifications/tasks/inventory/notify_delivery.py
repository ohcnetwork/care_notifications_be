from care.emr.models.supply_delivery import SupplyDelivery
from care.emr.resources.inventory.supply_delivery.delivery_order import (
    SupplyDeliveryOrderStatusOptions,
)
from celery import shared_task

from care_notifications.common.quantity import format_quantity
from care_notifications.common.types import EventType, ResourceType
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users
from care_notifications.tasks.inventory.common import destination_recipients, order_payload

RETRY = {"autoretry_for": (Exception,), "retry_kwargs": {"max_retries": 3, "countdown": 60}}

CLOSED_ORDER = {
    SupplyDeliveryOrderStatusOptions.abandoned.value,
    SupplyDeliveryOrderStatusOptions.entered_in_error.value,
}


def product_name(delivery) -> str:
    if delivery.supplied_inventory_item_id:
        return delivery.supplied_inventory_item.product.product_knowledge.name
    if delivery.supplied_item_id:
        return delivery.supplied_item.product_knowledge.name
    return ""


def _notify_delivery(delivery, event_type: str, title_setting: str, body_setting: str):
    order = delivery.order
    context = {
        "product_name": product_name(delivery),
        "quantity": format_quantity(delivery.supplied_item_quantity),
        "order_name": order.name,
        "location_name": order.destination.name,
    }
    notify_users(
        recipients=destination_recipients(order),
        event_type=event_type,
        resource_type=ResourceType.delivery_order.value,
        resource_id=order.external_id,
        title=getattr(plugin_settings, title_setting).format(**context),
        body=getattr(plugin_settings, body_setting).format(**context),
        facility_id=order.destination.facility.external_id,
        payload={**order_payload(order), "supply_delivery_id": str(delivery.external_id)},
    )


def _get_delivery(delivery_id: int):
    return (
        SupplyDelivery.objects.select_related(
            "order__destination__facility",
            "supplied_inventory_item__product__product_knowledge",
            "supplied_item__product_knowledge",
        )
        .filter(id=delivery_id, order__isnull=False)
        .first()
    )


@shared_task(**RETRY)
def notify_supply_delivery_damaged(delivery_id: int):
    delivery = _get_delivery(delivery_id)
    if delivery is None:
        return
    _notify_delivery(
        delivery,
        EventType.supply_delivery_damaged.value,
        "STOCK_DAMAGED_TITLE",
        "STOCK_DAMAGED_BODY",
    )


@shared_task(**RETRY)
def notify_supply_delivery_abandoned(delivery_id: int):
    delivery = _get_delivery(delivery_id)
    # Abandoning an order also abandons its lines; only the order alerts then.
    if delivery is None or delivery.order.status in CLOSED_ORDER:
        return
    _notify_delivery(
        delivery,
        EventType.supply_delivery_abandoned.value,
        "STOCK_DELIVERY_ABANDONED_TITLE",
        "STOCK_DELIVERY_ABANDONED_BODY",
    )
