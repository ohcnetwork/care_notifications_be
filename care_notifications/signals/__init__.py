# Importing the receiver module connects the signal handlers at app ready().
from care_notifications.signals import (  # noqa: F401
    account,
    booking,
    diagnostic_report,
    encounter,
    location_encounter,
    medication_request,
    referral,
    service_request,
    supply_delivery,
)
