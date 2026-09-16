import math
from collections import defaultdict
from collections.abc import Callable
from heapq import heappop, heappush

from parser_poo import ConfigParser, Connection, InvalidConfigError, Zone

# ---------------------------------------------------------------------- #
# Constantes
# ---------------------------------------------------------------------- #
# Multiplicateur appliqué au coût d'ENTRÉE dans une zone, selon son type.
# - priority   : moins cher (on veut y passer)
# - restricted : plus cher (on évite)
# - normal     : neutre
# 'blocked' est géré séparément : la zone reste visible mais infranchissable.
ZONE_MULTIPLIER: dict[str, float] = {
    "normal": 1.0,
    "priority": 0.5,
    "restricted": 2.0,
}


# ---------------------------------------------------------------------- #
# A* — cœur de l'algorithme
# ---------------------------------------------------------------------- #
def reconstruct_path(came_from: dict[str, str], current: str) -> list[str]:
    """Remonte le chemin depuis goal jusqu'à start, 
       puis le remet à l'endroit."""
    path = [current]
    while current in came_from:
        current = came_from[current]
        path.append(current)
    path.reverse()
    return path


def a_star(
    start: str,
    goal: str,
    h: Callable[[str], float],
    graph: dict[str, list[tuple[str, float]]],
) -> list[str] | None:
    """
    A* sur un graphe pondéré.

    - start : nom de la zone de départ
    - goal  : nom de la zone d'arrivée
    - h     : heuristique admissible h(n)
    - graph : {zone: [(voisin, coût), ...]}

    Retourne la liste des zones du chemin, ou None si aucun chemin.
    """
    open_set: set[str] = {start}
    came_from: dict[str, str] = {}

    g_score: dict[str, float] = defaultdict(lambda: float("inf"))
    g_score[start] = 0.0

    f_score: dict[str, float] = defaultdict(lambda: float("inf"))
    f_score[start] = h(start)

    heap: list[tuple[float, str]] = [(f_score[start], start)]

    while open_set:
        _, current = heappop(heap)

        if current not in open_set:
            continue

        if current == goal:
            return reconstruct_path(came_from, current)

        open_set.remove(current)

        for neighbor, cost in graph.get(current, []):
            # Une arête à coût infini ne doit jamais être empruntée
            if cost == float("inf"):
                continue

            tentative_g = g_score[current] + cost

            if tentative_g < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f_score[neighbor] = tentative_g + h(neighbor)

                if neighbor not in open_set:
                    open_set.add(neighbor)

                heappush(heap, (f_score[neighbor], neighbor))

    return None


# ---------------------------------------------------------------------- #
# Routeur multi-drones
# ---------------------------------------------------------------------- #
class DroneRouter:
    """
    Route tous les drones du start_hub vers l'end_hub en respectant :

    - Les types de zones (normal, blocked, restricted, priority)
    - La capacité max_drones de chaque hub
    - La capacité max_link_capacity de chaque lien

    Approche : A* séquentiel.
    --------------------------------------------------------------
    On route les drones un par un. Après chaque drone, on décrémente
    les capacités restantes des hubs et liens empruntés.
    """

    def __init__(self, parser: ConfigParser) -> None:
        self.parser = parser
        parser.validate()

        # Index des zones
        self.zones: dict[str, Zone] = {}
        for key in ("start_hub", "hub", "end_hub"):
            for z in parser.get_zones(key):
                self.zones[z.name] = z

        self.connections: list[Connection] = parser.get_connections()
        self.nbr_drones: int = parser.get_nbr_drones()

        self.start_name: str = parser.get_zones("start_hub")[0].name
        self.goal_name: str = parser.get_zones("end_hub")[0].name


    def _build_graph(self) -> dict[str, list[tuple[str, float]]]:
        """
        Construit le graphe A* en tenant compte des types de zones.

        - Zones 'blocked' : visibles mais infranchissables (arêtes à coût inf).
        - Zones 'priority' / 'restricted' : coût pondéré.
        - Zones 'normal' : coût neutre.
        """
        graph: dict[str, list[tuple[str, float]]] = defaultdict(list)

        # Toutes les zones restent visibles, y compris les bloquées
        for name in self.zones:
            _ = graph[name]

        for c in self.connections:
            a, b = c.zone_a, c.zone_b
            za, zb = self.zones[a], self.zones[b]

            # Zone bloquée : visible mais infranchissable
            if za.zone_type == "blocked" or zb.zone_type == "blocked":
                graph[a].append((b, float("inf")))
                graph[b].append((a, float("inf")))
                continue

            dist = math.hypot(
                za.coordinates[0] - zb.coordinates[0],
                za.coordinates[1] - zb.coordinates[1],
            )
            cost_ab = dist * ZONE_MULTIPLIER.get(zb.zone_type, 1.0)
            cost_ba = dist * ZONE_MULTIPLIER.get(za.zone_type, 1.0)

            graph[a].append((b, cost_ab))
            graph[b].append((a, cost_ba))

        return graph

    # ------------------------------------------------------------------ #
    # Heuristique admissible
    # ------------------------------------------------------------------ #
    def _make_heuristic(self) -> Callable[[str], float]:
        """
        h(n) = distance euclidienne à vol d'oiseau vers le goal,
        pondérée par le multiplicateur minimal (0.5, type 'priority').

        Admissible : le coût réel d'un chemin n'est jamais inférieur à
        la distance euclidienne × 0.5.
        """
        gx, gy = self.zones[self.goal_name].coordinates
        min_mult = min(ZONE_MULTIPLIER.values())  # 0.5

        def h(node: str) -> float:
            x, y = self.zones[node].coordinates
            return math.hypot(x - gx, y - gy) * min_mult

        return h

    # ------------------------------------------------------------------ #
    # Routage global
    # ------------------------------------------------------------------ #
    def route_all(self) -> list[list[str]] | None:
        """
        Calcule un chemin pour chacun des N drones via A*.

        Les contraintes de capacité (max_drones sur les hubs,
        max_link_capacity sur les liens) ne sont PAS consommées ici :
        ce sont des limites PAR TOUR, pas des budgets totaux.
        Chaque drone peut donc emprunter le même chemin, ils seront
        simplement échelonnés dans le temps (voir la note en bas).

        Retourne la liste des chemins (un par drone), ou None si un
        drone n'a pas pu être routé (par exemple si le seul chemin
        possible traverse une zone bloquée).
        """
        h = self._make_heuristic()
        paths: list[list[str]] = []

        for drone_id in range(self.nbr_drones):
            graph = self._build_graph()
            path = a_star(self.start_name, self.goal_name, h, graph)

            if path is None:
                print(
                    f"[ÉCHEC] Drone {drone_id + 1}/{self.nbr_drones} : "
                    f"aucun chemin disponible."
                )
                return None

            paths.append(path)

        return paths

    # ------------------------------------------------------------------ #
    # Utilitaires d'affichage
    # ------------------------------------------------------------------ #
    def list_blocked_zones(self) -> list[str]:
        """Retourne la liste des zones de type 'blocked' (visibles)."""
        return [
            name for name, z in self.zones.items()
            if z.zone_type == "blocked"
        ]


# ---------------------------------------------------------------------- #
# Programme principal
# ---------------------------------------------------------------------- #
if __name__ == "__main__":
    import sys

    file_path = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "maps/easy/01_linear_path.txt"
    )

    try:
        parser = ConfigParser(file_path)
        router = DroneRouter(parser)

        # Affichage des zones bloquées (visibles mais infranchissables)
        blocked = router.list_blocked_zones()
        if blocked:
            print("Zones bloquées (visibles mais infranchissables) :")
            for name in blocked:
                z = router.zones[name]
                print(f"  - {name} @ {z.coordinates}")
            print()

        paths = router.route_all()

        if paths is None:
            print("Routage impossible.")
        else:
            print(f"Routage réussi pour {len(paths)} drone(s).\n")
            for i, path in enumerate(paths):
                print(f"Drone {i + 1:2d} : {' -> '.join(path)}")

    except FileNotFoundError as e:
        print(f"Fichier introuvable : {e}")
    except InvalidConfigError as e:
        print(f"Configuration invalide : {e}")