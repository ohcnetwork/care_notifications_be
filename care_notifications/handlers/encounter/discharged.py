from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_encounter_discharge_sms, notify_encounter_discharged


def handle_discharged(encounter) -> None:
    if encounter.encounter_class not in plugin_settings.ENCOUNTER_DISCHARGE_CLASSES:
        return
    if plugin_settings.ENCOUNTER_NOTIFY_DISCHARGED:
        transaction.on_commit(lambda: notify_encounter_discharged.delay(encounter.id))
    if plugin_settings.ENCOUNTER_SMS_DISCHARGED:
        transaction.on_commit(lambda: notify_encounter_discharge_sms.delay(encounter.id))
