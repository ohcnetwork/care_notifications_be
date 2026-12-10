import logging

from care.emr.resources.detected_issue.constants import DetectedIssueCategoryOptions
from django.db import transaction

from care_notifications.settings import plugin_settings
from care_notifications.tasks import notify_detected_issue_added

logger = logging.getLogger(__name__)

CATEGORIES = {category.value for category in DetectedIssueCategoryOptions}


def watched_categories() -> set[str]:
    """Categories from DETECTED_ISSUE_NOTIFY_CATEGORIES, or every CARE category when it is empty."""
    configured = {code.strip().upper() for code in plugin_settings.DETECTED_ISSUE_NOTIFY_CATEGORIES if code.strip()}
    if not configured:
        return CATEGORIES
    unknown = configured - CATEGORIES
    if unknown:
        logger.warning("Ignoring unknown DETECTED_ISSUE_NOTIFY_CATEGORIES: %s", ", ".join(sorted(unknown)))
    return configured & CATEGORIES


def handle_added(detected_issue) -> None:
    if detected_issue.category not in watched_categories():
        return
    transaction.on_commit(lambda: notify_detected_issue_added.delay(detected_issue.id))
