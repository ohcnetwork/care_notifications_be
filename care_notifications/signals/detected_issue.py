from care.emr.models.detected_issue import DetectedIssue
from care.emr.resources.detected_issue.constants import DetectedIssueStatusOptions
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from care_notifications.handlers.detected_issue.added import handle_added
from care_notifications.settings import plugin_settings


@receiver(pre_save, sender=DetectedIssue)
def capture_status(sender, instance: DetectedIssue, **kwargs):
    if not plugin_settings.DETECTED_ISSUE_NOTIFY_ADDED:
        return
    instance._previous_status = (
        sender.objects.filter(pk=instance.pk).values_list("status", flat=True).first() if instance.pk else None
    )


@receiver(post_save, sender=DetectedIssue)
def handle_notification(sender, instance: DetectedIssue, created: bool, **kwargs):
    if not plugin_settings.DETECTED_ISSUE_NOTIFY_ADDED:
        return
    active = DetectedIssueStatusOptions.active.value
    if instance.status == active and getattr(instance, "_previous_status", None) != active:
        handle_added(instance)
