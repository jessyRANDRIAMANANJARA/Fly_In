"""Parser et validateur de configuration pour le projet Fly-in.

Charge, valide et extrait le graphe des zones, connexions et flottes de drones.
"""

from __future__ import annotations

import re
from typing import NamedTuple

VALID_ZONE_TYPES: set[str] = {"normal", "blocked", "restricted", "priority"}


class Zone(NamedTuple):
    """Représente une zone du réseau avec ses caractéristiques."""

    name: str
    coordinates: tuple[int, int]
    zone_type: str = "normal"
    color: str = "none"
    max_drones: int = 1


class Connection(NamedTuple):
    """Représente une connexion bidirectionnelle entre deux zones."""

    zone_a: str
    zone_b: str
    max_link_capacity: int = 1


class InvalidConfigError(Exception):
    """Exception levée en cas de fichier de carte invalide."""


class ConfigParser:
    """Parse et valide le fichier de carte de simulation."""

    def __init__(self, filepath: str) -> None:
        self.filepath: str = filepath
        self.nb_drones: int = 0
        self.start_hub: Zone | None = None
        self.end_hub: Zone | None = None
        self.hubs: dict[str, Zone] = {}
        self.connections: list[Connection] = []
        self._parse()

    # ------------------------------------------------------------------ #
    # Methods de parsing interne
    # ------------------------------------------------------------------ #
    def _clean_line(self, raw_line: str) -> str:
        """Enlève les commentaires et les espaces superflus."""
        line = raw_line.split("#")[0].strip()
        return line

    def _parse_zone_metadata(self, raw_val: str) -> dict[str, str | int]:
        """Extrait et valide les métadonnées de zone entre crochets [...]."""
        metadata: dict[str, str | int] = {
            "zone": "normal",
            "color": "none",
            "max_drones": 1,
        }

        match = re.search(r"\[(.*?)\]", raw_val)
        if not match:
            return metadata

        content = match.group(1).strip()
        if not content:
            return metadata

        tags = re.findall(r"(\w+)=([^\s,]*)", content)
        for key, value in tags:
            if key == "zone":
                if value not in VALID_ZONE_TYPES:
                    raise InvalidConfigError(
                        f"Type de zone invalide '{value}'. "
                        f"Valeurs autorisées : {sorted(VALID_ZONE_TYPES)}"
                    )
                metadata["zone"] = value
            elif key == "color":
                metadata["color"] = value
            elif key == "max_drones":
                if not value.isdigit() or int(value) < 1:
                    raise InvalidConfigError(
                        "max_drones doit être un "
                        f"entier positif, reçu '{value}'"
                    )
                metadata["max_drones"] = int(value)
            else:
                raise InvalidConfigError(
                    f"Clé de métadonnée inconnue : '{key}'"
                    )

        return metadata

    def _parse_zone(self, raw_val: str, key_type: str) -> Zone:
        """Parse une ligne de définition de zone."""
        clean_val = raw_val.split("[")[0].strip()
        tokens = clean_val.split()

        if len(tokens) < 3:
            raise InvalidConfigError(
                "Ligne de zone incomplète : "
                f"'{raw_val}'. Format requis: Nom X Y"
            )

        name = tokens[0]
        if "-" in name:
            raise InvalidConfigError(
                f"Le nom de zone '{name}' contient un "
                "tiret ('-'), ce qui est interdit."
            )

        try:
            x = int(tokens[1])
            y = int(tokens[2])
        except ValueError:
            raise InvalidConfigError(
                "Les coordonnées doivent être des "
                f"entiers : '{tokens[1]} {tokens[2]}'"
            )

        meta = self._parse_zone_metadata(raw_val)

        return Zone(
            name=name,
            coordinates=(x, y),
            zone_type=str(meta["zone"]),
            color=str(meta["color"]),
            max_drones=int(meta["max_drones"]),
        )

    def _parse_connection(self, raw_val: str) -> Connection:
        """
        Parse une ligne 'connection: zoneA-zoneB [max_link_capacity=N]'.
        """
        match = re.search(r"\[(.*?)\]", raw_val)
        meta_content = match.group(1) if match else ""

        max_capacity = 1
        if meta_content:
            cap_match = re.search(r"max_link_capacity=(\d+)", meta_content)
            if cap_match:
                max_capacity = int(cap_match.group(1))
                if max_capacity < 1:
                    raise InvalidConfigError(
                        "max_link_capacity doit être un entier >= 1."
                    )

        connection_part = raw_val.split("[")[0].strip()
        parts = connection_part.split("-")

        if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
            raise InvalidConfigError(
                f"Format de connexion invalide : '{raw_val}'. "
                f"Format attendu: connection: zoneA-zoneB"
            )

        a, b = parts[0].strip(), parts[1].strip()
        if a == b:
            raise InvalidConfigError(
                f"Connexion circulaire interdite sur la zone '{a}'."
            )

        return Connection(zone_a=a, zone_b=b, max_link_capacity=max_capacity)

    # ------------------------------------------------------------------ #
    # Parsing principal
    # ------------------------------------------------------------------ #
    def _parse(self) -> None:
        """Lit et remplit les structures de données en une seule passe."""
        all_zones: dict[str, Zone] = {}
        seen_connections: set[tuple[str, str]] = set()

        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except OSError as e:
            raise InvalidConfigError(f"Impossible de lire le fichier : {e}")

        for line_num, raw_line in enumerate(lines, start=1):
            line = self._clean_line(raw_line)
            if not line:
                continue

            if ":" not in line:
                raise InvalidConfigError(
                    f"Ligne {line_num} synthaxiquement "
                    f"invalide (manque ':') : '{line}'"
                )

            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip()

            if key == "nb_drones":
                try:
                    self.nb_drones = int(val)
                    if self.nb_drones < 1:
                        raise ValueError
                except ValueError:
                    raise InvalidConfigError(
                        f"Ligne {line_num}: nb_drones "
                        f"doit être un entier >= 1, reçu '{val}'"
                    )

            elif key in ("start_hub", "end_hub", "hub"):
                zone = self._parse_zone(val, key)
                if zone.name in all_zones:
                    raise InvalidConfigError(
                        f"Ligne {line_num}: Nom de "
                        f"zone en double '{zone.name}'"
                    )
                all_zones[zone.name] = zone

                if key == "start_hub":
                    if self.start_hub is not None:
                        raise InvalidConfigError(
                            "Un seul start_hub est autorisé."
                            )
                    self.start_hub = zone
                elif key == "end_hub":
                    if self.end_hub is not None:
                        raise InvalidConfigError(
                            "Un seul end_hub est autorisé."
                            )
                    self.end_hub = zone
                else:
                    self.hubs[zone.name] = zone

            elif key == "connection":
                conn = self._parse_connection(val)
                pair = (
                    min(conn.zone_a, conn.zone_b),
                    max(conn.zone_a, conn.zone_b),
                )
                if pair in seen_connections:
                    raise InvalidConfigError(
                        f"Ligne {line_num}: Connexion en double "
                        f"entre '{conn.zone_a}' et '{conn.zone_b}'"
                    )
                seen_connections.add(pair)
                self.connections.append(conn)

            else:
                raise InvalidConfigError(
                    f"Ligne {line_num}: Clé inconnue ou non gérée '{key}'"
                )

    # ------------------------------------------------------------------ #
    # Validation finale
    # ------------------------------------------------------------------ #
    def validate(self) -> None:
        """Vérifie la cohérence globale du graphe."""
        if self.nb_drones < 1:
            raise InvalidConfigError("Nombre de drones manquant ou invalide.")

        if self.start_hub is None:
            raise InvalidConfigError("Aucune zone 'start_hub' définie.")

        if self.end_hub is None:
            raise InvalidConfigError("Aucune zone 'end_hub' définie.")

        if self.start_hub.zone_type == "blocked":
            raise InvalidConfigError(
                "La zone start_hub ne peut pas être 'blocked'."
                )

        if self.end_hub.zone_type == "blocked":
            raise InvalidConfigError(
                "La zone end_hub ne peut pas être 'blocked'."
                )

        known_zones = {
            self.start_hub.name,
            self.end_hub.name,
            *self.hubs.keys(),
        }

        for conn in self.connections:
            if conn.zone_a not in known_zones:
                raise InvalidConfigError(
                    "La connexion référence une zone "
                    f"inconnue '{conn.zone_a}'."
                )
            if conn.zone_b not in known_zones:
                raise InvalidConfigError(
                    "La connexion référence une zone "
                    f"inconnue '{conn.zone_b}'."
                )

    # ------------------------------------------------------------------ #
    # Accesseurs de compatibilité avec le reste du projet
    # ------------------------------------------------------------------ #
    def get_zones(self, key_filter: str) -> list[Zone]:
        """Retourne les zones selon le type demandé."""
        if key_filter == "start_hub":
            return [self.start_hub] if self.start_hub else []
        if key_filter == "end_hub":
            return [self.end_hub] if self.end_hub else []
        if key_filter == "hub":
            return list(self.hubs.values())
        return []

    def get_connections(self) -> list[Connection]:
        """Retourne toutes les connexions."""
        return self.connections

    def get_nbr_drones(self) -> int:
        """Retourne le nombre de drones."""
        return self.nb_drones
