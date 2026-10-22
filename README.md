 *This project has been created as part of the 42 curriculum by hrandri2.*

## **Fly In**

---

<br>
<div align="center">
  <img src="https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExc2I2a204dDB4dXE1cTB0cnp6Z2FidXhhZXk4N3N6aXhiZTF0cmwwOSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/3ohhwC5Ta7Tx2Ba024/giphy.gif"/>
</div>
<br>

---

## DESCRIPTION

**Fly-in** is an efficient multi-drone routing system that navigates multiple autonomous drones through a connected network of zones. The system optimizes drone paths to minimize simulation turns while respecting strict movement and capacity constraints.

### PROJECT GOAL

Design and implement a pathfinding algorithm that routes a fleet of drones from a central hub to a target location in the minimum number of simulation turns. The solution must handle:

- **Multiple drones**: Simultaneous pathfinding for many agents
- **Complex topologies**: Various zone types with different movement costs
- **Capacity constraints**: Zone occupancy limits and connection bandwidths
- **Movement rules**: Normal zones, restricted zones (2 turns), blocked zones, and priority zones
- **Conflict avoidance**: Prevent drone collisions while maximizing throughput

---

## INSTRUCTIONS

Instruction about how to run the program,
Firstly, we need to create a virtual environment to isolate the project.
Run this command line:

```shell
$> make venv
```

Then, run the program properly with this command to execute the default map who is *maps/easy/01_linear_path.txt*

```shell
$> make run # or $> make
```

Or this command to test with another map:

```shell
$> make run MAP=<your_map.txt>
```

### Testing & Validation

#### Run Linting (flake8 + mypy)

```bash
make lint
```

#### Run Strict Type Checking

```bash
make lint-strict
```

#### Clean Cache Files

```bash
make clean
```

#### Full Reset

```bash
make fclean
```

---

## IN-OUT FILE

Example of input and output file with program running:

input file:

```sh
# file-path: /maps/easy/test_input_easy.txt  (example)
# this line is ignored by the program parser
nb_drones: 2
start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [color=blue max_drones=2]
hub: waypoint2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-waypoint1
connection: waypoint1-waypoint2 [max_link_capacity=2]
connection: waypoint2-goal
```

**Metadata Tags**:

- `zone=<type>`: Zone type (normal, blocked, restricted, priority)
- `color=<value>`: Visual color
- `max_drones=<int>`: Maximum simultaneous drones (default 1)


output file:

```sh
$> make run MAP=/maps/easy/test_input_easy.txt
.venv/bin/python astar.py maps/easy/01_linear_path.txt
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```

---

## ALGORITHME

### Algorithms Implemented

#### 1. **Spatio-Temporal A***

- State space: (zone, turn, visited_zones_bitmask)
- Heuristic: Euclidean distance to goal
- Tiebreaker: Capacity penalty (prefers less-used zones)
- Complexity: O(n x m x t x 2^n) where n=zones, m=edges, t=turns

#### 2. **Prioritized Planning**

- Routes drones sequentially by ID
- Each drone sees reservations of previously routed drones
- Ensures conflict-free solutions
- Adapts to map topology

#### 3. **Reservation Table**

- Tracks zone occupancy per turn
- Tracks connection usage per turn
- Prevents directional swaps (marche arrière)
- O(1) lookups for capacity checks

### Design Decisions

1. **Spatio-Temporal A***:
   - State includes turn to prevent cycles
   - Visited zone bitmask prevents backtracking per drone
   - Capacity penalty enables adaptive pathfinding

2. **Prioritized Planning**:
   - Deterministic (no randomization)
   - Scalable to large drone fleets
   - Respects all constraints

3. **Zone Types**:
   - **Normal** (1 turn): Standard movement
   - **Restricted** (2 turns): Sensitive zones (occupies connection turn 1, arrives turn 2)
   - **Priority** (1 turn, preferred): Routes prefer these zones
   - **Blocked** (inaccessible): No drones allowed

## Example

### Input (Map File)

```sh
nb_drones: 3

start_hub: start 0 0 [color=green]
end_hub: goal 5 5 [color=yellow]

hub: mid 2 2 [zone=normal color=blue]
hub: alt 4 2 [zone=priority color=green]

connection: start-mid
connection: start-alt
connection: mid-goal
connection: alt-goal
```

### Output (Simulation Trace)

```sh
D1-mid D2-alt D3-mid
D1-goal D2-goal D3-goal
```

---

## VISUALISATION

For the *VIsualisation* part, I used **Tkinter**

---

## RESOURCES

### Web

- <http://act.cs.brown.edu/mapfast.html>
- <http://en.wikipedia.org/wiki/Multi-agent_pathfinding>
- <https://www.delftstack.com/howto/python/extract-substring-from-a-string-in-python/#extract-substring-using-the-slice-constructor-in-python>
- <https://dl.acm.org/doi/10.1145/3669663>
- <https://dl.acm.org/doi/fullHtml/10.1145/3689299.3689307#1>
- <https://www.geeksforgeeks.org/python/defaultdict-in-python/>
- <http://geeksforgeeks.org/python/introduction-to-tkinter/>
- <https://www.geeksforgeeks.org/python/python-gui-tkinter/>

### Tuto

- <https://www.youtube.com/watch?v=UeZR3IzVbwM>

## AI Tool Usage

**AI** was used to:

1. **Architecture Design**:
   - Structured modular design with clear separation of concerns
   - OOP refactoring
   - Type-safe API design with property decorators

2. **Algorithm Optimization**:
   - Spatio-temporal state representation
   - Capacity penalty calculation for tie-breaking
   - Path reconstruction and serialization

3. **Code Quality**:
   - Type hint annotations throughout
   - Error handling with line-specific reporting
   - Makefile configuration for linting

4. **Testing & Validation**:
   - Zone and connection validation logic
   - Performance benchmarking setup
