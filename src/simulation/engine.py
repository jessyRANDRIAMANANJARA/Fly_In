from __future__ import annotations

from src.models.drone import Drone
from src.models.zone import Zone
from src.parser.config_parser import ConfigParser

# Puis copier le reste du code...
"""Simulation engine for multi-drone routing.

This module manages the simulation loop, validates movements,
and tracks drone state throughout the routing process.
"""



class SimulationEngine:
    """Manages multi-drone simulation and state validation.
    
    Orchestrates the simulation loop, validates drone movements,
    tracks zone occupancy, and enforces capacity constraints.
    """

    def __init__(self, parser: ConfigParser, max_turns: int = 500) -> None:
        """Initialize simulation engine.
        
        Args:
            parser: Parsed configuration.
            max_turns: Maximum simulation turns.
            
        Raises:
            ValueError: If configuration is invalid.
        """
        parser.validate()
        
        self.parser = parser
        self.max_turns = max_turns
        self.current_turn = 0
        
        # Build zone index
        self.zones: dict[str, Zone] = {}
        for zone in parser.get_all_zones():
            self.zones[zone.name] = zone
        
        # Build adjacency list
        self.adjacency: dict[str, list[str]] = {
            z.name: [] for z in self.zones.values()
            }
        for conn in parser.get_connections():
            self.adjacency[conn.zone_a].append(conn.zone_b)
            self.adjacency[conn.zone_b].append(conn.zone_a)
        
        # Initialize drones
        self.drones: list[Drone] = [
            Drone(i) for i in range(1, parser.get_nbr_drones() + 1)
        ]
        for drone in self.drones:
            drone.set_zone(parser.start_hub.name if parser.start_hub else "")
        
        # Occupancy tracking: zone -> turn -> count
        self.zone_occupancy: dict[str, dict[int, int]] = {
            z.name: {} for z in self.zones.values()
        }

    # -------- Query Methods -------- #

    def get_zone_capacity(self, zone_name: str) -> float:
        """Get maximum drones for zone.
        
        Args:
            zone_name: Zone identifier.
            
        Returns:
            Maximum drones allowed (infinite for start/end).
        """
        zone = self.zones.get(zone_name)
        if not zone:
            return 0
        
        start_name = self.parser.start_hub.name if self.parser.start_hub else ""
        end_name = self.parser.end_hub.name if self.parser.end_hub else ""
        
        if zone_name in (start_name, end_name):
            return float('inf')
        
        return round(zone.max_drones, 0)

    def get_zone_occupancy(self, zone_name: str, turn: int) -> int:
        """Get current occupancy of zone.
        
        Args:
            zone_name: Zone identifier.
            turn: Simulation turn.
            
        Returns:
            Number of drones currently in zone.
        """
        return self.zone_occupancy.get(zone_name, {}).get(turn, 0)

    def can_enter_zone(self, zone_name: str, turn: int) -> bool:
        """Check if drone can enter zone.
        
        Args:
            zone_name: Destination zone.
            turn: Entry turn.
            
        Returns:
            True if zone has available capacity.
        """
        zone = self.zones.get(zone_name)
        if not zone or zone.is_blocked:
            return False
        
        occupancy = self.get_zone_occupancy(zone_name, turn)
        capacity = self.get_zone_capacity(zone_name)
        
        return occupancy < capacity

    def get_neighbors(self, zone_name: str) -> list[str]:
        """Get adjacent zones.
        
        Args:
            zone_name: Source zone.
            
        Returns:
            List of connected zone names.
        """
        return sorted(self.adjacency.get(zone_name, []))

    def is_connected(self, zone_a: str, zone_b: str) -> bool:
        """Check direct connection.
        
        Args:
            zone_a: First zone.
            zone_b: Second zone.
            
        Returns:
            True if zones are directly connected.
        """
        return zone_b in self.adjacency.get(zone_a, [])

    # -------- Movement Validation -------- #

    def can_move(self, drone: Drone, target: str, turn: int) -> bool:
        """Validate if drone can move to target zone.
        
        Args:
            drone: Drone attempting move.
            target: Target zone name.
            turn: Move turn.
            
        Returns:
            True if move is legal.
        """
        current = drone.current_zone
        if not current:
            return False
        
        # Check connection exists
        if not self.is_connected(current, target):
            return False
        
        # Check target capacity
        if not self.can_enter_zone(target, turn):
            return False
        
        # Check target is not blocked
        zone = self.zones.get(target)
        return not (zone and zone.is_blocked)

    # -------- State Update -------- #

    def move_drone(self, drone: Drone, target: str, turn: int) -> None:
        """Move drone to target zone.
        
        Args:
            drone: Drone to move.
            target: Target zone name.
            turn: Move turn.
            
        Raises:
            ValueError: If move is invalid.
        """
        if not self.can_move(drone, target, turn):
            raise ValueError(f"Cannot move {drone} to {target}")
        
        drone.set_zone(target)
        drone.add_to_path(target, turn)
        
        # Update occupancy
        if target not in self.zone_occupancy:
            self.zone_occupancy[target] = {}
        self.zone_occupancy[target][turn] = \
            self.zone_occupancy[target].get(turn, 0) + 1

    # -------- Simulation Status -------- #

    def all_delivered(self) -> bool:
        """Check if all drones reached destination.
        
        Returns:
            True if all drones delivered.
        """
        end_name = self.parser.end_hub.name if self.parser.end_hub else ""
        return all(drone.current_zone == end_name for drone in self.drones)

    def get_statistics(self) -> dict[str, int]:
        """Get simulation statistics.
        
        Returns:
            Dictionary with turn count and drone metrics.
        """
        delivered_count = sum(
            1 for d in self.drones if d.is_delivered
        )
        
        max_turn: int = max(
            (d.arrival_turn for d in self.drones 
             if d.is_delivered and d.arrival_turn is not None),
            default=0
        )
        
        return {
            "total_turns": max_turn,
            "delivered_drones": delivered_count,
            "total_drones": len(self.drones),
        }

    def __repr__(self) -> str:
        """Detailed representation."""
        return (
            f"SimulationEngine(drones={len(self.drones)}, "
            f"zones={len(self.zones)}, "
            f"turn={self.current_turn}/{self.max_turns})"
        )
