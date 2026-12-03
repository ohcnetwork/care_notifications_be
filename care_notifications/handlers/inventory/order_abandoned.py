from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_delivery_order_abandoned


def handle_order_abandoned(order) -> None:
    if not plugin_settings.STOCK_NOTIFY_ABANDONED:
        return
    transaction.on_commit(lambda: notify_delivery_order_abandoned.delay(order.id))
