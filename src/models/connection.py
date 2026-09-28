"""Connection model - represents an edge between two zones."""

"""Connection model - represents an edge between two zones."""


class Connection:
    """Represents a bidirectional connection between two zones.
    
    A connection is an edge in the routing graph with a capacity limit.
    
    Attributes:
        zone_a: Name of first zone.
        zone_b: Name of second zone.
        max_link_capacity: Maximum simultaneous drones.
    """
    
    __slots__ = ("_max_link_capacity", "_zone_a", "_zone_b")
    
    def __init__(
        self,
        zone_a: str,
        zone_b: str,
        max_link_capacity: int = 1,
    ) -> None:
        """Initialize a connection."""
        if zone_a == zone_b:
            raise ValueError(f"Cannot connect zone '{zone_a}' to itself")
        if max_link_capacity < 1:
            raise ValueError(
                f"max_link_capacity >= 1, got {max_link_capacity}"
                )
        
        self._zone_a: str = zone_a
        self._zone_b: str = zone_b
        self._max_link_capacity: int = max_link_capacity
    
    @property
    def zone_a(self) -> str:
        """First zone name."""
        return self._zone_a
    
    @property
    def zone_b(self) -> str:
        """Second zone name."""
        return self._zone_b
    
    @property
    def max_link_capacity(self) -> int:
        """Maximum concurrent drones."""
        return self._max_link_capacity
    
    @property
    def zones(self) -> tuple[str, str]:
        """Zones in canonical order."""
        return tuple(sorted([self._zone_a, self._zone_b]))  # type: ignore
    
    def connects(self, zone_a: str, zone_b: str) -> bool:
        """Check if connection links two zones."""
        return (
            (self._zone_a == zone_a and self._zone_b == zone_b)
            or (self._zone_a == zone_b and self._zone_b == zone_a)
        )
    
    def other_zone(self, zone: str) -> str:
        """Get the other zone of this connection."""
        if self._zone_a == zone:
            return self._zone_b
        elif self._zone_b == zone:
            return self._zone_a
        else:
            raise ValueError(f"Zone '{zone}' not in connection {self}")
    
    def __eq__(self, other: object) -> bool:
        """Compare connections."""
        if not isinstance(other, Connection):
            return False
        return self.zones == other.zones
    
    def __hash__(self) -> int:
        """Hash by zones."""
        return hash(self.zones)
    
    def __repr__(self) -> str:
        """Detailed representation."""
        return (
            f"Connection(zone_a={self._zone_a!r}, zone_b={self._zone_b!r}, "
            f"capacity={self._max_link_capacity})"
        )
    
    def __str__(self) -> str:
        """Simple representation."""
        return f"{self._zone_a}-{self._zone_b}"
