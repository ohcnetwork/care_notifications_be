from care.users.models import User


def order_alert_recipients(order, previous):
    """Requesters of both orders; the encounter's care team if neither has one."""
    ids = {order.requester_id, previous.requester_id} - {None}
    if not ids and order.encounter_id:
        ids = set(order.encounter.care_team_users or [])
    if not ids:
        return User.objects.none()
    return User.objects.filter(id__in=ids, is_active=True)
