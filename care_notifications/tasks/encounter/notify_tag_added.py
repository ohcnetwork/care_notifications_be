from care.emr.models.encounter import Encounter
from care.emr.models.tag_config import TagConfig
from care.emr.resources.tag.config_spec import TagResource
from celery import shared_task

from care_notifications.common.types import EventType, ResourceType
from care_notifications.recipients.encounter import care_team_members, encounter_org_members
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users


def normalise(name: str) -> str:
    return " ".join((name or "").split()).casefold()


def watched_tags(tag_ids):
    """Encounter tags whose own name, or a parent's name, is in ENCOUNTER_TAG_NOTIFY_NAMES."""
    names = {normalise(name) for name in plugin_settings.ENCOUNTER_TAG_NOTIFY_NAMES}
    tags = list(TagConfig.objects.filter(id__in=tag_ids, resource=TagResource.encounter.value))
    parent_ids = {pid for tag in tags for pid in (tag.parent_cache or [])}
    parent_names = dict(TagConfig.objects.filter(id__in=parent_ids).values_list("id", "display"))
    return [
        tag
        for tag in tags
        if normalise(tag.display) in names
        or any(normalise(parent_names.get(pid, "")) in names for pid in tag.parent_cache or [])
    ]


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_encounter_tags_added(encounter_id: int, tag_ids: list[int]):
    try:
        encounter = Encounter.objects.select_related("patient", "facility", "current_location").get(
            id=encounter_id
        )
    except Encounter.DoesNotExist:
        return

    tags = watched_tags(tag_ids)
    if not tags:
        return

    recipients = list(care_team_members(encounter))
    if not recipients:
        recipients = list(encounter_org_members(encounter))
    if not recipients:
        return

    for tag in tags:
        context = {
            "patient_name": encounter.patient.name,
            "tag_name": tag.display.strip(),
            "location_name": encounter.current_location.name if encounter.current_location else "",
        }
        notify_users(
            recipients=recipients,
            event_type=EventType.encounter_tag_added.value,
            resource_type=ResourceType.encounter.value,
            resource_id=encounter.external_id,
            title=plugin_settings.ENCOUNTER_TAG_ADDED_TITLE.format(**context),
            body=plugin_settings.ENCOUNTER_TAG_ADDED_BODY.format(**context),
            facility_id=encounter.facility.external_id,
            payload={"patient_id": str(encounter.patient.external_id), "tag_id": str(tag.external_id)},
        )
