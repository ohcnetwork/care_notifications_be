from decimal import Decimal

from care_notifications.recipients.location import location_org_members


def destination_recipients(order):
    return location_org_members(order.destination)


def order_payload(order) -> dict:
    return {
        "location_id": str(order.destination.external_id),
        "order_kind": "internal" if order.origin_id else "external",
    }


def format_quantity(value) -> str:
    return format(Decimal(value or 0).normalize(), "f")
