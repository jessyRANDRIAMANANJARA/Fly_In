# tests/test_parser.py

import pytest

from src.models import Zone, ZoneType
from src.parser import ConfigError, ConfigParser


class TestZone:
    """Test Zone class."""
    
    def test_zone_creation_valid(self) -> None:
        """Test creating a valid zone."""
        zone = Zone("hub1", 5, 10, zone_type="normal")
        assert zone.name == "hub1"
        assert zone.coordinates == (5, 10)
        assert zone.zone_type == ZoneType.NORMAL
        assert zone.movement_cost == 1
    
    def test_zone_restricted_cost(self) -> None:
        """Test restricted zone has 2-turn cost."""
        zone = Zone("hub2", 0, 0, zone_type="restricted")
        assert zone.movement_cost == 2
    
    def test_zone_invalid_type(self) -> None:
        """Test invalid zone type raises error."""
        with pytest.raises(ValueError):
            Zone("hub3", 0, 0, zone_type="invalid")
    
    def test_zone_negative_capacity(self) -> None:
        """Test negative capacity raises error."""
        with pytest.raises(ValueError):
            Zone("hub4", 0, 0, max_drones=-1)
    
    def test_zone_distance(self) -> None:
        """Test distance calculation."""
        z1 = Zone("a", 0, 0)
        z2 = Zone("b", 3, 4)
        assert z1.distance_to(z2) == 5.0
    
    def test_zone_equality(self) -> None:
        """Test zones equal by name."""
        z1 = Zone("hub", 0, 0)
        z2 = Zone("hub", 10, 10)
        assert z1 == z2  # Same name


class TestConfigParser:
    """Test ConfigParser class."""
    
    def test_parse_valid_simple_map(self, tmp_path: object) -> None:
        """Test parsing simple valid map."""
        # Create temp file
        map_file = tmp_path / "simple.txt"
        map_file.write_text("""
nb_drones: 2
start_hub: start 0 0
end_hub: goal 5 5
hub: mid 2 2
connection: start-mid
connection: mid-goal
        """)
        
        # Parse
        parser = ConfigParser(str(map_file))
        parser.validate()
        
        # Verify
        assert parser.get_nbr_drones() == 2
        assert parser.start_hub is not None
        assert parser.start_hub.name == "start"
    

    def test_parse_error_with_line_number(self, tmp_path: object) -> None:
            """Test error reports correct line number."""
            map_file = tmp_path / "invalid.txt"
            map_file.write_text("""nb_drones: 2
    start_hub: start 0 0
    invalid_key: something""".strip())
            
            with pytest.raises(ConfigError) as exc_info:
                ConfigParser(str(map_file))
            
            assert exc_info.value.line_num == 3

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
