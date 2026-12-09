from care.emr.models.medication_request import MedicationRequest
from care.emr.models.resource_category import ResourceCategory
from care.emr.resources.tag.config_spec import TagResource
from care.users.models import User
from celery import shared_task

from care_notifications.common.tags import matching_tags, normalise
from care_notifications.common.types import EventType, ResourceType
from care_notifications.models.in_app_notification import InAppNotification
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import notify_users

UUID_LENGTH = 36


def bare_slug(slug: str) -> str:
    """Drop CARE's scope prefix: f-<facility uuid>-<slug> or i-<slug>."""
    if slug.startswith("f-") and len(slug) > UUID_LENGTH + 3:
        return slug[UUID_LENGTH + 3 :]
    if slug.startswith("i-"):
        return slug[2:]
    return slug


def high_risk_reason(product) -> str | None:
    slugs = {normalise(slug) for slug in plugin_settings.MEDICATION_REQUEST_HIGH_RISK_CATEGORY_SLUGS}
    if product.category_id and slugs:
        category = product.category
        ids = [category.id, *(category.parent_cache or [])]
        for title, slug in ResourceCategory.objects.filter(id__in=ids).values_list("title", "slug"):
            if normalise(bare_slug(slug)) in slugs:
                return f"Category: {category.title}"

    if product.tags and plugin_settings.MEDICATION_REQUEST_HIGH_RISK_TAGS:
        tags = matching_tags(
            product.tags, TagResource.product_knowledge.value, plugin_settings.MEDICATION_REQUEST_HIGH_RISK_TAGS
        )
        if tags:
            return f"Tag: {tags[0].display.strip()}"
    return None


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_medication_request_high_risk(medication_request_id: int):
    medication_request = (
        MedicationRequest.objects.select_related(
            "patient", "encounter__facility", "requested_product__category", "requester", "created_by"
        )
        .filter(id=medication_request_id)
        .first()
    )
    if not medication_request or not medication_request.requested_product:
        return

    event_type = EventType.medication_request_high_risk.value
    if InAppNotification.objects.filter(
        event_type=event_type, resource_id=medication_request.external_id
    ).exists():
        return

    encounter = medication_request.encounter
    team = encounter.care_team_users or []
    prescriber = medication_request.requester or medication_request.created_by
    if not team or (prescriber and prescriber.id == team[0]):
        return

    reason = high_risk_reason(medication_request.requested_product)
    if not reason:
        return

    recipients = User.objects.filter(id__in=team, is_active=True)
    if prescriber:
        recipients = recipients.exclude(id=prescriber.id)

    context = {
        "medication_name": medication_request.requested_product.name,
        "patient_name": medication_request.patient.name,
        "prescriber_name": (prescriber.get_full_name() or prescriber.username) if prescriber else "Unknown",
        "reason": reason,
    }
    notify_users(
        recipients=recipients,
        event_type=event_type,
        resource_type=ResourceType.medication_request.value,
        resource_id=medication_request.external_id,
        title=plugin_settings.MEDICATION_REQUEST_HIGH_RISK_TITLE.format(**context),
        body=plugin_settings.MEDICATION_REQUEST_HIGH_RISK_BODY.format(**context),
        facility_id=encounter.facility.external_id,
        payload={
            "patient_id": str(medication_request.patient.external_id),
            "encounter_id": str(encounter.external_id),
            "product_knowledge_id": str(medication_request.requested_product.external_id),
        },
    )
