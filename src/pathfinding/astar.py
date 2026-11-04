import math
from collections import defaultdict
from heapq import heappop, heappush

from src import link_key
from src.models import Connection, Zone
from src.parser import ConfigParser
from src.pathfinding import reservation


class SpaceTimeAStar:
    """A* spatio-temporel sans marche arrière ni boucle."""

    def __init__(
        self,
        parser: ConfigParser,
        reservations: reservation.ReservationTable,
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
            if next_turn <= self.max_turns:  # noqa: SIM102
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
                    0.5 if nb_zone.zone_type == "priority"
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
