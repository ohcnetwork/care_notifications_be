from typing import Any

import environ
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.signals import setting_changed
from django.dispatch import receiver
from rest_framework.settings import perform_import

from care_notifications.apps import PLUGIN_NAME

env = environ.Env()


class PluginSettings:
    def __init__(
        self,
        plugin_name: str = None,
        defaults: dict | None = None,
        import_strings: set | None = None,
        required_settings: set | None = None,
    ) -> None:
        if not plugin_name:
            raise ValueError("Plugin name must be provided")
        self.plugin_name = plugin_name
        self.defaults = defaults or {}
        self.import_strings = import_strings or set()
        self.required_settings = required_settings or set()
        self._cached_attrs = set()
        self.validate()

    def __getattr__(self, attr) -> Any:
        if attr not in self.defaults:
            raise AttributeError(f"Invalid setting: '{attr}'")

        val = self.defaults[attr]
        try:
            val = self.user_settings[attr]
        except KeyError:
            try:
                val = env(attr, cast=type(val))
            except environ.ImproperlyConfigured:
                pass

        if attr in self.import_strings:
            val = perform_import(val, attr)

        self._cached_attrs.add(attr)
        setattr(self, attr, val)
        return val

    @property
    def user_settings(self) -> dict:
        if not hasattr(self, "_user_settings"):
            self._user_settings = getattr(settings, "PLUGIN_CONFIGS", {}).get(self.plugin_name, {})
        return self._user_settings

    def validate(self) -> None:
        for setting in self.required_settings:
            if not getattr(self, setting):
                raise ImproperlyConfigured(
                    f'The "{setting}" setting is required. '
                    f'Please set the "{setting}" in the environment or the {PLUGIN_NAME} plugin config.'
                )

        if self.WEBPUSH_NOTIFICATIONS_ENABLED:
            missing = [
                name
                for name in (
                    "WEBPUSH_VAPID_PUBLIC_KEY",
                    "WEBPUSH_VAPID_PRIVATE_KEY",
                    "WEBPUSH_VAPID_ADMIN_EMAIL",
                )
                if not getattr(self, name)
            ]
            if missing:
                raise ImproperlyConfigured(
                    f"WEBPUSH_NOTIFICATIONS_ENABLED is True but required settings are missing: "
                    f"{', '.join(missing)}. Set them via environment or the {PLUGIN_NAME} plugin config, "
                    f"or set WEBPUSH_NOTIFICATIONS_ENABLED=False to disable web push."
                )

    def reload(self) -> None:
        for attr in self._cached_attrs:
            delattr(self, attr)
        self._cached_attrs.clear()
        if hasattr(self, "_user_settings"):
            delattr(self, "_user_settings")


DEFAULTS = {
    "TOKEN_BOOKING_NOTIFICATIONS_ENABLED": True,
    "BOOKING_REMINDER_LEAD_MINUTES": 60,
    "BOOKING_REMINDER_SWEEP_MINUTES": 1,
    "BOOKING_NOTIFY_CONFIRMATION": True,
    "BOOKING_NOTIFY_CONFIRMATION_USERS": True,
    "BOOKING_NOTIFY_REMINDER": True,
    "BOOKING_NOTIFY_REMINDER_USERS": True,
    "BOOKING_NOTIFY_CANCEL": True,
    "BOOKING_NOTIFY_CANCEL_USERS": True,
    "BOOKING_NOTIFY_RESCHEDULED": True,
    "BOOKING_NOTIFY_RESCHEDULED_USERS": True,
    "BOOKING_CONFIRMATION_SMS_TEXT": (
        "Hi {patient_name}, your appointment with {resource_name} at {facility_name} is confirmed for "
        "{slot_start:%a, %d %b %Y %I:%M %p}. Address: {facility_address}. Contact: {facility_phone}. - Care"
    ),
    "BOOKING_REMINDER_SMS_TEXT": (
        "Reminder: {patient_name}, your appointment with {resource_name} at {facility_name} is on "
        "{slot_start:%a, %d %b %Y %I:%M %p}. Address: {facility_address}. Contact: {facility_phone}. - Care"
    ),
    "BOOKING_CANCEL_SMS_TEXT": (
        "Hi {patient_name}, your appointment with {resource_name} at {facility_name} on "
        "{slot_start:%a, %d %b %Y %I:%M %p} has been cancelled. For help, call {facility_phone}. - Care"
    ),
    "BOOKING_RESCHEDULED_SMS_TEXT": (
        "Hi {patient_name}, your appointment at {facility_name} on {slot_start:%a, %d %b %Y %I:%M %p} "
        "has been rescheduled. You will receive the new appointment details shortly. "
        "Contact: {facility_phone}. - Care"
    ),
    "BOOKING_CONFIRMATION_USERS_TITLE": "New appointment: {patient_name}",
    "BOOKING_CONFIRMATION_USERS_BODY": "{slot_start:%a, %d %b %Y %H:%M}",
    "BOOKING_CANCEL_USERS_TITLE": "Appointment cancelled: {patient_name}",
    "BOOKING_CANCEL_USERS_BODY": "{slot_start:%a, %d %b %Y %H:%M}",
    "BOOKING_RESCHEDULED_USERS_TITLE": "Appointment rescheduled: {patient_name}",
    "BOOKING_RESCHEDULED_USERS_BODY": "{slot_start:%a, %d %b %Y %H:%M}",
    "BOOKING_REMINDER_USERS_TITLE": "Upcoming appointment: {patient_name}",
    "BOOKING_REMINDER_USERS_BODY": "{slot_start:%a, %d %b %Y %H:%M}",
    "DIAGNOSTIC_REPORT_NOTIFICATIONS_ENABLED": True,
    "DIAGNOSTIC_REPORT_NOTIFY_READY": True,
    "DIAGNOSTIC_REPORT_READY_TITLE": "Diagnostic report ready for {patient_name}",
    "DIAGNOSTIC_REPORT_READY_BODY": "",
    "DIAGNOSTIC_REPORT_SMS_READY": True,
    "DIAGNOSTIC_REPORT_READY_SMS_TEXT": (
        "Hi {patient_name}, your test report is ready at {facility_name}. "
        "Please collect it or contact {facility_phone}. - Care"
    ),
    "SERVICE_REQUEST_NOTIFICATIONS_ENABLED": True,
    "SERVICE_REQUEST_NOTIFY_RAISED": True,
    "SERVICE_REQUEST_RAISED_TITLE": "New {service_request_title} request",
    "SERVICE_REQUEST_RAISED_BODY": "Patient: {patient_name}",
    "SERVICE_REQUEST_NOTIFY_DUPLICATE": True,
    "SERVICE_REQUEST_DUPLICATE_TITLE": "Duplicate request: {service_request_title}",
    "SERVICE_REQUEST_DUPLICATE_BODY": "Patient: {patient_name}. An active request was raised on {previous_date}.",
    "SERVICE_REQUEST_NOTIFY_REPEAT": True,
    "SERVICE_REQUEST_REPEAT_WINDOW_DAYS": 30,
    "SERVICE_REQUEST_REPEAT_TITLE": "Repeat request: {service_request_title}",
    "SERVICE_REQUEST_REPEAT_BODY": "Patient: {patient_name}. Already done on {previous_date}.",
    "SERVICE_REQUEST_NOTIFY_RESULT_ABNORMAL": True,
    "SERVICE_REQUEST_INTERPRETATION_NOTIFY_VALUES": ["high", "low"],
    "SERVICE_REQUEST_RESULT_ABNORMAL_TITLE": "Abnormal result: {report_name} - {patient_name}",
    "SERVICE_REQUEST_RESULT_ABNORMAL_BODY": "{results}",
    "ENCOUNTER_NOTIFICATIONS_ENABLED": True,
    "ENCOUNTER_NOTIFY_IP_CREATED": True,
    "ENCOUNTER_IP_CREATED_TITLE": "Bed {location_name} assigned to {patient_name}",
    "ENCOUNTER_IP_CREATED_BODY": "{patient_name} is assigned to bed {location_name}",
    "ENCOUNTER_NOTIFY_BED_TRANSFERRED": True,
    "ENCOUNTER_BED_TRANSFERRED_TITLE": "{patient_name} moved to {location_name}",
    "ENCOUNTER_BED_TRANSFERRED_BODY": "Moved from {previous_location_name} to {location_name}",
    "ENCOUNTER_NOTIFY_TAG_ADDED": True,
    "ENCOUNTER_TAG_NOTIFY_NAMES": ["emergency"],
    "ENCOUNTER_TAG_ADDED_TITLE": "{tag_name}: {patient_name}",
    "ENCOUNTER_TAG_ADDED_BODY": "{patient_name} was tagged {tag_name}.",
    "ENCOUNTER_NOTIFY_CARE_TEAM_ADDED": True,
    "ENCOUNTER_CARE_TEAM_ADDED_TITLE": "Added to care team: {patient_name}",
    "ENCOUNTER_CARE_TEAM_ADDED_BODY": "You were added to {patient_name}'s care team as {role_name}.",
    "ENCOUNTER_CARE_TEAM_ADDED_PRIMARY_BODY": "You were added to {patient_name}'s care team as {role_name} and are the primary practitioner.",
    "ENCOUNTER_NOTIFY_PRIMARY_CHANGED": True,
    "ENCOUNTER_PRIMARY_CHANGED_TITLE": "Primary practitioner: {patient_name}",
    "ENCOUNTER_PRIMARY_CHANGED_BODY": "You are now the primary practitioner for {patient_name} ({role_name}).",
    "ENCOUNTER_NOTIFY_DISCHARGED": True,
    "ENCOUNTER_DISCHARGE_CLASSES": ["imp", "obsenc", "emer"],
    "ENCOUNTER_DISCHARGED_TITLE": "Discharged: {patient_name}",
    "ENCOUNTER_DISCHARGED_BODY": "Discharge disposition: {discharge_disposition}",
    "ENCOUNTER_SMS_DISCHARGED": True,
    "ENCOUNTER_DISCHARGE_SMS_SKIP_DISPOSITIONS": ["exp"],
    "ENCOUNTER_DISCHARGED_SMS_TEXT": (
        "Hi, {patient_name} was discharged from {facility_name} on {discharge_time:%d %b %Y %I:%M %p}. "
        "Discharge disposition: {discharge_disposition}. For queries, call {facility_phone}. - Care"
    ),
    "MEDICATION_NOTIFICATIONS_ENABLED": True,
    "MEDICATION_NOTIFY_NEAR_EXPIRY": True,
    "MEDICATION_NOTIFY_LOW_STOCK": True,
    "MEDICATION_STOCK_SWEEP_MINUTES": 60 * 24,
    "MEDICATION_NEAR_EXPIRY_LEAD_DAYS": 30,
    "MEDICATION_LOW_STOCK_THRESHOLD": 10,
    "MEDICATION_NEAR_EXPIRY_TITLE": "Medication near expiry: {product_name}",
    "MEDICATION_NEAR_EXPIRY_BODY": "Expires {expiration_date}. Location: {location_name}.",
    "MEDICATION_LOW_STOCK_TITLE": "Low stock: {product_name}",
    "MEDICATION_LOW_STOCK_BODY": "Remaining {net_content}. Location: {location_name}.",
    "STOCK_NOTIFICATIONS_ENABLED": True,
    "STOCK_NOTIFY_DAMAGED": True,
    "STOCK_DAMAGED_TITLE": "Damaged stock: {product_name}",
    "STOCK_NOTIFY_ABANDONED": True,
    "STOCK_DAMAGED_BODY": "{quantity} marked damaged in {order_name}. Location: {location_name}.",
    "STOCK_DELIVERY_ABANDONED_TITLE": "Delivery abandoned: {product_name}",
    "STOCK_DELIVERY_ABANDONED_BODY": "{quantity} from {order_name} was abandoned. Location: {location_name}.",
    "STOCK_ORDER_ABANDONED_TITLE": "Delivery order abandoned: {order_name}",
    "STOCK_ORDER_ABANDONED_BODY": "Location: {location_name}.",
    "REFERRAL_NOTIFICATIONS_ENABLED": True,
    "REFERRAL_NOTIFY_RAISED": True,
    "REFERRAL_RAISED_TITLE": "New referral: {patient_name}",
    "REFERRAL_RAISED_BODY": "{referral_title} ({referral_to})",
    "MEDICATION_REQUEST_NOTIFICATIONS_ENABLED": True,
    "MEDICATION_REQUEST_NOTIFY_DUPLICATE": True,
    "MEDICATION_REQUEST_DUPLICATE_TITLE": "Duplicate prescription: {medication_name}",
    "MEDICATION_REQUEST_DUPLICATE_BODY": "Patient: {patient_name}. Already active since {previous_date}.",
    "MEDICATION_REQUEST_NOTIFY_HIGH_RISK": True,
    "MEDICATION_REQUEST_HIGH_RISK_CATEGORY_SLUGS": ["high-risk"],
    "MEDICATION_REQUEST_HIGH_RISK_TAGS": ["high risk"],
    "MEDICATION_REQUEST_HIGH_RISK_TITLE": "High-risk medicine prescribed: {medication_name}",
    "MEDICATION_REQUEST_HIGH_RISK_BODY": "Prescribed for {patient_name} by {prescriber_name}, who is not the primary practitioner. {reason}.",
    "DETECTED_ISSUE_NOTIFY_ADDED": True,
    "DETECTED_ISSUE_NOTIFY_CATEGORIES": [],
    "DETECTED_ISSUE_ADDED_TITLE": "Detected issue ({severity}): {patient_name}",
    "DETECTED_ISSUE_ADDED_BODY": "{category}. Involves: {involved}.",
    "ACCOUNT_SMS_BILLING": True,
    "ACCOUNT_BILLING_SMS_ENCOUNTER_CLASSES": ["imp"],
    "ACCOUNT_BILLING_SMS_TEXT": (
        "Hi {patient_name}, your bill at {facility_name} is ready for payment. "
        "Please visit the billing counter or call {facility_phone}. - Care"
    ),
    "WEBPUSH_NOTIFICATIONS_ENABLED": True,
    "WEBPUSH_VAPID_PUBLIC_KEY": "",
    "WEBPUSH_VAPID_PRIVATE_KEY": "",
    "WEBPUSH_VAPID_ADMIN_EMAIL": "",
}

REQUIRED_SETTINGS: set[str] = set()

plugin_settings = PluginSettings(PLUGIN_NAME, defaults=DEFAULTS, required_settings=REQUIRED_SETTINGS)


@receiver(setting_changed)
def reload_plugin_settings(*args, **kwargs) -> None:
    setting = kwargs["setting"]
    if setting == "PLUGIN_CONFIGS":
        plugin_settings.reload()
