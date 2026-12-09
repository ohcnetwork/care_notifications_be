from care.emr.models.account import Account
from care.emr.models.encounter import Encounter
from celery import shared_task

from care_notifications.common.sms import facility_context
from care_notifications.common.types import EventType, ResourceType
from care_notifications.settings import plugin_settings
from care_notifications.tasks.common import send_patient_sms


def account_encounter(account):
    """The account's primary encounter, else the patient's latest encounter at the account's facility."""
    if account.primary_encounter_id:
        return account.primary_encounter
    return (
        Encounter.objects.filter(patient_id=account.patient_id, facility_id=account.facility_id)
        .order_by("-created_date")
        .first()
    )


@shared_task(autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 60})
def notify_account_billing(account_id: int):
    account = (
        Account.objects.select_related("patient", "facility", "primary_encounter").filter(id=account_id).first()
    )
    if not account:
        return

    classes = plugin_settings.ACCOUNT_BILLING_SMS_ENCOUNTER_CLASSES
    if classes:
        encounter = account_encounter(account)
        if not encounter or encounter.encounter_class not in classes:
            return

    send_patient_sms(
        resource=account,
        resource_type=ResourceType.account,
        event_type=EventType.account_billing,
        phone_number=account.patient.phone_number,
        template=plugin_settings.ACCOUNT_BILLING_SMS_TEXT,
        context={
            "patient_name": account.patient.name,
            "account_name": account.name,
            "balance": f"{account.total_balance:.2f}",
            **facility_context(account.facility),
        },
    )
