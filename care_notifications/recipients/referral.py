from care.users.models import User


def referral_assignees(referral):
    if not referral.assignee_users:
        return User.objects.none()
    return User.objects.filter(id__in=referral.assignee_users, is_active=True)


def referral_facility(referral):
    availability = referral.availability
    if availability.facility_id:
        return availability.facility
    if availability.internal_organization_id:
        return availability.internal_organization.facility
    if referral.encounter_id:
        return referral.encounter.facility
    return None
