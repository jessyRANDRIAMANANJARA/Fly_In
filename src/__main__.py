import argparse
import sys

from src.parser.config_parser import ConfigParser
from src.parser.exceptions import ConfigError
from src.pathfinding.planner import MultiAgentPlanner
from src.simulation import SimulationEngine
from src.simulation.output import serialize_drone_moves

BANNER="""
·▄▄▄▄▄▌   ▄· ▄▌    ▪   ▐ ▄ 
▐▄▄·██•  ▐█▪██▌    ██ •█▌▐█
██▪ ██▪  ▐█▌▐█▪    ▐█·▐█▐▐▌
██▌.▐█▌▐▌ ▐█▀·.    ▐█▌██▐█▌
▀▀▀ .▀▀▀   ▀ •     ▀▀▀▀▀ █▪
"""

def main() -> int:
    """Main program entry point.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    # Parse arguments
    print(BANNER)
    parser = argparse.ArgumentParser(
        description="Fly-in drone routing system",
        prog="fly-in",
    )
    parser.add_argument(
        "map",
        help="Path to map configuration file",
    )
    parser.add_argument(
        "--max-turns",
        type=int,
        default=500,
        help="Maximum simulation turns (default: 500)",
    )
    parser.add_argument(
        "--no-gui",
        action="store_true",
        help="Disable graphical visualization",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    # Parse configuration
    try:
        config = ConfigParser(args.map)
        config.validate()

        if args.verbose:
            print(f"✓ Loaded map: {args.map}")
            print(f"✓ Drones: {config.get_nbr_drones()}")
            print(f"✓ Zones: {len(config.get_all_zones())}")
            print(f"✓ Connections: {len(config.get_connections())}")
            sys.stdout.flush()

    except ConfigError as e:
        print(f"❌ Configuration error: {e}", file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        print(f"❌ File not found: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"❌ Unexpected error: {e}", file=sys.stderr)
        return 1

    # Initialize simulation engine
    try:
        engine = SimulationEngine(config, max_turns=args.max_turns)
        if args.verbose:
            print("✓ Simulation engine initialized")
            sys.stdout.flush()
    except Exception as e:
        print(f"❌ Failed to initialize simulation: {e}", file=sys.stderr)
        return 1

    # Plan path for all drones
    planner = MultiAgentPlanner(config, max_turns=args.max_turns)
    paths = planner.plan()

    if paths is None:
        print("❌ Failed to find valid paths for all drones", file=sys.stderr)
        return 1

    # Populate drones with calculated path data
    for drone_idx, path in enumerate(paths):
        drone = engine.drones[drone_idx]
        for zone_name, turn in path:
            drone.add_to_path(zone_name, turn)
        if path:
            drone.set_zone(path[-1][0])
            drone.mark_delivered(path[-1][1])

    # Calculate maximum turn duration and map lines per turn
    max_turn = max((turn for path in paths for _, turn in path), default=0)
    turn_lines: dict[int, str] = {}
    for turn in range(1, max_turn + 1):
        line = serialize_drone_moves(engine.drones, turn)
        if line:
            turn_lines[turn] = line

    # Handle output execution mode
    if args.no_gui:
        # Directly print all turn outputs if GUI is disabled
        for turn in range(1, max_turn + 1):
            if turn in turn_lines:
                print(turn_lines[turn])
        sys.stdout.flush()
    else:
        try:
            print("Opening visualization...", file=sys.stderr)
            from src.visualization.visualizer import Visualizer
            viz = Visualizer(config, paths, turn_lines=turn_lines)
            viz.run()
        except Exception as e:
            print(f"⚠️  Visualization failed: {e}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nProgram interrupted by user")
        sys.exit(1)
