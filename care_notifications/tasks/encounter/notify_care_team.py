from care.emr.models.encounter import Encounter
from care.users.models import User
from celery import shared_task

from care_notifications.common.types import EventType, ResourceType
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users


def load_encounter(encounter_id: int):
    return (
        Encounter.objects.select_related("patient", "facility").filter(id=encounter_id).first()
    )


def role_names(encounter) -> dict[int, str]:
    members = encounter.care_team if isinstance(encounter.care_team, list) else []
    return {
        int(member.get("user_id", -1)): (member.get("role") or {}).get("display") or "a member"
        for member in members
    }


def notify_member(encounter, user, event_type, title, body):
    notify_users(
        recipients=[user],
        event_type=event_type,
        resource_type=ResourceType.encounter.value,
        resource_id=encounter.external_id,
        title=title,
        body=body,
        facility_id=encounter.facility.external_id,
        payload={"patient_id": str(encounter.patient.external_id)},
    )


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_encounter_care_team_added(encounter_id: int, user_ids: list[int]):
    encounter = load_encounter(encounter_id)
    if not encounter:
        return

    current = encounter.care_team_users or []
    roles = role_names(encounter)
    primary_id = current[0] if current else None
    for user in User.objects.filter(id__in=[uid for uid in user_ids if uid in current], is_active=True):
        context = {"patient_name": encounter.patient.name, "role_name": roles.get(user.id, "a member")}
        body = (
            plugin_settings.ENCOUNTER_CARE_TEAM_ADDED_PRIMARY_BODY
            if user.id == primary_id
            else plugin_settings.ENCOUNTER_CARE_TEAM_ADDED_BODY
        )
        notify_member(
            encounter,
            user,
            EventType.encounter_care_team_added.value,
            plugin_settings.ENCOUNTER_CARE_TEAM_ADDED_TITLE.format(**context),
            body.format(**context),
        )


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_encounter_primary_changed(encounter_id: int, user_id: int):
    encounter = load_encounter(encounter_id)
    if not encounter or not encounter.care_team_users or encounter.care_team_users[0] != user_id:
        return

    user = User.objects.filter(id=user_id, is_active=True).first()
    if not user:
        return
    context = {"patient_name": encounter.patient.name, "role_name": role_names(encounter).get(user_id, "a member")}
    notify_member(
        encounter,
        user,
        EventType.encounter_primary_changed.value,
        plugin_settings.ENCOUNTER_PRIMARY_CHANGED_TITLE.format(**context),
        plugin_settings.ENCOUNTER_PRIMARY_CHANGED_BODY.format(**context),
    )
