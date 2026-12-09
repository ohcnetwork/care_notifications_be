def facility_context(facility) -> dict:
    if facility is None:
        return {"facility_name": "", "facility_address": "", "facility_phone": ""}
    address = " ".join((facility.address or "").split())
    if facility.pincode and str(facility.pincode) not in address:
        address = f"{address} {facility.pincode}".strip()
    return {
        "facility_name": facility.name,
        "facility_address": address,
        "facility_phone": facility.phone_number or "",
    }


def resource_name(resource) -> str:
    """Display name of a schedulable resource: practitioner, location or healthcare service."""
    if resource.user_id:
        user = resource.user
        return user.get_full_name() or user.username
    if resource.location_id:
        return resource.location.name
    if resource.healthcare_service_id:
        return resource.healthcare_service.name
    return ""
