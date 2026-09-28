import src.pathfinding as pathfind
from src.parser import ConfigParser


class MultiAgentPlanner:
    """Planificateur distribuant les drones pour optimiser le temps total."""

    def __init__(self, parser: ConfigParser, max_turns: int = 200) -> None:
        self.parser = parser
        self.reservations = pathfind.reservation.ReservationTable()
        self.searcher = pathfind.SpaceTimeAStar(
            parser, self.reservations, max_turns
            )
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
