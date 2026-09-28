"""Drone model - represents a single drone in the simulation."""


class Drone:
    """Represents a single drone.
    
    Tracks drone position, path, and state throughout simulation.
    
    Attributes:
        drone_id: Unique identifier (1-indexed).
        current_zone: Current zone location.
        visited_zones: Set of visited zones.
        path: Complete path as list of (zone, turn) tuples.
    """
    
    __slots__ = ("_arrival_turn",
                 "_current_zone",
                 "_id", "_path",
                 "_visited_zones")
    
    def __init__(self, drone_id: int) -> None:
        """Initialize a drone.
        
        Args:
            drone_id: Unique identifier (1, 2, 3, ...).
        """
        if drone_id <= 0:
            raise ValueError(f"Drone ID must be positive, got {drone_id}")
        
        self._id: int = drone_id
        self._current_zone: str | None = None
        self._visited_zones: set[str] = set()
        self._path: list[tuple[str, int]] = []
        self._arrival_turn: int | None = None
    
    @property
    def drone_id(self) -> int:
        """Drone identifier."""
        return self._id
    
    @property
    def current_zone(self) -> str | None:
        """Current zone location."""
        return self._current_zone
    
    @property
    def visited_zones(self) -> frozenset[str]:
        """Immutable view of visited zones."""
        return frozenset(self._visited_zones)
    
    @property
    def path(self) -> list[tuple[str, int]]:
        """Path as (zone, turn) pairs."""
        return list(self._path)
    
    @property
    def is_delivered(self) -> bool:
        """Check if drone reached destination."""
        return self._arrival_turn is not None
    
    @property
    def arrival_turn(self) -> int | None:
        """Turn when drone reached destination."""
        return self._arrival_turn
    
    def set_zone(self, zone: str) -> None:
        """Set current zone and mark as visited."""
        self._current_zone = zone
        self._visited_zones.add(zone)
    
    def add_to_path(self, zone: str, turn: int) -> None:
        """Add position to path."""
        self._path.append((zone, turn))
    
    def mark_delivered(self, turn: int) -> None:
        """Mark drone as delivered."""
        self._arrival_turn = turn
    
    def has_visited(self, zone: str) -> bool:
        """Check if zone was visited."""
        return zone in self._visited_zones
    
    def __repr__(self) -> str:
        """Detailed representation."""
        return (
            f"Drone(id={self._id}, zone={self._current_zone!r}, "
            f"delivered={self.is_delivered})"
        )
    
    def __str__(self) -> str:
        """Simple representation."""
        return f"D{self._id}"
