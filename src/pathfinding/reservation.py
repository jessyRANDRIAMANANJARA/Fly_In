from collections import defaultdict

from src import link_key


def _default_int_dict() -> defaultdict[int, int]:
    """
    Fabrique typée pour les defaultdict imbriqués (compatible mypy --strict).
    """
    return defaultdict(int)

class ReservationTable:
    """Table de réservation spatio-temporelle des zones et liens."""

    def __init__(self) -> None:
        # zone -> turn -> count
        self.zone_count: defaultdict[str, defaultdict[int, int]] = defaultdict(
            _default_int_dict
        )
        # (a, b) -> turn -> count
        self.link_count: defaultdict[
            tuple[str, str], defaultdict[int, int]
        ] = defaultdict(_default_int_dict)

    def can_enter_zone(self, zone: str, turn: int, cap: float) -> bool:
        """Vérifie si la zone a de la capacité au tour donné."""
        if cap == float("inf"):
            return True
        return self.zone_count[zone][turn] < cap

    def can_use_link(self, a: str, b: str, turn: int, cap: int) -> bool:
        """Vérifie si le lien a-b a de la capacité au tour donné."""
        key = link_key(a, b)
        return self.link_count[key][turn] < cap

    def reserve_zone(self, zone: str, turn: int) -> None:
        """Réserve une zone au tour turn."""
        self.zone_count[zone][turn] += 1

    def reserve_link(self, a: str, b: str, turn: int) -> None:
        """Réserve un lien au tour turn."""
        key = link_key(a, b)
        self.link_count[key][turn] += 1