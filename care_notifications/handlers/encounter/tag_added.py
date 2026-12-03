from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_encounter_tags_added


def handle_tags_added(encounter, tag_ids: list[int]) -> None:
    if not plugin_settings.ENCOUNTER_NOTIFY_TAG_ADDED or not plugin_settings.ENCOUNTER_TAG_NOTIFY_NAMES:
        return
    transaction.on_commit(lambda: notify_encounter_tags_added.delay(encounter.id, tag_ids))
