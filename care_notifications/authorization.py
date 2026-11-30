from care.emr.models.organization import FacilityOrganizationUser
from care.security.authorization import AuthorizationController
from care.security.authorization.base import AuthorizationHandler

from care_notifications.permissions import NotificationPermissions


class NotificationAccess(AuthorizationHandler):
    def get_notification_admin_facilities(self, user):
        """External ids of facilities whose notifications ``user`` may oversee; None means all."""
        if user.is_superuser:
            return None
        roles = self.get_role_from_permissions(
            [NotificationPermissions.can_list_all_notifications.name]
        )
        return set(
            FacilityOrganizationUser.objects.filter(user=user, role_id__in=roles).values_list(
                "organization__facility__external_id", flat=True
            )
        )


AuthorizationController.register_override_controller(NotificationAccess)
