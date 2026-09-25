from parse import ConfigParser, InvalidConfigError
from path_find_algo import MultiAgentPlanner
from src import argparse, serialize_by_turn


def main() -> None:
    arg_parser = argparse.ArgumentParser(
        description="Fly-in : routage multi-drones spatio-temporel."
    )
    arg_parser.add_argument("map_file", help="Chemin de la carte.")
    arg_parser.add_argument(
        "--max-turns",
        type=int,
        default=200,
        help="Limite de tours.",
    )
    arg_parser.add_argument(
        "--no-gui",
        action="store_true",
        help="Désactive l'interface graphique.",
    )
    args = arg_parser.parse_args()

    try:
        config = ConfigParser(args.map_file)
        config.validate()

        planner = MultiAgentPlanner(config, max_turns=args.max_turns)
        paths = planner.plan()

        if paths is None:
            print("Routage impossible.")
            return

        turn_lines = serialize_by_turn(paths)

        if args.no_gui:
            for turn in sorted(turn_lines.keys()):
                print(turn_lines[turn])
        else:
            from visual import Visualizer

            viz = Visualizer(config, paths, turn_lines=turn_lines)
            viz.run()

    except FileNotFoundError as e:
        print(f"Fichier introuvable : {e}")
    except InvalidConfigError as e:
        print(f"Configuration invalide : {e}")
    except KeyboardInterrupt:
        print("\nProgram Interrupted !!!")


if __name__ == "__main__":
    main()
