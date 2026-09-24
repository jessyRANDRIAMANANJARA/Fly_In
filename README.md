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

```shell
$> make lint
```

---

## IN-OUT FILE

Example of input and output file with program running:

input file:

```txt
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

output file:

```shell
$> make run MAP=/maps/easy/test_input_easy.txt
.venv/bin/python astar.py maps/easy/01_linear_path.txt
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```

---

## ALGORITHME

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
