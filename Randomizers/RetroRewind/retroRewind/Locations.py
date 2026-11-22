from BaseClasses import Location

from .Data import GAME, LOCATIONS


class RetroRewindLocation(Location):
    game: str = GAME


LOCATION_TABLE = LOCATIONS
