from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_encounter_bed_transferred


def handle_bed_transferred(location_encounter) -> None:
    if not plugin_settings.ENCOUNTER_NOTIFY_BED_TRANSFERRED:
        return
    transaction.on_commit(lambda: notify_encounter_bed_transferred.delay(location_encounter.id))
