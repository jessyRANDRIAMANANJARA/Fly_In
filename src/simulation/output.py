"""Output serialization for simulation results."""

from src.models import Drone


def serialize_drone_moves(
    drones: list[Drone],
    turn: int,
) -> str:
    """Serialize drone movements for a single turn.
    
    Args:
        drones: List of drones.
        turn: Current turn number.
        
    Returns:
        String representation of moves (e.g., "D1-zone D2-zone").
    """
    moves: list[str] = []
    
    for drone in drones:
        for zone, t in drone.path:
            if t == turn:
                moves.append(f"{drone}-{zone}")
                break
    
    return " ".join(moves) if moves else ""


def print_simulation_output(
    drones: list[Drone],
    max_turn: int,
) -> None:
    """Print simulation output in required format.
    
    Args:
        drones: List of all drones.
        max_turn: Maximum turn number.
    """
    for turn in range(1, max_turn + 1):
        output = serialize_drone_moves(drones, turn)
        if output:
            print(output)