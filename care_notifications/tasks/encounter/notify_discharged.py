from care.emr.models.encounter import Encounter, EncounterOrganization
from celery import shared_task
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from care_notifications.common.sms import facility_context
from care_notifications.common.types import EventType, ResourceType
from care_notifications.recipients.encounter import encounter_org_members
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users, send_patient_sms

DISCHARGE_DISPOSITIONS = {
    "home": "Home",
    "alt_home": "Alternate home",
    "other_hcf": "Other health care facility",
    "hosp": "Hospice",
    "long": "Long term care",
    "aadvice": "Left against advice",
    "exp": "Expired",
    "psy": "Psychiatric hospital",
    "rehab": "Rehabilitation",
    "snf": "Skilled nursing facility",
    "oth": "Other",
}


def disposition_label(disposition: str | None) -> str:
    return DISCHARGE_DISPOSITIONS.get(disposition, disposition or "Not specified")


def discharge_time(encounter):
    end = parse_datetime((encounter.period or {}).get("end") or "")
    return timezone.localtime(end) if end else timezone.localtime(encounter.modified_date)


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_encounter_discharged(encounter_id: int):
    encounter = Encounter.objects.select_related("patient", "facility").filter(id=encounter_id).first()
    if not encounter or not EncounterOrganization.objects.filter(encounter=encounter).exists():
        return

    recipients = list(encounter_org_members(encounter).filter(is_active=True))
    if not recipients:
        return

    disposition = (encounter.hospitalization or {}).get("discharge_disposition")
    context = {
        "patient_name": encounter.patient.name,
        "discharge_disposition": disposition_label(disposition),
    }
    notify_users(
        recipients=recipients,
        event_type=EventType.encounter_discharged.value,
        resource_type=ResourceType.encounter.value,
        resource_id=encounter.external_id,
        title=plugin_settings.ENCOUNTER_DISCHARGED_TITLE.format(**context),
        body=plugin_settings.ENCOUNTER_DISCHARGED_BODY.format(**context),
        facility_id=encounter.facility.external_id,
        payload={"patient_id": str(encounter.patient.external_id), "discharge_disposition": disposition or ""},
    )


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_encounter_discharge_sms(encounter_id: int):
    encounter = Encounter.objects.select_related("patient", "facility").filter(id=encounter_id).first()
    if not encounter:
        return
    disposition = (encounter.hospitalization or {}).get("discharge_disposition")
    if disposition in plugin_settings.ENCOUNTER_DISCHARGE_SMS_SKIP_DISPOSITIONS:
        return
    send_patient_sms(
        resource=encounter,
        resource_type=ResourceType.encounter,
        event_type=EventType.encounter_discharged,
        phone_number=encounter.patient.phone_number,
        template=plugin_settings.ENCOUNTER_DISCHARGED_SMS_TEXT,
        context={
            "patient_name": encounter.patient.name,
            "discharge_time": discharge_time(encounter),
            "discharge_disposition": disposition_label(disposition),
            **facility_context(encounter.facility),
        },
    )
