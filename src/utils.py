from src import defaultdict


def link_key(a: str, b: str) -> tuple[str, str]:
    """Normalise la clé d'un lien bidirectionnel."""
    return (a, b) if a < b else (b, a)


def _default_int_dict() -> defaultdict[int, int]:
    """
    Fabrique typée pour les defaultdict imbriqués (compatible mypy --strict).
    """
    return defaultdict(int)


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
    print("Hello from Fly In!")
