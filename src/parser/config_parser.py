from __future__ import annotations

import re

from src.models.connection import Connection
from src.models.zone import Zone, ZoneType
from src.parser.exceptions import ConfigError

"""Configuration parser module for drone routing simulation.

This module handles parsing and validation of map configuration files
following the Fly-in format specification.

Format:
    nb_drones: <positive_integer>
    start_hub: <name> <x> <y> [metadata]
    end_hub: <name> <x> <y> [metadata]
    hub: <name> <x> <y> [metadata]
    connection: <zone1>-<zone2> [max_link_capacity=<int>]

Metadata:
    zone=<type>              : Type de zone (
                                normal, blocked, restricted, priority
                                )
    color=<value>            : Couleur pour représentation visuelle
    max_drones=<int>         : Capacité maximale de drones

Example:
    >>> parser = ConfigParser("maps/easy/01_linear_path.txt")
    >>> parser.validate()
    >>> zones = parser.get_all_zones()
"""




class ConfigParser:
    """Parser for drone routing configuration files.
    
    Handles parsing, validation, and querying of map configuration files.
    Supports zone definitions, connections, and drone counts with full
    error reporting including line numbers.
    """

    # Regex patterns
    METADATA_PATTERN = r"\[(.*?)\]"
    METADATA_TAG_PATTERN = r"(\w+)=([^\s,\]]*)"

    def __init__(self, filepath: str) -> None:
        """Initialize parser and load configuration.
        
        Args:
            filepath: Path to configuration file.
            
        Raises:
            ConfigError: If file cannot be read or format is invalid.
        """
        self.filepath = filepath
        self.nb_drones = 0
        self.start_hub: Zone | None = None
        self.end_hub: Zone | None = None
        self.hubs: dict[str, Zone] = {}
        self.connections: list[Connection] = []
        self._all_zones: dict[str, Zone] = {}
        self._parse()

    # -------- Private Methods -------- #

    def _clean_line(self, raw_line: str) -> str:
        """Remove comments and extra whitespace from line.
        
        Args:
            raw_line: Raw line from file.
            
        Returns:
            Cleaned line without comments or trailing whitespace.
        """
        line = raw_line.split("#")[0].strip()
        return line

    def _parse_zone_metadata(self, raw_val: str) -> dict[str, str | int]:
        """Extract and validate zone metadata from brackets.
        
        Format: [zone=type color=value max_drones=int]
        
        Args:
            raw_val: Raw zone definition line.
            
        Returns:
            Dictionary with parsed metadata (zone, color, max_drones).
            
        Raises:
            ConfigError: If metadata is invalid.
        """
        metadata: dict[str, str | int] = {
            "zone": "normal",
            "color": "none",
            "max_drones": 1,
        }

        match = re.search(self.METADATA_PATTERN, raw_val)
        if not match:
            return metadata

        content = match.group(1).strip()
        if not content:
            return metadata

        tags = re.findall(self.METADATA_TAG_PATTERN, content)
        for key, value in tags:
            if key == "zone":
                try:
                    ZoneType(value)
                    metadata["zone"] = value
                except ValueError:
                    valid = {zt.value for zt in ZoneType}
                    raise ConfigError(
                        1,
                        f"Invalid zone type '{value}'. "
                        f"Must be one of: {valid}"
                    )
            elif key == "color":
                metadata["color"] = value
            elif key == "max_drones":
                try:
                    md = int(value)
                    if md < 1:
                        raise ValueError()
                    metadata["max_drones"] = md
                except ValueError as e:
                    raise ConfigError(
                        1,
                        f"max_drones must be positive integer, got '{value}'"
                    ) from e
            else:
                raise ConfigError(1, f"Unknown metadata key '{key}'")

        return metadata

    def _parse_zone(self, line_num: int, raw_val: str) -> Zone:
        """Parse a zone definition line.
        
        Format: <name> <x> <y> [metadata]
        
        Args:
            line_num: Line number for error reporting.
            raw_val: Raw zone definition.
            
        Returns:
            Parsed Zone object.
            
        Raises:
            ConfigError: If zone definition is invalid.
        """
        clean_val = raw_val.split("[")[0].strip()
        tokens = clean_val.split()

        if len(tokens) < 3:
            raise ConfigError(
                line_num,
                "Zone requires: <name> <x> <y> [metadata]"
            )

        name = tokens[0]

        # Validate zone name
        if "-" in name or " " in name:
            raise ConfigError(
                line_num,
                f"Zone name '{name}' cannot contain dashes or spaces"
            )

        # Parse coordinates
        try:
            x = int(tokens[1])
            y = int(tokens[2])
        except ValueError as e:
            raise ConfigError(
                line_num,
                f"Coordinates must be integers, got '{tokens[1]}' '{tokens[2]}'"
            ) from e

        # Parse metadata
        try:
            meta = self._parse_zone_metadata(raw_val)
        except ConfigError as e:
            raise ConfigError(line_num, str(e).split(": ", 1)[1]) from e

        return Zone(
            name=name,
            x=x,
            y=y,
            zone_type=str(meta["zone"]),
            color=str(meta["color"]),
            max_drones=int(meta["max_drones"]),
        )

    def _parse_connection(self, line_num: int, raw_val: str) -> Connection:
        """Parse a connection definition line.
        
        Format: <zone1>-<zone2> [max_link_capacity=<int>]
        
        Args:
            line_num: Line number for error reporting.
            raw_val: Raw connection definition.
            
        Returns:
            Parsed Connection object.
            
        Raises:
            ConfigError: If connection definition is invalid.
        """
        # Extract metadata
        match = re.search(self.METADATA_PATTERN, raw_val)
        meta_content = match.group(1) if match else ""

        # Parse capacity
        max_capacity = 1
        if meta_content:
            cap_match = re.search(r"max_link_capacity=(\d+)", meta_content)
            if cap_match:
                try:
                    max_capacity = int(cap_match.group(1))
                    if max_capacity < 1:
                        raise ValueError()
                except ValueError as e:
                    raise ConfigError(
                        line_num,
                        "max_link_capacity must be positive integer"
                    ) from e

        # Parse zone names
        connection_part = raw_val.split("[")[0].strip()
        parts = connection_part.split("-", 1)

        if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
            raise ConfigError(
                line_num,
                "Connection format: <zone1>-<zone2> [metadata]"
            )

        zone_a = parts[0].strip()
        zone_b = parts[1].strip()

        # Validate zones exist
        if zone_a not in self._all_zones:
            raise ConfigError(line_num, f"Zone '{zone_a}' not defined")
        if zone_b not in self._all_zones:
            raise ConfigError(line_num, f"Zone '{zone_b}' not defined")

        return Connection(
            zone_a=zone_a, zone_b=zone_b, max_link_capacity=max_capacity
            )

    def _parse(self) -> None:
        """Parse configuration file in single pass.
        
        Raises:
            ConfigError: If file cannot be read or format is invalid.
        """
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except OSError as e:
            raise ConfigError(1, f"Cannot read file: {e}") from e

        seen_connections: set[tuple[str, str]] = set()

        for line_num, raw_line in enumerate(lines, start=1):
            line = self._clean_line(raw_line)
            if not line:
                continue

            # Parse key:value
            if ":" not in line:
                raise ConfigError(line_num, "Expected 'key: value' format")

            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip()

            # Process by key type
            try:
                if key == "nb_drones":
                    try:
                        self.nb_drones = int(val)
                        if self.nb_drones < 1:
                            raise ValueError()
                    except ValueError as e:
                        raise ConfigError(
                            line_num,
                            "nb_drones must be positive integer"
                        ) from e

                elif key in ("start_hub", "end_hub", "hub"):
                    zone = self._parse_zone(line_num, val)
                    if zone.name in self._all_zones:
                        raise ConfigError(
                            line_num,
                            f"Duplicate zone name '{zone.name}'"
                        )
                    self._all_zones[zone.name] = zone

                    if key == "start_hub":
                        if self.start_hub is not None:
                            raise ConfigError(
                                line_num,
                                "Only one start_hub allowed"
                            )
                        self.start_hub = zone
                    elif key == "end_hub":
                        if self.end_hub is not None:
                            raise ConfigError(
                                line_num,
                                "Only one end_hub allowed"
                            )
                        self.end_hub = zone
                    else:
                        self.hubs[zone.name] = zone

                elif key == "connection":
                    conn = self._parse_connection(line_num, val)
                    pair = conn.zones
                    if pair in seen_connections:
                        raise ConfigError(
                            line_num,
                            f"Duplicate connection '{conn}'"
                        )
                    seen_connections.add(pair)
                    self.connections.append(conn)

                else:
                    raise ConfigError(line_num, f"Unknown key '{key}'")

            except ConfigError:
                raise

    # -------- Validation -------- #

    def validate(self) -> None:
        """Validate overall configuration consistency.
        
        Raises:
            ConfigError: If configuration is invalid.
        """
        if self.nb_drones < 1:
            raise ConfigError(1, "nb_drones not defined or invalid")

        if self.start_hub is None:
            raise ConfigError(1, "start_hub not defined")

        if self.end_hub is None:
            raise ConfigError(1, "end_hub not defined")

        if self.start_hub.is_blocked:
            raise ConfigError(1, "start_hub cannot be blocked")

        if self.end_hub.is_blocked:
            raise ConfigError(1, "end_hub cannot be blocked")

        # Validate all connections reference known zones
        known_zones = {
            self.start_hub.name,
            self.end_hub.name,
            *self.hubs.keys(),
        }

        for conn in self.connections:
            if conn.zone_a not in known_zones:
                raise ConfigError(1, "Connection references unknown "
                                     f"zone '{conn.zone_a}'")
            if conn.zone_b not in known_zones:
                raise ConfigError(1, "Connection references unknown "
                                     f"zone '{conn.zone_b}'")

    # -------- Public Accessors -------- #

    def get_zones(self, key_filter: str) -> list[Zone]:
        """Get zones by type filter.
        
        Args:
            key_filter: Type filter ('start_hub', 'end_hub', or 'hub').
            
        Returns:
            List of zones matching the filter.
        """
        if key_filter == "start_hub":
            return [self.start_hub] if self.start_hub else []
        if key_filter == "end_hub":
            return [self.end_hub] if self.end_hub else []
        if key_filter == "hub":
            return list(self.hubs.values())
        return []

    def get_all_zones(self) -> list[Zone]:
        """Get all zones (start + end + regular).
        
        Returns:
            List of all zones in the configuration.
        """
        zones: list[Zone] = []
        if self.start_hub:
            zones.append(self.start_hub)
        zones.extend(self.hubs.values())
        if self.end_hub:
            zones.append(self.end_hub)
        return zones

    def get_connections(self) -> list[Connection]:
        """Get all connections.

        Returns:
            List of all connections in the configuration.
        """
        return list(self.connections)

    def get_nbr_drones(self) -> int:
        """Get number of drones.

        Returns:
            Number of drones to route.
        """
        return self.nb_drones
