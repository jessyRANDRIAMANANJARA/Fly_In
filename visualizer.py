"""Simulateur graphique tkinter moderne et attractif pour Fly-in.

Affiche le réseau de zones, les connexions avec leurs capacités,
une grille spatiale pour évaluer les distances,
et le déplacement des drones tour par tour.
"""

from __future__ import annotations

import math
import tkinter as tk
from collections import defaultdict
from typing import Any

from parser import ConfigParser, Zone

# Palette de couleurs élégantes pour les drones
DRONE_COLORS: list[str] = [
    "#e74c3c",  # Rouge Corail
    "#2ecc71",  # Vert Émeraude
    "#f1c40f",  # Jaune Tournesol
    "#3498db",  # Bleu
    "#e67e22",  # Orange
    "#9b59b6",  # Violet
    "#1abc9c",  # Cyan
    "#e84393",  # Rose
    "#27ae60",  # Vert Foncé
    "#fd79a8",  # Rose Bonbon
    "#00cec9",  # Turquoise
    "#a29bfe",  # Lavande
    "#d63031",  # Rouge Brique
    "#6c5ce7",  # Violet Roi
    "#00b894",  # Mint
    "#fdcb6e",  # Or
]

# Couleurs d'interface et de zones
BG_CANVAS = "#f4f6f9"
GRID_COLOR = "#e1e8ed"
CONNECTION_COLOR = "#8c9ba5"
ZONE_FILL_DEFAULT = "#ffffff"
ZONE_FILL_BLOCKED = "#4a5568"
ZONE_OUTLINE_BLOCKED = "#e53e3e"
ZONE_OUTLINE_RESTRICTED = "#d69e2e"
ZONE_OUTLINE_PRIORITY = "#38a169"


class Visualizer:
    """Interface graphique tkinter améliorée pour Fly-in."""

    def __init__(
        self,
        parser: ConfigParser,
        paths: list[list[tuple[str, int]]],
        turn_lines: dict[int, str] | None = None,
        scale: float = 150.0,
        drone_radius: int = 10,
        zone_radius: int = 22,
    ) -> None:
        self.parser = parser
        self.paths = paths
        self.turn_lines: dict[int, str] = (
            turn_lines if turn_lines is not None else {}
        )
        self.target_scale = scale
        self.drone_radius = drone_radius
        self.zone_radius = zone_radius

        # Indexation des zones
        self.zones: dict[str, Zone] = {}
        for key in ("start_hub", "hub", "end_hub"):
            for z in parser.get_zones(key):
                self.zones[z.name] = z

        self.connections = parser.get_connections()
        self.nbr_drones = parser.get_nbr_drones()

        self.timelines: list[dict[int, tuple[str, str | None]]] = []
        self._build_timelines()

        self.max_turn = max(
            (max(tl.keys()) for tl in self.timelines if tl),
            default=0,
        )
        self.current_turn = 0

        # Calcul des bornes et échelle spatiale
        xs = [z.coordinates[0] for z in self.zones.values()]
        ys = [z.coordinates[1] for z in self.zones.values()]
        self.min_x, self.max_x = min(xs), max(xs)
        self.min_y, self.max_y = min(ys), max(ys)

        self._compute_adaptive_scale()

        # Fenêtre principale
        self.root = tk.Tk()
        self.root.title("Fly-in — Visualiseur de Simulation Dynamic")
        self.root.configure(bg="#edf2f7")

        # Barre supérieure : Légende & Statuts
        self._create_header_panel()

        # Canvas principal
        self.canvas = tk.Canvas(
            self.root,
            width=int(self.width),
            height=int(self.height),
            bg=BG_CANVAS,
            highlightthickness=1,
            highlightbackground="#cbd5e0",
        )
        self.canvas.pack(padx=15, pady=10)

        # Panneau de contrôle bas
        self._create_control_panel()

        self.playing = False
        self.after_id: str | None = None

    def _create_header_panel(self) -> None:
        """Crée la barre supérieure avec statistiques et légende."""
        header_frame = tk.Frame(self.root, bg="#edf2f7")
        header_frame.pack(fill=tk.X, padx=15, pady=(10, 0))

        # Statistiques
        stats_frame = tk.Frame(header_frame, bg="#edf2f7")
        stats_frame.pack(side=tk.LEFT)

        self.turn_label = tk.Label(
            stats_frame,
            text=f"Tour: 0 / {self.max_turn}",
            font=("Segoe UI", 12, "bold"),
            bg="#edf2f7",
            fg="#2d3748",
        )
        self.turn_label.pack(side=tk.LEFT, padx=(0, 15))

        self.active_drones_label = tk.Label(
            stats_frame,
            text=f"En vol: 0 | Arrivés: 0 / {self.nbr_drones}",
            font=("Segoe UI", 10),
            bg="#edf2f7",
            fg="#4a5568",
        )
        self.active_drones_label.pack(side=tk.LEFT)

        # Légende
        legend_frame = tk.Frame(header_frame, bg="#edf2f7")
        legend_frame.pack(side=tk.RIGHT)

        items = [
            ("Normal", "#cbd5e0", "solid"),
            ("Priority (-0.2 cost)", ZONE_OUTLINE_PRIORITY, "solid"),
            ("Restricted (2 turns)", ZONE_OUTLINE_RESTRICTED, "dashed"),
            ("Blocked", ZONE_OUTLINE_BLOCKED, "solid"),
        ]

        for label, color, style in items:
            item_box = tk.Frame(legend_frame, bg="#edf2f7")
            item_box.pack(side=tk.LEFT, padx=6)

            indicator = tk.Canvas(
                item_box,
                width=14,
                height=14,
                bg="#edf2f7",
                highlightthickness=0,
            )
            indicator.pack(side=tk.LEFT, padx=(0, 3))
            if style == "dashed":
                indicator.create_rectangle(
                    1, 1, 13, 13, outline=color, width=2, dash=(2, 2)
                )
            else:
                indicator.create_rectangle(
                    1, 1, 13, 13, outline=color, width=2
                )

            tk.Label(
                item_box,
                text=label,
                font=("Segoe UI", 8),
                bg="#edf2f7",
                fg="#4a5568",
            ).pack(side=tk.LEFT)

    def _create_control_panel(self) -> None:
        """Crée le panneau avec boutons et slider de vitesse."""
        control_frame = tk.Frame(self.root, bg="#edf2f7")
        control_frame.pack(fill=tk.X, padx=15, pady=(5, 10))

        btn_style: dict[str, Any] = {
            "font": ("Segoe UI", 9, "bold"),
            "bg": "#ffffff",
            "fg": "#2d3748",
            "activebackground": "#e2e8f0",
            "relief": "flat",
            "bd": 1,
            "width": 7,
        }

        self.play_button = tk.Button(
            control_frame, text="▶ Play", command=self.play, **btn_style
        )
        self.play_button.pack(side=tk.LEFT, padx=3)

        self.pause_button = tk.Button(
            control_frame, text="⏸ Pause", command=self.pause, **btn_style
        )
        self.pause_button.pack(side=tk.LEFT, padx=3)

        self.next_button = tk.Button(
            control_frame, text="⏭ Next", command=self.next_turn, **btn_style
        )
        self.next_button.pack(side=tk.LEFT, padx=3)

        self.reset_button = tk.Button(
            control_frame, text="🔄 Reset", command=self.reset, **btn_style
        )
        self.reset_button.pack(side=tk.LEFT, padx=3)

        # Contrôleur de vitesse
        speed_frame = tk.Frame(control_frame, bg="#edf2f7")
        speed_frame.pack(side=tk.RIGHT)

        tk.Label(
            speed_frame,
            text="Vitesse (ms/tour):",
            font=("Segoe UI", 9),
            bg="#edf2f7",
            fg="#4a5568",
        ).pack(side=tk.LEFT, padx=5)

        self.speed_var = tk.IntVar(value=800)
        self.speed_slider = tk.Scale(
            speed_frame,
            from_=50,
            to=1200,
            orient=tk.HORIZONTAL,
            variable=self.speed_var,
            length=180,
            bg="#edf2f7",
            highlightthickness=0,
            troughcolor="#cbd5e0",
        )
        self.speed_slider.pack(side=tk.LEFT, padx=5)

    def _compute_adaptive_scale(self) -> None:
        """Ajuste dynamiquement l'échelle pour espacer visiblement les hubs."""
        margin = 80
        span_x = max(self.max_x - self.min_x, 1)
        span_y = max(self.max_y - self.min_y, 1)

        min_desired_distance = 95.0
        calculated_scale = max(self.target_scale, min_desired_distance)

        raw_w = span_x * calculated_scale + 2 * margin
        raw_h = span_y * calculated_scale + 2 * margin

        max_w, max_h = 1900, 900

        if raw_w <= max_w and raw_h <= max_h:
            self.effective_scale = calculated_scale
            self.width = max(raw_w, 500)
            self.height = max(raw_h, 200)
        else:
            self.effective_scale = min(
                (max_w - 2 * margin) / span_x,
                (max_h - 2 * margin) / span_y,
            )
            self.effective_scale = max(self.effective_scale, 45.0)
            self.width = max_w
            self.height = max_h

        self.margin = margin

    def _to_screen(self, x: float, y: float) -> tuple[float, float]:
        """Convertit (x, y) monde en (px, py) écran."""
        px = self.margin + (x - self.min_x) * self.effective_scale
        py = (
            self.height
            - self.margin
            - (y - self.min_y) * self.effective_scale
        )
        return px, py

    def _color_to_hex(self, color: str) -> str:
        """Convertit les noms de couleurs personnalisées avec sécurité."""
        if not color or color == "none":
            return ZONE_FILL_DEFAULT

        custom_colors: dict[str, str] = {
            "rainbow": "#a29bfe",
            "crimson": "#dc143c",
            "darkred": "#8b0000",
            "gold": "#f1c40f",
            "violet": "#9b59b6",
        }

        color_lower = color.lower()
        if color_lower in custom_colors:
            return custom_colors[color_lower]

        try:
            self.root.winfo_rgb(color)
            return color
        except (tk.TclError, AttributeError):
            return ZONE_FILL_DEFAULT

    def _build_timelines(self) -> None:
        """Reconstruit la position de chaque drone à chaque tour."""
        for path in self.paths:
            timeline: dict[int, tuple[str, str | None]] = {}
            if not path:
                self.timelines.append(timeline)
                continue

            start_zone, start_turn = path[0]
            timeline[start_turn] = (start_zone, None)

            for i in range(len(path) - 1):
                a, ta = path[i]
                b, tb = path[i + 1]
                delta = tb - ta

                if a == b or delta == 1:
                    timeline[tb] = (b, None)
                elif delta == 2:
                    timeline[ta + 1] = (b, a)
                    timeline[tb] = (b, None)

            self.timelines.append(timeline)

    def _draw_background_grid(self) -> None:
        """Dessine une grille de coordonnées discrète."""
        grid_step = int(self.effective_scale)
        if grid_step < 20:
            return

        for x in range(0, int(self.width), grid_step):
            self.canvas.create_line(
                x, 0, x, self.height, fill=GRID_COLOR, width=1
            )

        for y in range(0, int(self.height), grid_step):
            self.canvas.create_line(
                0, y, self.width, y, fill=GRID_COLOR, width=1
            )

    def _draw_zones_and_connections(self) -> None:
        """Dessine les liaisons, leurs capacités et les hubs."""
        self.canvas.delete("all")
        self._draw_background_grid()

        # 1. Dessin des Connexions
        for c in self.connections:
            za = self.zones[c.zone_a]
            zb = self.zones[c.zone_b]
            x1, y1 = self._to_screen(*za.coordinates)
            x2, y2 = self._to_screen(*zb.coordinates)

            # Ligne de connexion
            self.canvas.create_line(
                x1, y1, x2, y2, fill=CONNECTION_COLOR, width=3
            )

            # Badge de capacité du lien
            mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
            cap_text = f"c:{c.max_link_capacity}"

            self.canvas.create_rectangle(
                mid_x - 10,
                mid_y - 5,
                mid_x + 10,
                mid_y + 5,
                fill="#ffffff",
                outline=CONNECTION_COLOR,
                width=1,
            )
            self.canvas.create_text(
                mid_x,
                mid_y,
                text=cap_text,
                font=("Segoe UI", 7, "bold"),
                fill="#4a5568",
            )

        # 2. Dessin des Zones (Hubs)
        for name, z in self.zones.items():
            x, y = self._to_screen(*z.coordinates)

            fill_color = self._color_to_hex(z.color)
            outline_color = "#2d3748"
            width = 2
            dash: tuple[int, int] | None = None

            if z.zone_type == "blocked":
                fill_color = ZONE_FILL_BLOCKED
                outline_color = ZONE_OUTLINE_BLOCKED
                width = 3
            elif z.zone_type == "restricted":
                outline_color = ZONE_OUTLINE_RESTRICTED
                width = 3
                dash = (4, 3)
            elif z.zone_type == "priority":
                outline_color = ZONE_OUTLINE_PRIORITY
                width = 4

            # Ombre portée
            self.canvas.create_oval(
                x - self.zone_radius + 2,
                y - self.zone_radius + 2,
                x + self.zone_radius + 2,
                y + self.zone_radius + 2,
                fill="#cbd5e0",
                outline="",
            )

            # Cercle principal
            oval_opts: dict[str, Any] = {
                "fill": fill_color,
                "outline": outline_color,
                "width": width,
            }
            if dash is not None:
                oval_opts["dash"] = dash

            self.canvas.create_oval(
                x - self.zone_radius,
                y - self.zone_radius,
                x + self.zone_radius,
                y + self.zone_radius,
                **oval_opts,
            )

            # Nom du Hub
            self.canvas.create_text(
                x,
                y - self.zone_radius - 6,
                text=name,
                font=("Segoe UI", 6, "bold"),
                fill="#1a202c",
            )

            # Badge Capacité de Zone
            if z.name in ("start", "goal"):
                cap_label = "∞"
                self.canvas.create_rectangle(
                    x - 10,
                    y + self.zone_radius,
                    x + 10,
                    y + self.zone_radius + 8,
                    fill="#ffffff",
                    outline="#a0aec0",
                )
                self.canvas.create_text(
                    x,
                    y + self.zone_radius + 5,
                    text=cap_label,
                    font=("Segoe UI", 8, "bold"),
                    fill="#4a5568",
                )
            else:
                cap_label = f"max:{z.max_drones}"
                self.canvas.create_rectangle(
                    x - 13,
                    y + self.zone_radius,
                    x + 13,
                    y + self.zone_radius + 8,
                    fill="#ffffff",
                    outline="#a0aec0",
                )
                self.canvas.create_text(
                    x,
                    y + self.zone_radius + 4,
                    text=cap_label,
                    font=("Segoe UI", 5, "bold"),
                    fill="#4a5568",
                )

    def _find_position(
        self, timeline: dict[int, tuple[str, str | None]], turn: int
    ) -> tuple[str, str | None]:
        """Trouve la zone ou la position de survol du drone au tour t."""
        if turn in timeline:
            return timeline[turn]

        prev_turns = [t for t in timeline if t <= turn]
        if prev_turns:
            return timeline[max(prev_turns)]

        start_zone = self.paths[0][0][0] if self.paths else ""
        return (start_zone, None)

    def _draw_drones(self, turn: int) -> None:
        """Dessine les drones avec dispersion pour une visibilité claire."""
        occupancy: dict[
            tuple[str, str | None], list[int]
        ] = defaultdict(list)

        for drone_idx, timeline in enumerate(self.timelines):
            pos = self._find_position(timeline, turn)
            occupancy[pos].append(drone_idx)

        active_count = 0
        delivered_count = 0
        goal_name = self.parser.get_zones("end_hub")[0].name

        for (zone_name, from_zone), drone_list in occupancy.items():
            count = len(drone_list)

            if zone_name == goal_name and from_zone is None:
                delivered_count += count
            else:
                active_count += count

            for i, drone_idx in enumerate(drone_list):
                drone_id = drone_idx + 1
                color = DRONE_COLORS[drone_idx % len(DRONE_COLORS)]

                if from_zone is None:
                    z = self.zones[zone_name]
                    base_x, base_y = self._to_screen(*z.coordinates)

                    if count == 1:
                        x, y = base_x, base_y
                    else:
                        radius = min(16.0, 8.0 + count * 2.0)
                        angle = (2 * math.pi * i) / count
                        x = base_x + radius * math.cos(angle)
                        y = base_y + radius * math.sin(angle)

                else:
                    za = self.zones[from_zone]
                    zb = self.zones[zone_name]
                    x1, y1 = self._to_screen(*za.coordinates)
                    x2, y2 = self._to_screen(*zb.coordinates)

                    mid_x = (x1 + x2) / 2.0
                    mid_y = (y1 + y2) / 2.0

                    if count == 1:
                        x, y = mid_x, mid_y
                    else:
                        dx, dy = x2 - x1, y2 - y1
                        length = math.hypot(dx, dy) or 1.0
                        nx, ny = -dy / length, dx / length
                        offset = (i - (count - 1) / 2.0) * (
                            self.drone_radius * 2.3
                        )
                        x = mid_x + nx * offset
                        y = mid_y + ny * offset

                    self.canvas.create_oval(
                        x - self.drone_radius - 3,
                        y - self.drone_radius - 3,
                        x + self.drone_radius + 3,
                        y + self.drone_radius + 3,
                        outline=color,
                        width=2,
                        dash=(3, 2),
                    )

                # Corps du drone
                self.canvas.create_oval(
                    x - self.drone_radius,
                    y - self.drone_radius,
                    x + self.drone_radius,
                    y + self.drone_radius,
                    fill=color,
                    outline="#ffffff",
                    width=2,
                )

                # Étiquette ID
                self.canvas.create_text(
                    x,
                    y,
                    text=f"D{drone_id}",
                    font=("Segoe UI", 6, "bold"),
                    fill="#ffffff",
                )

        self.active_drones_label.config(
            text=f"En vol: {active_count} | "
            f"Arrivés: {delivered_count} / {self.nbr_drones}"
        )

    def refresh(self) -> None:
        """Redessine l'ensemble des éléments."""
        self._draw_zones_and_connections()
        self._draw_drones(self.current_turn)
        self.turn_label.config(
            text=f"Tour: {self.current_turn} / {self.max_turn}"
        )

    def next_turn(self) -> None:
        """Avance le simulateur d'un tour."""
        if self.current_turn < self.max_turn:
            self.current_turn += 1
            self.refresh()

            if self.current_turn in self.turn_lines:
                print(self.turn_lines[self.current_turn], flush=True)

    def play(self) -> None:
        """Lance l'animation."""
        if self.playing:
            return
        self.playing = True
        self._step_auto()

    def _step_auto(self) -> None:
        """Étape d'animation récursive."""
        if not self.playing:
            return
        if self.current_turn >= self.max_turn:
            self.playing = False
            return
        self.next_turn()
        delay = self.speed_var.get()
        self.after_id = self.root.after(delay, self._step_auto)

    def pause(self) -> None:
        """Mise en pause."""
        self.playing = False
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def reset(self) -> None:
        """Réinitialise au tour 0."""
        self.pause()
        self.current_turn = 0
        self.refresh()

    def run(self) -> None:
        """Affiche et lance la boucle Tkinter."""
        self.refresh()
        self.root.mainloop()
