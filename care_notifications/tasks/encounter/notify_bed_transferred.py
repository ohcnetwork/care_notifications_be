from care.emr.models.location import FacilityLocationEncounter
from care.users.models import User
from celery import shared_task

from care_notifications.common.beds import occupied_beds
from care_notifications.common.types import EventType, ResourceType
from care_notifications.recipients.encounter import care_team_and_encounter_orgs
from care_notifications.recipients.location import location_org_members
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_encounter_bed_transferred(location_encounter_id: int):
    try:
        bed = FacilityLocationEncounter.objects.select_related(
            "location", "encounter__patient", "encounter__facility"
        ).get(id=location_encounter_id)
    except FacilityLocationEncounter.DoesNotExist:
        return

    encounter = bed.encounter
    previous = (
        occupied_beds(encounter.id)
        .exclude(pk=bed.pk)
        .select_related("location")
        .order_by("-start_datetime")
        .first()
    )
    user_ids = set(care_team_and_encounter_orgs(encounter).values_list("id", flat=True))
    user_ids |= set(location_org_members(bed.location).values_list("id", flat=True))

    context = {
        "patient_name": encounter.patient.name,
        "location_name": bed.location.name,
        "previous_location_name": previous.location.name if previous else "",
    }
    notify_users(
        recipients=User.objects.filter(id__in=user_ids, is_active=True),
        event_type=EventType.encounter_bed_transferred.value,
        resource_type=ResourceType.encounter.value,
        resource_id=encounter.external_id,
        title=plugin_settings.ENCOUNTER_BED_TRANSFERRED_TITLE.format(**context),
        body=plugin_settings.ENCOUNTER_BED_TRANSFERRED_BODY.format(**context),
        facility_id=encounter.facility.external_id,
        payload={
            "patient_id": str(encounter.patient.external_id),
            "location_id": str(bed.location.external_id),
        },
    )
