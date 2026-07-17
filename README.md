# Robot Barman

Robot Barman turns a Dobot CR5 collaborative arm into an automated bartender: guests order a drink from a touchscreen menu or build their own, and the arm picks up a glass, presses it into the right dispensers for the right number of shots, and serves it. It runs as a fully offline local web app with a separate Operator Console (teach robot points, manage bottles/drinks, live terminal, e-stop) and Customer Display (menu, build-your-own, live preparation screen), plus inventory tracking that blocks any drink the bar has run out of ingredients for.

## Setup — step by step

1. **Power on the Dobot CR5 and put it in TCP/IP control mode.** Use the teach pendant / DobotStudio Pro to enable remote control on the dashboard port (`29999`). Confirm the arm responds before going any further — this is the single most common point of failure.

   <img width="330" height="428" alt="Screenshot 2026-07-16 at 21 42 09" src="https://github.com/user-attachments/assets/e0cfbe8d-6f43-4514-93ee-be5d7bcab51c" />


2. **Open DobotStudio Pro and make sure the gripper scripts are uploaded to the robot.** The project calls three Lua scripts by name — `gripper_init`, `gripper_open`, `gripper_close` — so they need to already exist on the arm before you run anything. Full instructions and screenshots for creating these are in my other GitHub project [link]; here's the quick version:

   ![DobotStudio Pro — gripper script list](placeholder-gripper-scripts.png)
   ![Gripper script upload confirmation](placeholder-gripper-upload.png)

3. **Download the project zip and unzip it on your Desktop.** It already bundles the Dobot Python SDK (`dobot_api.py`) — you don't need to download that separately.

4. **Install Python and the required libraries.** Open a terminal in the unzipped project folder:

   **macOS:**
   ```bash
   python3 --version          # confirm Python 3.8+ is installed
   pip3 install -r requirements.txt
   ```

   **Windows (PowerShell or Command Prompt):**
   ```bash
   python --version           # confirm Python 3.8+ is installed
   pip install -r requirements.txt
   ```

   This installs `numpy` and `requests` (needed by the Dobot SDK). PyQt5 is optional — only needed if you ever want to run the old desktop version (`main_qt.py`).

5. **Connect your computer to the robot.** The arm's controller listens on `192.168.201.1`. Connect via Ethernet cable directly to the controller (or its Wi-Fi network, if yours is configured that way), and make sure your computer's IP is on the same subnet.

   ![Network settings — connected to Dobot](placeholder-network-connection.png)

6. **Open the project folder and run `main.py`.**

   **macOS:**
   ```bash
   cd Desktop/RobotBarman_V1
   python3 main.py
   ```

   **Windows:**
   ```bash
   cd Desktop\RobotBarman_V1
   python main.py
   ```

   Your browser opens automatically at `http://127.0.0.1:8770`. If the arm isn't connected, the app still opens — it just runs in simulated/demo mode until it can reach the robot.
