from BaseClasses import Location

from .Data import LOCATIONS

LOCATION_TABLE: dict[str, int] = LOCATIONS


class GroundedLocation(Location):
    game: str = "Grounded"
