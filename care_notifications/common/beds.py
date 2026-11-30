from care.emr.models.location import FacilityLocationEncounter
from care.emr.resources.location.spec import LocationEncounterAvailabilityStatusChoices

OCCUPIED = [
    LocationEncounterAvailabilityStatusChoices.active.value,
    LocationEncounterAvailabilityStatusChoices.completed.value,
]


def occupied_beds(encounter_id: int):
    return FacilityLocationEncounter.objects.filter(encounter_id=encounter_id, status__in=OCCUPIED)
