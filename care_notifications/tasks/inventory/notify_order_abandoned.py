from care.emr.models.supply_delivery import DeliveryOrder
from celery import shared_task

from care_notifications.common.types import EventType, ResourceType
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users
from care_notifications.tasks.inventory.common import destination_recipients, order_payload


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_delivery_order_abandoned(order_id: int):
    try:
        order = DeliveryOrder.objects.select_related("destination__facility").get(id=order_id)
    except DeliveryOrder.DoesNotExist:
        return

    context = {"order_name": order.name, "location_name": order.destination.name}
    notify_users(
        recipients=destination_recipients(order),
        event_type=EventType.delivery_order_abandoned.value,
        resource_type=ResourceType.delivery_order.value,
        resource_id=order.external_id,
        title=plugin_settings.STOCK_ORDER_ABANDONED_TITLE.format(**context),
        body=plugin_settings.STOCK_ORDER_ABANDONED_BODY.format(**context),
        facility_id=order.destination.facility.external_id,
        payload=order_payload(order),
    )
