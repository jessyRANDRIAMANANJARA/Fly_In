"""Zone model - represents a location in the routing network."""

from enum import Enum


class ZoneType(str, Enum):
    """Énumération des types de zones disponibles.
    
    Hériter de (str, Enum) permet de comparer directement
    ZoneType à des chaînes de caractères sans générer 
    d'erreurs de type mypy (comparison-overlap).
    """
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class Zone:
    """Represents a zone in the drone routing network.
    
    A zone is the basic unit of the network graph where drones can move,
    wait, or transition through.
    
    Attributes:
        name: Unique identifier for the zone.
        x: X coordinate.
        y: Y coordinate.
        zone_type: Type of zone affecting movement cost.
        color: Visual representation color.
        max_drones: Maximum simultaneous drones.
    """
    
    __slots__ = ("_color", "_max_drones", "_name", "_x", "_y", "_zone_type")
    
    def __init__(
        self,
        name: str,
        x: int,
        y: int,
        zone_type: str = "normal",
        color: str = "none",
        max_drones: int = 1,
    ) -> None:
        """Initialize a zone."""
        # Validation
        try:
            ZoneType(zone_type)
        except ValueError as e:
            raise ValueError(f"Invalid zone type: {zone_type}") from e
        
        if max_drones < 1:
            raise ValueError(f"max_drones >= 1, got {max_drones}")
        
        self._name: str = name
        self._x: int = x
        self._y: int = y
        self._zone_type: ZoneType = ZoneType(zone_type)
        self._color: str = color
        self._max_drones: int = max_drones
    
    @property
    def name(self) -> str:
        """Zone name."""
        return self._name
    
    @property
    def x(self) -> int:
        """X coordinate."""
        return self._x
    
    @property
    def y(self) -> int:
        """Y coordinate."""
        return self._y
    
    @property
    def coordinates(self) -> tuple[int, int]:
        """Coordinates as (x, y) tuple."""
        return (self._x, self._y)
    
    @property
    def zone_type(self) -> ZoneType:
        """Zone type."""
        return self._zone_type
    
    @property
    def color(self) -> str:
        """Visual color."""
        return self._color
    
    @property
    def max_drones(self) -> int:
        """Maximum drones capacity."""
        return self._max_drones
    
    @property
    def is_blocked(self) -> bool:
        """Check if zone is blocked."""
        return self._zone_type == ZoneType.BLOCKED
    
    @property
    def is_restricted(self) -> bool:
        """Check if zone is restricted (2-turn cost)."""
        return self._zone_type == ZoneType.RESTRICTED
    
    @property
    def is_priority(self) -> bool:
        """Check if zone is priority."""
        return self._zone_type == ZoneType.PRIORITY
    
    @property
    def movement_cost(self) -> int:
        """Movement cost to enter this zone."""
        return 2 if self.is_restricted else 1
    
    def distance_to(self, other: "Zone") -> float:
        """Calculate euclidean distance to another zone."""
        dx = self._x - other._x
        dy = self._y - other._y
        return float((dx * dx + dy * dy) ** 0.5)
    
    def __eq__(self, other: object) -> bool:
        """Compare zones by name."""
        if not isinstance(other, Zone):
            return False
        return self._name == other._name
    
    def __hash__(self) -> int:
        """Hash by name."""
        return hash(self._name)
    
    def __repr__(self) -> str:
        """Detailed representation."""
        return (
            f"Zone(name={self._name!r}, coord=({self._x},{self._y}), "
            f"type={self._zone_type.value!r}, max_drones={self._max_drones})"
        )
    
    def __str__(self) -> str:
        """Simple representation."""
        return f"{self._name}@({self._x},{self._y})"