import enum

from care.security.permissions.constants import Permission, PermissionContext
from care.security.roles.role import ADMIN_ROLE, ADMINISTRATOR, FACILITY_ADMIN_ROLE


class NotificationPermissions(enum.Enum):
    can_list_all_notifications = Permission(
        "Can list all notifications",
        "View other users' in-app notifications and SMS logs in facilities where this role is held.",
        PermissionContext.GENERIC,
        [ADMINISTRATOR, ADMIN_ROLE, FACILITY_ADMIN_ROLE],
    )
