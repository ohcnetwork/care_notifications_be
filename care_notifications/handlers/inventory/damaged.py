from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_supply_delivery_damaged


def handle_damaged(delivery) -> None:
    if not plugin_settings.STOCK_NOTIFY_DAMAGED:
        return
    if delivery.order_id is None:
        return
    transaction.on_commit(lambda: notify_supply_delivery_damaged.delay(delivery.id))
