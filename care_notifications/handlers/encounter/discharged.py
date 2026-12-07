from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_encounter_discharged


def handle_discharged(encounter) -> None:
    if not plugin_settings.ENCOUNTER_NOTIFY_DISCHARGED:
        return
    if encounter.encounter_class not in plugin_settings.ENCOUNTER_DISCHARGE_CLASSES:
        return
    transaction.on_commit(lambda: notify_encounter_discharged.delay(encounter.id))
