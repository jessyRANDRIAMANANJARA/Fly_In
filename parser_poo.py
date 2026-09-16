import re
from typing import NamedTuple

# Types de zones autorisés
VALID_ZONE_TYPES = {"normal", "blocked", "restricted", "priority"}


class Zone(NamedTuple):
    """
    Représente une zone avec son nom, ses coordonnées et ses métadonnées.
    """
    name: str
    coordinates: tuple[int, int]
    zone_type: str = "normal"
    color: str = "none"
    max_drones: int = 1


class Connection(NamedTuple):
    """
    Représente une connexion bidirectionnelle entre deux zones.
    """
    zone_a: str
    zone_b: str
    max_link_capacity: int = 1


class InvalidConfigError(Exception):
    """Exception levée en cas d'erreur dans la configuration du fichier."""


class ConfigParser:
    """
    Responsable du chargement et de la conversion du fichier de configuration.
    """

    def __init__(self, filepath: str) -> None:
        self.filepath = filepath
        self.raw_data: list[tuple[str, str]] = []
        self._load_file()

    # ------------------------------------------------------------------ #
    # Chargement du fichier
    # ------------------------------------------------------------------ #
    def _load_file(self) -> None:
        """
        Lit le fichier et extrait les paires clé-valeur.
        Ignore les lignes vides et les commentaires (#).
        """
        with open(self.filepath, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split(":", 1)
                if len(parts) == 2:
                    self.raw_data.append(
                        (parts[0].strip(), parts[1].strip())
                    )

    # ------------------------------------------------------------------ #
    # Parsing des coordonnées
    # ------------------------------------------------------------------ #
    @staticmethod
    def _parse_coordinates(raw_val: str) -> tuple[int, int]:
        """
        Extrait et valide les deux coordonnées numériques d'une zone.
        Exemple : 'start 0 0 [...]'  ->  (0, 0)
        """
        clean_val = raw_val.split("[")[0].strip()
        tokens = clean_val.split()

        if len(tokens) < 3:
            raise InvalidConfigError(
                f"Zone line must contain a name and two integers, "
                f"found: '{raw_val}'"
            )

        coord_tokens = tokens[1:3]
        numbers: list[int] = []
        for token in coord_tokens:
            try:
                numbers.append(int(token))
            except ValueError:
                raise InvalidConfigError(
                    f"Zone coordinates must be integers, found '{token}'"
                )

        return (numbers[0], numbers[1])

    # ------------------------------------------------------------------ #
    # Parsing des métadonnées de zone
    # ------------------------------------------------------------------ #
    @staticmethod
    def _parse_zone_metadata(raw_val: str) -> dict[str, str | int]:
        """
        Extrait les métadonnées de zone entre [...] et applique
        les valeurs par défaut si absentes.
        """
        metadata: dict[str, str | int] = {
            "zone": "normal",
            "color": "none",
            "max_drones": 1,
        }

        match = re.search(r"\[(.*?)\]", raw_val)
        if not match:
            return metadata

        content = match.group(1)
        tags = re.findall(r"(\w+)=([^\s,]*)", content)

        for key, value in tags:
            if key == "zone":
                if value not in VALID_ZONE_TYPES:
                    raise InvalidConfigError(
                        f"Zone types must be one of: "
                        f"{', '.join(sorted(VALID_ZONE_TYPES))}. "
                        f"Found: '{value}'"
                    )
                metadata["zone"] = value
            elif key == "color":
                metadata["color"] = value
            elif key == "max_drones":
                if not value.isdigit():
                    raise InvalidConfigError(
                        f"max_drones must be a positive integer, "
                        f"found '{value}'"
                    )
                metadata["max_drones"] = int(value)
            else:
                raise InvalidConfigError(f"Unknown metadata key: '{key}'")

        return metadata

    # ------------------------------------------------------------------ #
    # Parsing d'une connexion
    # ------------------------------------------------------------------ #
    @staticmethod
    def _parse_connection(raw_val: str) -> Connection:
        """
        Parse une ligne de connexion du type :
            'zoneA-zoneB [max_link_capacity=2]'
        """
        match = re.search(r"\[(.*?)\]", raw_val)
        meta_content = match.group(1) if match else ""

        max_capacity = 1
        cap_match = re.search(r"max_link_capacity=(\d+)", meta_content)
        if cap_match:
            max_capacity = int(cap_match.group(1))
            if max_capacity < 1:
                raise InvalidConfigError(
                    "max_link_capacity must be a positive integer."
                )

        connection_part = raw_val.split("[")[0].strip()

        # On limite le split à 1 pour tolérer des tirets dans les noms
        parts = connection_part.split("-", 1)
        if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
            raise InvalidConfigError(
                "Connections must link exactly two zones using "
                "'connection: <zone1>-<zone2> [metadata]'."
            )

        zone_a = parts[0].strip()
        zone_b = parts[1].strip()

        return Connection(
            zone_a=zone_a,
            zone_b=zone_b,
            max_link_capacity=max_capacity,
        )

    # ------------------------------------------------------------------ #
    # Accesseurs publics
    # ------------------------------------------------------------------ #
    def get_zones(self, key_filter: str) -> list[Zone]:
        """
        Retourne la liste des objets Zone correspondant à une clé donnée
        (par exemple 'start_hub', 'hub', 'end_hub').
        """
        zones: list[Zone] = []
        for key, val in self.raw_data:
            if key != key_filter:
                continue

            tokens = val.split()
            name = tokens[0] if tokens else ""

            coords = self._parse_coordinates(val)
            meta = self._parse_zone_metadata(val)

            zones.append(
                Zone(
                    name=name,
                    coordinates=coords,
                    zone_type=str(meta["zone"]),
                    color=str(meta["color"]),
                    max_drones=int(meta["max_drones"]),
                )
            )

        return zones

    def get_connections(self) -> list[Connection]:
        """
        Retourne la liste des objets Connection.
        """
        connections: list[Connection] = []
        for key, val in self.raw_data:
            if key == "connection":
                connections.append(self._parse_connection(val))
        return connections

    def get_nbr_drones(self) -> int:
        """
        Extrait et retourne le nombre total de drones sous forme d'entier.
        """
        for key, val in self.raw_data:
            if key == "nb_drones":
                numbers = [
                    int(token) for token in val.split() if token.isdigit()
                ]
                if numbers:
                    return numbers[0]
                raise InvalidConfigError(
                    f"nb_drones must be a positive integer, found '{val}'"
                )
        return 0

    # ------------------------------------------------------------------ #
    # Validation
    # ------------------------------------------------------------------ #
    def validate(self) -> None:
        """
        Vérifie l'intégrité de la configuration :

        - Il existe exactement une zone de départ ('start_hub').
        - Il existe exactement une zone d'arrivée ('end_hub').
        - Le nombre de drones est >= 1.
        - Les hubs ont max_drones >= 1.
        - Chaque connexion référence des zones connues.
        - Aucune connexion n'est dupliquée (peu importe l'ordre).
        - start_hub et end_hub ne peuvent pas être de type 'blocked'.

        Note :
        -----
        La métadonnée max_drones est IGNORÉE sur les start_hub et end_hub.
        Ces deux zones n'ont aucune limite de capacité.
        """
        start_zones = self.get_zones("start_hub")
        end_zones = self.get_zones("end_hub")
        hub_zones = self.get_zones("hub")
        connection_list = self.get_connections()
        nbr_drones = self.get_nbr_drones()

        # 1. Unicité start / end
        if len(start_zones) != 1:
            raise InvalidConfigError(
                f"Exactly one start_hub required (found {len(start_zones)})."
            )
        if len(end_zones) != 1:
            raise InvalidConfigError(
                f"Exactly one end_hub required (found {len(end_zones)})."
            )

        start = start_zones[0]
        end = end_zones[0]

        # 2. start / end ne peuvent pas être bloqués
        if start.zone_type == "blocked":
            raise InvalidConfigError(
                "start_hub cannot be of type 'blocked'."
            )
        if end.zone_type == "blocked":
            raise InvalidConfigError(
                "end_hub cannot be of type 'blocked'."
            )

        # 3. Nombre de drones valide
        if nbr_drones <= 0:
            raise InvalidConfigError(
                "Number of drones must be a positive integer (>= 1)."
            )

        # 4. Capacité des hubs uniquement
        for zone in hub_zones:
            if zone.max_drones < 1:
                raise InvalidConfigError(
                    f"max_drones must be >= 1 for zone '{zone.name}'."
                )

        # 5. Connexions : zones connues + pas de doublons
        known = {z.name for z in (start_zones + hub_zones + end_zones)}

        seen: set[tuple[str, str]] = set()
        for conn in connection_list:
            if conn.zone_a not in known or conn.zone_b not in known:
                raise InvalidConfigError(
                    f"Connection references unknown zone: "
                    f"'{conn.zone_a}-{conn.zone_b}'."
                )

            a, b = sorted((conn.zone_a, conn.zone_b))
            if (a, b) in seen:
                raise InvalidConfigError(
                    f"Redundant connection link: '{a}-{b}'."
                )
            seen.add((a, b))


# ---------------------------------------------------------------------- #
# Programme principal (test)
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

        start_zones = parser.get_zones("start_hub")
        hub_zones = parser.get_zones("hub")
        end_zones = parser.get_zones("end_hub")
        connection_list = parser.get_connections()
        nbr_drones = parser.get_nbr_drones()

        print("=== CHECK CONFIG ===")
        parser.validate()
        print("Configuration valide !")

        print("\n=== NUMBER OF DRONES ===")
        print(f"Number of drones : {nbr_drones}")

        print("\n=== STARTS ===")
        for zone in start_zones:
            print(
                f"Name: {zone.name} | Coords: {zone.coordinates} "
                f"| Type: {zone.zone_type} | Color: {zone.color} "
                f"| Max Drones: unlimited (ignored)"
            )

        print("\n=== HUBS ===")
        for zone in hub_zones:
            print(
                f"Name: {zone.name} | Coords: {zone.coordinates} "
                f"| Type: {zone.zone_type} | Color: {zone.color} "
                f"| Max Drones: {zone.max_drones}"
            )

        print("\n=== ENDS ===")
        for zone in end_zones:
            print(
                f"Name: {zone.name} | Coords: {zone.coordinates} "
                f"| Type: {zone.zone_type} | Color: {zone.color} "
                f"| Max Drones: unlimited (ignored)"
            )

        print("\n=== CONNECTIONS ===")
        for conn in connection_list:
            print(
                f"Link: {conn.zone_a} <-> {conn.zone_b} "
                f"| Max Link Capacity: {conn.max_link_capacity}"
            )

    except FileNotFoundError as e:
        print("Fichier introuvable !")
        print(f"Erreur : {e}")
    except InvalidConfigError as e:
        print("Invalide Configuration !!")
        print(f"Erreur : {e}")