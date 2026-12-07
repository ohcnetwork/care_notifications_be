from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_encounter_care_team_added, notify_encounter_primary_changed


def handle_care_team_changed(encounter, added_user_ids: list[int], new_primary_id: int | None) -> None:
    if plugin_settings.ENCOUNTER_NOTIFY_CARE_TEAM_ADDED and added_user_ids:
        transaction.on_commit(lambda: notify_encounter_care_team_added.delay(encounter.id, added_user_ids))
    if (
        plugin_settings.ENCOUNTER_NOTIFY_PRIMARY_CHANGED
        and new_primary_id
        and new_primary_id not in added_user_ids
    ):
        transaction.on_commit(lambda: notify_encounter_primary_changed.delay(encounter.id, new_primary_id))
