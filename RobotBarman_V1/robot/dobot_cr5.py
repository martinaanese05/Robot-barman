"""Dobot CR5 Robot API Wrapper with helper functions."""

from time import sleep
import re
import socket
from typing import List, Tuple, Optional

try:
    from dobot_api import DobotApiDashboard
    DOBOT_AVAILABLE = True
except ImportError:
    DOBOT_AVAILABLE = False


class DobotRobot:
    """Wrapper for Dobot CR5 Robot control."""

    def __init__(self, ip: str = "192.168.201.1", port: int = 29999):
        if not DOBOT_AVAILABLE:
            raise RuntimeError("dobot_api library not installed. Install with: pip install dobot-python-sdk")
        
        self.ip = ip
        self.port = port
        self.dashboard = None
        self.connected = False

    def connect(self) -> bool:
        try:
            self.dashboard = DobotApiDashboard(self.ip, self.port)
            self.dashboard.ClearError()
            sleep(0.5)
            self.dashboard.EnableRobot()
            sleep(1)
            self.dashboard.SpeedFactor(50)
            sleep(0.5)
            self.connected = True
            return True
        except Exception as e:
            print(f"❌ Failed to connect to robot: {e}")
            self.connected = False
            return False

    def _ensure_dashboard(self):
        """Reconnect dashboard if it was closed."""
        if not self.dashboard:
            self.dashboard = DobotApiDashboard(self.ip, self.port)
            sleep(0.5)

    def disconnect(self) -> bool:
        try:
            if self.dashboard:
                self.dashboard.DisableRobot()
            self.connected = False
            return True
        except Exception as e:
            print(f"❌ Failed to disconnect from robot: {e}")
            return False

    @staticmethod
    def parse_angles(response_string: str) -> Optional[List[float]]:
        try:
            match = re.search(r'\{([-\d.,]+)\}', str(response_string))
            if match:
                angles_str = match.group(1)
                angles = [float(x.strip()) for x in angles_str.split(',')]
                return angles
        except:
            pass
        return None

    @staticmethod
    def parse_pose(response_string: str) -> Optional[List[float]]:
        try:
            match = re.search(r'\{([-\d.,]+)\}', str(response_string))
            if match:
                pose_str = match.group(1)
                pose = [float(x.strip()) for x in pose_str.split(',')]
                return pose
        except:
            pass
        return None

    def get_angles(self) -> Optional[List[float]]:
        if not self.connected or not self.dashboard:
            return None
        try:
            response = self.dashboard.GetAngle()
            return self.parse_angles(response)
        except Exception as e:
            print(f"❌ Error reading angles: {e}")
            return None

    def get_pose(self) -> Optional[List[float]]:
        if not self.connected or not self.dashboard:
            return None
        try:
            response = self.dashboard.GetPose()
            return self.parse_pose(response)
        except Exception as e:
            print(f"❌ Error reading pose: {e}")
            return None

    def move_to_angles(self, angles: List[float], wait_time: float = 3.0) -> bool:
        if not self.connected:
            return False
        if len(angles) != 6:
            print(f"❌ Need exactly 6 angles, got {len(angles)}")
            return False
        try:
            self._ensure_dashboard()
            self.dashboard.MovJ(float(angles[0]), float(angles[1]), float(angles[2]),
                               float(angles[3]), float(angles[4]), float(angles[5]), 1)
            sleep(wait_time)
            return True
        except Exception as e:
            print(f"❌ Error moving to angles: {e}")
            return False

    def enter_drag_mode(self) -> bool:
        if not self.connected or not self.dashboard:
            return False
        try:
            self.dashboard.StartDrag()
            sleep(2)
            return True
        except Exception as e:
            print(f"❌ Error entering drag mode: {e}")
            return False

    def exit_drag_mode(self) -> bool:
        if not self.connected or not self.dashboard:
            return False
        try:
            self.dashboard.StopDrag()
            sleep(2)
            self.dashboard.ClearError()
            sleep(0.5)
            self.dashboard.EnableRobot()
            sleep(1)
            return True
        except Exception as e:
            print(f"❌ Error exiting drag mode: {e}")
            return False

    def set_speed(self, speed: int) -> bool:
        if not self.connected or not self.dashboard:
            return False
        if speed < 1 or speed > 100:
            print(f"❌ Speed must be 1-100, got {speed}")
            return False
        try:
            self.dashboard.SpeedFactor(speed)
            sleep(0.5)
            return True
        except Exception as e:
            print(f"❌ Error setting speed: {e}")
            return False

    def home(self) -> bool:
        return self.move_to_angles([0, 0, 0, 0, 0, 0], wait_time=3)

    def clear_errors(self) -> bool:
        if not self.connected or not self.dashboard:
            return False
        try:
            self.dashboard.ClearError()
            sleep(0.5)
            return True
        except Exception as e:
            print(f"❌ Error clearing errors: {e}")
            return False

    def _run_gripper_script(self, script_name: str) -> bool:
        """Run a gripper LUA script via raw socket.
        Closes dashboard first to free the port, then reconnects after.
        """
        import socket as sock_module

        print(f"[ROBOT-GRIPPER] Running script: {script_name}")

        # Step 1: Close dashboard to free the port
        if self.dashboard:
            try:
                self.dashboard.close()
                print("[ROBOT-GRIPPER] Dashboard closed to free port")
            except:
                pass
            self.dashboard = None
            sleep(1.0)  # Wait for port to fully release

        # Step 2: Send gripper command via raw socket
        success = False
        try:
            sock = sock_module.socket(sock_module.AF_INET, sock_module.SOCK_STREAM)
            sock.setsockopt(sock_module.SOL_SOCKET, sock_module.SO_REUSEADDR, 1)
            sock.settimeout(5)
            sock.connect((self.ip, self.port))

            command = f"RunScript({script_name})"
            sock.sendall((command + "\n").encode())
            sleep(1.0)

            try:
                response = sock.recv(1024)
                print(f"[GRIPPER] {response.decode().strip()}")
            except sock_module.timeout:
                print("[GRIPPER] No response (timeout)")

            success = True

        except Exception as e:
            print(f"[GRIPPER] Error: {e}")
        finally:
            try:
                sock.shutdown(sock_module.SHUT_RDWR)
            except:
                pass
            try:
                sock.close()
            except:
                pass

        sleep(1.5)  # Critical: settling time for gripper state machine

        # Step 3: Reconnect dashboard
        try:
            self.dashboard = DobotApiDashboard(self.ip, self.port)
            sleep(0.5)
            print("[ROBOT-GRIPPER] Dashboard reconnected")
            # Re-arm the arm for motion: closing/reopening the dashboard can
            # leave it in a state where MovJ is silently ignored.
            try:
                self.dashboard.ClearError()
                sleep(0.3)
                self.dashboard.EnableRobot()
                sleep(0.8)
                print("[ROBOT-GRIPPER] Robot re-enabled for motion")
            except Exception as e:
                print(f"[ROBOT-GRIPPER] Warning: could not re-enable robot: {e}")
        except Exception as e:
            print(f"[ROBOT-GRIPPER] Warning: could not reconnect dashboard: {e}")

        return success

    def open_gripper(self) -> bool:
        print("[ROBOT] Opening gripper...")
        return self._run_gripper_script("gripper_open")

    def close_gripper(self) -> bool:
        print("[ROBOT] Closing gripper...")
        return self._run_gripper_script("gripper_close")
