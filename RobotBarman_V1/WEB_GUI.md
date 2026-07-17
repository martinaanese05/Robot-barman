# Robot Barman - Web GUI

The interface is now the HTML console (`web/index.html`), served locally by a
tiny Python web server (`web/server.py`). It runs **100% offline** on
`127.0.0.1` and uses **only the Python standard library** - nothing is
downloaded and nothing leaves your machine.

## Run it

```bash
python main.py
```

Your browser opens at `http://127.0.0.1:8770/`. Stop with `Ctrl+C`.

- **Operator Console** - drag mode, gripper, teach/record the 21 workflow
  points, manage bottles & drinks, E-stop, live status, incoming orders.
- **Customer Display** - preset menu or build-your-own, then a live
  preparation screen. Use **"Open customer display on a second screen"** to pop
  it out onto an external monitor.

## What changed vs. before

- **Only the GUI changed.** All working code is untouched:
  `robot/`, `logic/`, `data/`, `config.py`, `dobot_api.py`.
- The old PyQt5 GUI still works: `python main_qt.py`.
- The web server calls your existing `SetupController`, `DobotRobot` and
  `DrinkExecutor`. Recording a point reads real robot angles; ordering a drink
  runs the real 5-phase `DrinkExecutor`.
- On startup the server auto-loads your most recent saved setup (if any) and
  tries to connect to the arm at `config.DOBOT_IP`. The operator sidebar has
  **Load setup** (import a previous one), **New setup** (start a fresh empty
  one), and **Save setup**.

## Setups library

Every setup is saved in its own folder under `~/robot_barman_data/setups/`,
named by date/time (e.g. `2026-06-10_14-04-12_setup/`), each containing
`bottles`, `drinks` and `points` as both `.json` and `.csv`. Use **Save setup**
to snapshot the current configuration and **Load setup** to import any previous
one (the picker shows the date and a quick summary of each).

## No robot connected?

Everything except live arm motion still works - you can configure bottles,
drinks and points, and the customer screen plays a **demo preview** of an order
(clearly labelled) so you can show the flow without the hardware.
