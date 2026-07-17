"""
Robot Barman - Local Web GUI server.

A small, dependency-free (standard library only) HTTP server that serves the
HTML operator/customer interface and exposes a JSON API. Every API endpoint
calls the EXISTING backend (SetupController, DrinkExecutor, DobotRobot) - none
of the working code is modified.

Runs entirely offline on http://127.0.0.1:<port>.

Start it with:  python main.py
"""

import os
import sys
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Make sure the project root is importable no matter where we are launched from.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import config
from logic.setup_controller import SetupController
from data.models import Drink, Ingredient
from logic.drink_executor import execute_drink_from_ui

# Robot is optional - the GUI must work for configuration even with no arm.
try:
    from robot.dobot_cr5 import DobotRobot, DOBOT_AVAILABLE
except Exception:
    DobotRobot = None
    DOBOT_AVAILABLE = False

HERE = os.path.dirname(os.path.abspath(__file__))
INDEX_PATH = os.path.join(HERE, "index.html")


# ---------------------------------------------------------------------------
# Live log buffer - captures everything printed (robot + executor + events) so
# the Supervisor terminal can stream it.
# ---------------------------------------------------------------------------
class LogBuffer:
    def __init__(self, maxlines=600):
        self.lines = []          # list of (idx, text)
        self.n = 0
        self.max = maxlines
        self.lock = threading.Lock()

    def add(self, text):
        for raw in str(text).split("\n"):
            line = raw.rstrip()
            if line == "":
                continue
            with self.lock:
                self.n += 1
                self.lines.append((self.n, line))
                if len(self.lines) > self.max:
                    self.lines = self.lines[-self.max:]

    def since(self, after):
        with self.lock:
            out = [{"i": i, "t": t} for (i, t) in self.lines if i > after]
            return out, self.n


LOG = LogBuffer()


class _Tee:
    """Mirror a stream to the real stream and the LogBuffer."""
    def __init__(self, real):
        self._real = real

    def write(self, s):
        try:
            self._real.write(s)
        except Exception:
            pass
        try:
            LOG.add(s)
        except Exception:
            pass

    def flush(self):
        try:
            self._real.flush()
        except Exception:
            pass


sys.stdout = _Tee(sys.__stdout__)
sys.stderr = _Tee(sys.__stderr__)


def logline(msg):
    """Emit a line to console + supervisor terminal."""
    print(msg)

# ---------------------------------------------------------------------------
# Point grouping (presentation only - mirrors the workflow groups the old UI
# used; the canonical point names come straight from SetupController).
# ---------------------------------------------------------------------------
POINT_GROUPS = [
    ("Home position", ["Home Position"]),
    ("Start position", ["Start - Point 1", "Start - Point 2"]),
    ("Pick up glass", ["Glass - Approach", "Glass - Grasp (gripper closes)", "Glass - Lift",
                       "Glass - Move to Table", "Glass - Place Down"]),
    ("Safe point", ["Safe Point"]),
    ("Serve & return home", ["Serve - Grasp Glass", "Serve - Move to Customer",
                             "Serve - Place Glass (gripper opens)", "Return - Home Position"]),
]


def _group_for(point_name):
    if point_name.startswith("Bottle "):
        return "Bottle stations"
    for group, members in POINT_GROUPS:
        if point_name in members:
            return group
    return "Other"


# ---------------------------------------------------------------------------
# Application state - one controller, one (optional) robot, shared across the
# server threads. Robot access is serialised with a lock.
# ---------------------------------------------------------------------------
class App:
    def __init__(self):
        self.controller = SetupController()
        self.robot = None
        self.robot_status = "no-robot"  # no-robot | connecting | connected | offline
        self.gripper_open = False
        self.estop = False
        self.drag_mode = False
        self.orders = []  # newest first
        self.robot_lock = threading.RLock()

        # Movement timing (seconds), editable from the web Setup page.
        # Defaults come from config; kept in memory for the session.
        self.timings = {
            "move_wait": float(getattr(config, "MOVE_WAIT_TIME", 2.0)),
            "move_pause": float(getattr(config, "MOVE_PAUSE", 0.3)),
            "dispense_pause": float(getattr(config, "DISPENSE_PAUSE", 0.5)),
        }

        # Background job (drink execution / point test) status for live polling.
        self.exec_lock = threading.Lock()
        self.exec = self._idle_exec()

        self._load_latest_setup()
        self._connect_robot_async()

    # ---- exec status helpers ------------------------------------------------
    @staticmethod
    def _idle_exec():
        return {"running": False, "done": False, "success": False,
                "simulated": False, "phase": 0, "total": 6,
                "step": "", "drink": "", "log": []}

    def _set_exec(self, **kw):
        with self.exec_lock:
            self.exec.update(kw)

    def exec_snapshot(self):
        with self.exec_lock:
            e = dict(self.exec)
            e["log"] = list(self.exec["log"])[-40:]
            return e

    # ---- setup load ---------------------------------------------------------
    def _load_latest_setup(self):
        try:
            latest = self.controller.data_manager.load_latest_setup()
            if latest:
                self.controller.load_session(latest)
                print(f"[WEB] Loaded latest setup: {latest}")
            else:
                print("[WEB] No saved setup - starting with a fresh workflow.")
        except Exception as e:
            print(f"[WEB] Could not load latest setup: {e}")

    # ---- robot --------------------------------------------------------------
    def _connect_robot_async(self):
        if not DOBOT_AVAILABLE or DobotRobot is None:
            self.robot_status = "no-robot"
            print("[WEB] Dobot SDK not available - robot features disabled.")
            return
        self.robot_status = "connecting"

        def worker():
            try:
                ip = getattr(config, "DOBOT_IP", "192.168.201.1")
                port = getattr(config, "DOBOT_PORT", 29999)
                robot = DobotRobot(ip=ip, port=port)
                ok = robot.connect()
                with self.robot_lock:
                    self.robot = robot
                    self.controller.robot = robot
                    self.robot_status = "connected" if ok else "offline"
                print(f"[WEB] Robot {'connected' if ok else 'offline'} ({ip}:{port})")
            except Exception as e:
                with self.robot_lock:
                    self.robot_status = "offline"
                print(f"[WEB] Robot connection failed: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def robot_ready(self):
        return self.robot is not None and getattr(self.robot, "connected", False)

    # ---- serialisable state -------------------------------------------------
    def state(self):
        c = self.controller
        points = []
        for p in c.points:
            points.append({"name": p.name, "group": _group_for(p.name),
                           "recorded": bool(p.recorded)})
        bottles = []
        for b in sorted(c.bottles, key=lambda x: (getattr(x, "slot", 0) or 99, x.id)):
            bottles.append({"id": b.id, "name": b.name, "content": b.content,
                            "slot": getattr(b, "slot", 0),
                            "initial_volume_ml": b.initial_volume_ml,
                            "current_volume_ml": b.current_volume_ml,
                            "shots_left": int(b.current_volume_ml / config.SHOT_SIZE_ML)})
        drinks = []
        for d in c.drinks:
            drinks.append({"id": d.id, "name": d.name,
                           "ingredients": [{"bottle_id": i.bottle_id,
                                            "bottle_name": i.bottle_name,
                                            "shots": i.shots} for i in d.ingredients]})
        return {
            "robot": {"status": self.robot_status,
                      "connected": self.robot_ready(),
                      "available": bool(DOBOT_AVAILABLE)},
            "gripper_open": self.gripper_open,
            "estop": self.estop,
            "drag_mode": self.drag_mode,
            "points": points,
            "bottles": bottles,
            "drinks": drinks,
            "orders": self.orders,
            "limits": {"max_bottles": config.MAX_BOTTLES,
                       "max_ingredients": config.MAX_BOTTLES_PER_DRINK,
                       "max_shots": config.MAX_SHOTS_PER_BOTTLE,
                       "shot_ml": config.SHOT_SIZE_ML},
            "timings": dict(self.timings),
        }


APP = App()


# ---------------------------------------------------------------------------
# API actions. Each returns (payload_dict). The handler always appends the
# fresh state so the front end can re-render from a single source of truth.
# ---------------------------------------------------------------------------
def _ok(msg="", **extra):
    d = {"ok": True}
    if msg:
        d["msg"] = msg
    d.update(extra)
    return d


def _err(msg, **extra):
    d = {"ok": False, "msg": msg}
    d.update(extra)
    return d


def _require_robot():
    if APP.estop:
        return _err("estop")
    if not APP.robot_ready():
        return _err("robot-offline")
    return None


# ---- control: drag mode / gripper / points --------------------------------
def act_drag_enter(_):
    guard = _require_robot()
    if guard:
        return guard
    with APP.robot_lock:
        ok = APP.robot.enter_drag_mode()
    APP.drag_mode = bool(ok)
    return _ok("drag-on") if ok else _err("drag-fail")


def act_drag_exit(_):
    if not APP.robot_ready():
        APP.drag_mode = False
        return _err("robot-offline")
    with APP.robot_lock:
        ok = APP.robot.exit_drag_mode()
    APP.drag_mode = not ok if ok else APP.drag_mode
    APP.drag_mode = False if ok else APP.drag_mode
    return _ok("drag-off") if ok else _err("drag-fail")


def act_gripper_init(_):
    guard = _require_robot()
    if guard:
        return guard
    try:
        with APP.robot_lock:
            APP.robot._run_gripper_script("gripper_init")
        APP.gripper_open = False
        return _ok("grip-init")
    except Exception as e:
        return _err(f"grip-init-fail:{e}")


def act_gripper_toggle(_):
    guard = _require_robot()
    if guard:
        return guard
    try:
        with APP.robot_lock:
            if APP.gripper_open:
                ok = APP.robot.close_gripper()
                if ok:
                    APP.gripper_open = False
            else:
                ok = APP.robot.open_gripper()
                if ok:
                    APP.gripper_open = True
        return _ok("grip-ok", gripper_open=APP.gripper_open) if ok else _err("grip-fail")
    except Exception as e:
        return _err(f"grip-fail:{e}")


def act_record_point(body):
    name = (body or {}).get("name")
    if not name:
        return _err("need-point")
    guard = _require_robot()
    if guard:
        return guard
    with APP.robot_lock:
        angles = APP.robot.get_angles()
    if not angles or len(angles) != 6:
        return _err("read-fail")
    if APP.controller.record_point(name, list(angles)):
        return _ok("recorded", name=name, angles=[round(a, 2) for a in angles])
    return _err("record-fail")


def act_reset_point(body):
    name = (body or {}).get("name")
    if not name:
        return _err("need-point")
    APP.controller.reset_point(name)
    return _ok("reset")


def act_reset_all_points(_):
    APP.controller.reset_all_points()
    return _ok("reset-all")


def act_test_points(_):
    guard = _require_robot()
    if guard:
        return guard
    recorded = [p for p in APP.controller.points if p.recorded]
    if not recorded:
        return _err("no-points")
    if APP.exec["running"]:
        return _err("busy")

    def worker():
        APP._set_exec(**App._idle_exec())
        APP._set_exec(running=True, drink="Point test", total=len(recorded) + 2)
        log = APP.exec["log"]

        def push(m, phase=None):
            with APP.exec_lock:
                APP.exec["log"].append(m)
                APP.exec["step"] = m
                if phase is not None:
                    APP.exec["phase"] = phase
        try:
            push("Moving to HOME", 0)
            with APP.robot_lock:
                APP.robot.home()
            for i, p in enumerate(recorded, 1):
                if APP.estop:
                    push("Stopped")
                    break
                push(f"Moving to {p.name}", i)
                with APP.robot_lock:
                    APP.robot.move_to_angles(p.joints, wait_time=4)
            push("Returning HOME", len(recorded) + 1)
            with APP.robot_lock:
                APP.robot.home()
            APP._set_exec(success=True)
        except Exception as e:
            push(f"Error: {e}")
        finally:
            APP._set_exec(running=False, done=True)

    threading.Thread(target=worker, daemon=True).start()
    return _ok("test-started")


def act_estop_toggle(_):
    """Pressing E-stop now clears robot errors and re-enables the arm
    (the recovery action you do after a stop / fault)."""
    if not APP.robot_ready():
        return _err("robot-offline")
    try:
        with APP.robot_lock:
            APP.robot.clear_errors()
            dash = getattr(APP.robot, "dashboard", None)
            if dash is not None:
                dash.EnableRobot()
        APP.estop = False
        logline("[E-STOP] Errors cleared and robot re-enabled")
        return _ok("errors-cleared", estop=False)
    except Exception as e:
        return _err(f"reset-fail:{e}")


def act_home(_):
    """Move all joints to 0 (home)."""
    guard = _require_robot()
    if guard:
        return guard
    if APP.exec["running"]:
        return _err("busy")

    def worker():
        logline("[HOME] Moving all joints to 0 ...")
        try:
            with APP.robot_lock:
                ok = APP.robot.home()
            logline("[HOME] Done" if ok else "[HOME] Move failed")
        except Exception as e:
            logline(f"[HOME] Error: {e}")

    threading.Thread(target=worker, daemon=True).start()
    return _ok("homing")


# ---- bottles --------------------------------------------------------------
def act_add_bottle(body):
    body = body or {}
    name = (body.get("name") or "").strip()
    try:
        volume = float(body.get("volume", 0))
    except (TypeError, ValueError):
        return _err("bad-volume")
    try:
        slot = int(body.get("slot", 0) or 0)
    except (TypeError, ValueError):
        slot = 0
    if not name:
        return _err("need-name")
    if not APP.controller.can_add_bottle():
        return _err("max-bottles")
    if slot and any(b.slot == slot for b in APP.controller.bottles):
        return _err("slot-taken")
    if APP.controller.add_bottle(name, "", volume, slot=slot):
        return _ok("bottle-added")
    return _err("bottle-fail")


def act_remove_bottle(body):
    bid = (body or {}).get("id")
    if bid is None:
        return _err("need-bottle")
    APP.controller.remove_bottle(int(bid))
    return _ok("bottle-removed")


# ---- drinks ---------------------------------------------------------------
def _resolve_ingredients(raw):
    """Turn [{bottle_name, shots}] from the GUI into Ingredient objects."""
    out = []
    for item in raw or []:
        bname = (item.get("bottle_name") or "").strip()
        if not bname:
            continue
        bottle = next((b for b in APP.controller.bottles if b.name == bname), None)
        if not bottle:
            continue
        try:
            shots = int(item.get("shots", 1))
        except (TypeError, ValueError):
            shots = 1
        shots = max(1, min(shots, config.MAX_SHOTS_PER_BOTTLE))
        out.append(Ingredient(bottle.id, bottle.name, shots))
    return out


def act_add_drink(body):
    body = body or {}
    name = (body.get("name") or "").strip()
    if not name:
        return _err("need-name")
    ingredients = _resolve_ingredients(body.get("ingredients"))
    if not ingredients:
        return _err("need-ing")
    if APP.controller.add_drink(name, ingredients):
        return _ok("drink-added")
    return _err("drink-fail")


def act_remove_drink(body):
    did = (body or {}).get("id")
    if did is None:
        return _err("need-drink")
    APP.controller.remove_drink(int(did))
    return _ok("drink-removed")


# ---- save -----------------------------------------------------------------
def act_save(_):
    try:
        APP.controller.save_session()
        return _ok("saved")
    except Exception as e:
        return _err(f"save-fail:{e}")


# ---- customer order / execution ------------------------------------------
SIM_PHASES = ["Moving to home", "Picking up the glass", "Moving to the bottles",
              "Pouring", "Placing your drink", "Served"]


def _record_order(name, recipe, simulated):
    import datetime
    APP.orders.insert(0, {
        "name": name, "recipe": recipe, "simulated": simulated,
        "time": datetime.datetime.now().strftime("%H:%M"),
    })
    APP.orders = APP.orders[:50]


def _run_drink_real(drink):
    log = []

    def cb(message):
        msg = str(message).strip()
        if not msg:
            return
        with APP.exec_lock:
            APP.exec["log"].append(msg)
            APP.exec["step"] = msg
            for n in range(6):
                if f"PHASE {n}" in msg:
                    APP.exec["phase"] = n
    try:
        success = execute_drink_from_ui(drink, APP.robot,
                                        APP.controller.points,
                                        APP.controller.bottles, cb,
                                        timings=APP.timings)
        if success:
            APP.controller.use_shots(drink)
            try:
                APP.controller.save_session()
            except Exception:
                pass
        APP._set_exec(success=bool(success), phase=6)
    except Exception as e:
        with APP.exec_lock:
            APP.exec["log"].append(f"Error: {e}")
            APP.exec["step"] = f"Error: {e}"
    finally:
        APP._set_exec(running=False, done=True)


def _run_drink_sim(drink):
    import time
    try:
        for i, label in enumerate(SIM_PHASES):
            if APP.estop:
                break
            with APP.exec_lock:
                APP.exec["phase"] = i
                APP.exec["step"] = label
                APP.exec["log"].append(label)
            time.sleep(0.85)
        # Mirror the original demo: inventory updates on a completed order.
        APP.controller.use_shots(drink)
        try:
            APP.controller.save_session()
        except Exception:
            pass
        APP._set_exec(success=True, phase=6)
    finally:
        APP._set_exec(running=False, done=True)


def act_order(body):
    body = body or {}
    if APP.estop:
        return _err("estop")
    if APP.exec["running"]:
        return _err("busy")

    mode = body.get("mode", "preset")
    if mode == "preset":
        did = body.get("drink_id")
        drink = next((d for d in APP.controller.drinks if d.id == did), None)
        if not drink:
            return _err("no-drink")
    else:
        ingredients = _resolve_ingredients(body.get("ingredients"))
        if not ingredients:
            return _err("need-ing")
        drink = Drink(id=9999, name="Custom drink", ingredients=ingredients)

    can_make, reason = APP.controller.can_make_drink(drink)
    if not can_make:
        return _err("cant-make", reason=reason)

    recipe = "  ·  ".join(f"{i.bottle_name} \u00d7{i.shots}" for i in drink.ingredients)
    simulated = not APP.robot_ready()

    APP._set_exec(**App._idle_exec())
    APP._set_exec(running=True, simulated=simulated, drink=drink.name, total=6)
    _record_order(drink.name, recipe, simulated)

    target = _run_drink_sim if simulated else _run_drink_real
    threading.Thread(target=target, args=(drink,), daemon=True).start()
    return _ok("ordered", order={"name": drink.name, "recipe": recipe,
                                 "simulated": simulated})


def act_clear_orders(_):
    APP.orders = []
    return _ok("orders-cleared")


# ---- setup library (each setup lives in its own folder) -------------------
def _fmt_stamp(stamp):
    parts = stamp.split("_")
    date = parts[0] if parts else stamp
    tm = parts[1].replace("-", ":") if len(parts) > 1 else ""
    return (date + " " + tm).strip()


def _setup_summary(path):
    try:
        dm = APP.controller.data_manager
        bottles = dm.load_bottles(path)
        drinks = dm.load_drinks(path)
        points = dm.load_points(path)
        rec = sum(1 for p in points if p.recorded)
        return len(bottles), len(drinks), rec, len(points)
    except Exception:
        return 0, 0, 0, 0


def act_list_setups(_):
    base = config.SETUPS_DIR
    out = []
    try:
        for name in sorted(os.listdir(base), reverse=True):
            full = os.path.join(base, name)
            if os.path.isdir(full) and name.endswith("_setup"):
                b, d, rec, tot = _setup_summary(full)
                out.append({"id": name,
                            "label": _setup_label(full, name),
                            "date": _fmt_stamp(name[:-len("_setup")]),
                            "custom": _has_custom_label(full),
                            "bottles": b, "drinks": d,
                            "points_recorded": rec, "points_total": tot})
    except FileNotFoundError:
        pass
    return _ok("setups", setups=out)


def _label_path(path):
    return os.path.join(path, "label.txt")


def _has_custom_label(path):
    return os.path.exists(_label_path(path))


def _setup_label(path, dirname):
    try:
        if os.path.exists(_label_path(path)):
            with open(_label_path(path), "r", encoding="utf-8") as f:
                txt = f.read().strip()
            if txt:
                return txt
    except Exception:
        pass
    return _fmt_stamp(dirname[:-len("_setup")])


def act_rename_setup(body):
    body = body or {}
    sid = body.get("id")
    name = (body.get("name") or "").strip()
    if not sid or os.sep in sid or "/" in sid or sid.startswith("."):
        return _err("no-setup")
    path = os.path.join(config.SETUPS_DIR, sid)
    if not os.path.isdir(path):
        return _err("no-setup")
    try:
        if name:
            with open(_label_path(path), "w", encoding="utf-8") as f:
                f.write(name)
        else:
            # empty name -> revert to the date label
            if os.path.exists(_label_path(path)):
                os.remove(_label_path(path))
        return _ok("renamed")
    except Exception as e:
        return _err(f"rename-fail:{e}")


def act_load_setup(body):
    sid = (body or {}).get("id")
    if not sid or os.sep in sid or "/" in sid or sid.startswith("."):
        return _err("no-setup")
    path = os.path.join(config.SETUPS_DIR, sid)
    if not os.path.isdir(path):
        return _err("no-setup")
    try:
        APP.controller.load_session(path)
        # make the imported setup the active one so it reopens next launch
        APP.controller.data_manager._update_current_setup(path)
        return _ok("loaded")
    except Exception as e:
        return _err(f"load-fail:{e}")


def act_set_timings(body):
    """Update the movement timing (seconds) from the Setup page."""
    body = body or {}
    keys = ("move_wait", "move_pause", "dispense_pause")
    updated = {}
    for k in keys:
        if k in body:
            try:
                v = float(body[k])
            except (TypeError, ValueError):
                return _err("bad-timing")
            # Keep values sane: non-negative, not absurdly large.
            v = max(0.0, min(v, 60.0))
            updated[k] = round(v, 2)
    if not updated:
        return _err("bad-timing")
    APP.timings.update(updated)
    return _ok("timings-saved")


def act_new_setup(_):
    try:
        APP.controller.start_new_session()
        return _ok("newsetup")
    except Exception as e:
        return _err(f"new-fail:{e}")


ACTIONS = {
    "drag_enter": act_drag_enter,
    "drag_exit": act_drag_exit,
    "gripper_init": act_gripper_init,
    "gripper_toggle": act_gripper_toggle,
    "record_point": act_record_point,
    "reset_point": act_reset_point,
    "reset_all_points": act_reset_all_points,
    "test_points": act_test_points,
    "estop_toggle": act_estop_toggle,
    "home": act_home,
    "add_bottle": act_add_bottle,
    "remove_bottle": act_remove_bottle,
    "add_drink": act_add_drink,
    "remove_drink": act_remove_drink,
    "save": act_save,
    "list_setups": act_list_setups,
    "load_setup": act_load_setup,
    "rename_setup": act_rename_setup,
    "new_setup": act_new_setup,
    "set_timings": act_set_timings,
    "order": act_order,
    "clear_orders": act_clear_orders,
}


# ---------------------------------------------------------------------------
# HTTP handler
# ---------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # quieter console
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            try:
                with open(INDEX_PATH, "rb") as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            except FileNotFoundError:
                self._send(500, b"index.html missing", "text/plain")
            return
        if path == "/api/state":
            self._send(200, APP.state())
            return
        if path == "/api/exec":
            self._send(200, APP.exec_snapshot())
            return
        if path == "/api/log":
            after = 0
            q = self.path.split("?", 1)
            if len(q) > 1:
                for part in q[1].split("&"):
                    if part.startswith("after="):
                        try:
                            after = int(part[6:])
                        except ValueError:
                            after = 0
            lines, nxt = LOG.since(after)
            self._send(200, {"lines": lines, "next": nxt})
            return
        self._send(404, {"ok": False, "msg": "not-found"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if not path.startswith("/api/"):
            self._send(404, {"ok": False, "msg": "not-found"})
            return
        action = path[len("/api/"):]
        fn = ACTIONS.get(action)
        if not fn:
            self._send(404, {"ok": False, "msg": "unknown-action"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0) or 0)
            raw = self.rfile.read(length) if length else b""
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            body = {}
        try:
            result = fn(body)
        except Exception as e:
            import traceback
            traceback.print_exc()
            result = {"ok": False, "msg": f"server-error:{e}"}
        result["state"] = APP.state()
        self._send(200, result)


def run(host="127.0.0.1", port=8770, open_browser=True):
    server = ThreadingHTTPServer((host, port), Handler)
    url = f"http://{host}:{port}/"
    print("=" * 56)
    print("  Robot Barman - web GUI")
    print(f"  Open: {url}")
    print("  (Ctrl+C to stop)")
    print("=" * 56)
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[WEB] Shutting down.")
        server.shutdown()


if __name__ == "__main__":
    run()
