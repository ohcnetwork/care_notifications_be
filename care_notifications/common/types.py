from enum import Enum


class ResourceType(str, Enum):
    booking = "booking"
    diagnostic_report = "diagnostic_report"
    service_request = "service_request"
    encounter = "encounter"
    medication_stock = "medication_stock"
    delivery_order = "delivery_order"
    referral = "referral"
    medication_request = "medication_request"
    account = "account"
    detected_issue = "detected_issue"


class EventType(str, Enum):
    booking_confirmation = "booking_confirmation"
    booking_reminder = "booking_reminder"
    booking_cancellation = "booking_cancellation"
    booking_reschedule = "booking_reschedule"
    diagnostic_report_ready = "diagnostic_report_ready"
    service_request_raised = "service_request_raised"
    encounter_ip_created = "encounter_ip_created"
    encounter_bed_transferred = "encounter_bed_transferred"
    encounter_tag_added = "encounter_tag_added"
    encounter_care_team_added = "encounter_care_team_added"
    encounter_primary_changed = "encounter_primary_changed"
    encounter_discharged = "encounter_discharged"
    medication_stock_near_expiry = "medication_stock_near_expiry"
    medication_stock_low = "medication_stock_low"
    supply_delivery_damaged = "supply_delivery_damaged"
    supply_delivery_abandoned = "supply_delivery_abandoned"
    delivery_order_abandoned = "delivery_order_abandoned"
    referral_raised = "referral_raised"
    service_request_duplicate = "service_request_duplicate"
    service_request_repeat = "service_request_repeat"
    service_request_result_abnormal = "service_request_result_abnormal"
    medication_request_duplicate = "medication_request_duplicate"
    medication_request_high_risk = "medication_request_high_risk"
    account_billing = "account_billing"
    detected_issue_added = "detected_issue_added"

