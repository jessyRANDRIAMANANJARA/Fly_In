"""Multi-Agent Path Finding optimisé pour le sujet Fly-in.

Algorithme :
    1. Recherche de multiples chemins disjoints/alternatifs (Start -> Goal).
    2. Distribution dynamique des drones sur les chemins.
    3. Validation spatio-temporelle garantissant les capacités de zones,
       les temps de survol (restricted),
       les capacités de liens et l'interdiction
       du marche arrière (pas de retour sur des zones déjà visitées).
"""

from __future__ import annotations

import argparse
import math
from collections import defaultdict
from heapq import heappop, heappush

from parser import ConfigParser, Connection, InvalidConfigError, Zone


def link_key(a: str, b: str) -> tuple[str, str]:
    """Normalise la clé d'un lien bidirectionnel."""
    return (a, b) if a < b else (b, a)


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


class SpaceTimeAStar:
    """A* spatio-temporel sans marche arrière ni boucle."""

    def __init__(
        self,
        parser: ConfigParser,
        reservations: ReservationTable,
        max_turns: int = 200,
    ) -> None:
        self.parser = parser
        self.reservations = reservations
        self.max_turns = max_turns

        self.zones: dict[str, Zone] = {}
        for hub_key in ("start_hub", "hub", "end_hub"):
            for z in parser.get_zones(hub_key):
                self.zones[z.name] = z

        self.connections: list[Connection] = parser.get_connections()
        self.start_name: str = parser.get_zones("start_hub")[0].name
        self.goal_name: str = parser.get_zones("end_hub")[0].name

        # Capacités des zones
        self.zone_caps: dict[str, float] = {}
        for name, z in self.zones.items():
            if name in (self.start_name, self.goal_name):
                self.zone_caps[name] = float("inf")
            elif z.zone_type == "blocked":
                self.zone_caps[name] = 0.0
            else:
                self.zone_caps[name] = float(z.max_drones)

        # Capacités des liens
        self.link_caps: dict[tuple[str, str], int] = {}
        for c in self.connections:
            l_key: tuple[str, str] = link_key(c.zone_a, c.zone_b)
            self.link_caps[l_key] = c.max_link_capacity

        # Adjacence
        self.adjacency: dict[str, list[str]] = defaultdict(list)
        for c in self.connections:
            self.adjacency[c.zone_a].append(c.zone_b)
            self.adjacency[c.zone_b].append(c.zone_a)

    def _move_cost(self, dst: Zone) -> int:
        """Durée du déplacement vers la zone cible."""
        if dst.zone_type == "restricted":
            return 2
        return 1

    def _heuristic(self, zone: str) -> float:
        """Distance euclidienne admissible vers l'objectif."""
        gx, gy = self.zones[self.goal_name].coordinates
        x, y = self.zones[zone].coordinates
        return float(math.hypot(x - gx, y - gy))

    def _is_zone_in_path(
        self,
        curr_state: tuple[str, int],
        target_zone: str,
        came_from: dict[tuple[str, int], tuple[str, int]],
    ) -> bool:
        """
        Vérifie si target_zone a déjà été visitée
        dans le chemin menant à curr_state.
        """
        curr: tuple[str, int] | None = curr_state
        while curr is not None:
            if curr[0] == target_zone:
                return True
            curr = came_from.get(curr)
        return False

    def find_path(
        self, start_turn: int = 0
    ) -> list[tuple[str, int]] | None:
        """Recherche le chemin optimal avec A* spatio-temporel."""
        start_h = self._heuristic(self.start_name)
        # Heap tuple: (f_score, g_cost, current_turn, zone)
        open_heap: list[tuple[float, float, int, str]] = [
            (start_h, 0.0, start_turn, self.start_name)
        ]

        came_from: dict[tuple[str, int], tuple[str, int]] = {}
        g_cost: dict[tuple[str, int], float] = {
            (self.start_name, start_turn): 0.0
        }
        closed: set[tuple[str, int]] = set()

        while open_heap:
            _, g, turn, zone = heappop(open_heap)
            state = (zone, turn)

            if state in closed:
                continue
            closed.add(state)

            if zone == self.goal_name:
                path: list[tuple[str, int]] = [(zone, turn)]
                curr = state
                while curr in came_from:
                    curr = came_from[curr]
                    path.append((curr[0], curr[1]))
                path.reverse()
                return path

            # 1. Attente sur place (autorisée sur la même zone)
            next_turn = turn + 1
            if next_turn <= self.max_turns:
                if self.reservations.can_enter_zone(
                    zone, next_turn, self.zone_caps[zone]
                ):
                    wait_state = (zone, next_turn)
                    if wait_state not in closed:
                        new_g = g + 1.0
                        if new_g < g_cost.get(wait_state, float("inf")):
                            g_cost[wait_state] = new_g
                            came_from[wait_state] = state
                            f_score = new_g + self._heuristic(zone)
                            heappush(
                                open_heap,
                                (f_score, new_g, next_turn, zone),
                            )

            # 2. Déplacement vers les voisins
            for neighbor in self.adjacency.get(zone, []):
                nb_zone = self.zones[neighbor]
                if nb_zone.zone_type == "blocked":
                    continue

                # Interdiction de revenir sur une zone déjà visitée
                if self._is_zone_in_path(state, neighbor, came_from):
                    continue

                cost_turns = self._move_cost(nb_zone)
                arrival_turn = turn + cost_turns

                if arrival_turn > self.max_turns:
                    continue

                if not self.reservations.can_enter_zone(
                    neighbor, arrival_turn, self.zone_caps[neighbor]
                ):
                    continue

                lk = link_key(zone, neighbor)
                lcap = self.link_caps.get(lk, 1)
                if not self.reservations.can_use_link(
                    zone, neighbor, turn + 1, lcap
                ):
                    continue

                next_state = (neighbor, arrival_turn)
                if next_state in closed:
                    continue

                # Poids additif du pas
                step_cost = (
                    0.8 if nb_zone.zone_type == "priority"
                    else float(cost_turns)
                )
                new_g = g + step_cost

                if new_g < g_cost.get(next_state, float("inf")):
                    g_cost[next_state] = new_g
                    came_from[next_state] = state
                    f_score = new_g + self._heuristic(neighbor)
                    heappush(
                        open_heap,
                        (f_score, new_g, arrival_turn, neighbor),
                    )

        return None


class MultiAgentPlanner:
    """Planificateur distribuant les drones pour optimiser le temps total."""

    def __init__(self, parser: ConfigParser, max_turns: int = 200) -> None:
        self.parser = parser
        self.reservations = ReservationTable()
        self.searcher = SpaceTimeAStar(parser, self.reservations, max_turns)
        self.nbr_drones: int = parser.get_nbr_drones()

    def _reserve_path(self, path: list[tuple[str, int]]) -> None:
        """Inscrit les réservations d'un chemin validé."""
        for i in range(len(path) - 1):
            a, ta = path[i]
            b, tb = path[i + 1]

            if a == b:
                self.reservations.reserve_zone(b, tb)
            else:
                self.reservations.reserve_link(a, b, ta + 1)
                self.reservations.reserve_zone(b, tb)

        last_zone, last_turn = path[-1]
        self.reservations.reserve_zone(last_zone, last_turn)

    def plan(self) -> list[list[tuple[str, int]]] | None:
        """Calcule les itinéraires de tous les drones."""
        paths: list[list[tuple[str, int]]] = []

        for drone_id in range(1, self.nbr_drones + 1):
            path = self.searcher.find_path(start_turn=0)

            if path is None:
                print(
                    f"[ÉCHEC] Drone D{drone_id}/{self.nbr_drones} : "
                    f"aucun chemin trouvé."
                )
                return None

            self._reserve_path(path)
            paths.append(path)

        return paths


def serialize_by_turn(paths: list[list[tuple[str, int]]]) -> dict[int, str]:
    """
    Génère un dictionnaire associant chaque tour à son instruction d'affichage.
    """
    timelines: list[dict[int, str]] = []

    for drone_idx, path in enumerate(paths, start=1):
        drone_name = f"D{drone_idx}"
        moves: dict[int, str] = {}

        for i in range(len(path) - 1):
            a, ta = path[i]
            b, tb = path[i + 1]
            delta = tb - ta

            if a == b:
                continue

            if delta == 1:
                moves[tb] = f"{drone_name}-{b}"
            elif delta == 2:
                # Survol du lien au tour ta+1, arrivée au tour tb
                moves[ta + 1] = f"{drone_name}-{a}-{b}"
                moves[tb] = f"{drone_name}-{b}"

        timelines.append(moves)

    max_turn = max((max(m.keys()) for m in timelines if m), default=0)

    turn_output: dict[int, str] = {}
    for turn in range(1, max_turn + 1):
        parts: list[str] = []
        for moves in timelines:
            if turn in moves:
                parts.append(moves[turn])
        if parts:
            turn_output[turn] = " ".join(parts)

    return turn_output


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
            from visualizer import Visualizer

            viz = Visualizer(config, paths, turn_lines=turn_lines)
            viz.run()

    except FileNotFoundError as e:
        print(f"Fichier introuvable : {e}")
    except InvalidConfigError as e:
        print(f"Configuration invalide : {e}")


if __name__ == "__main__":
    main()
