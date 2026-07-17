<img width="1287" height="1170" alt="IMG_7564" src="https://github.com/user-attachments/assets/be05e6bc-d133-4bad-9625-4a63c76d0c54" />



La versione italiana è in fondo

*Project developed between April 2026 and July 2026. All the equipment was provided by Asperastra, Trieste.*

Also take a look at the project on my personal site: [https://martinaanese05.github.io](https://martinaanese05.github.io)

# Robot Barman

Robot Barman is a project that turns a Dobot CR5AS collaborative arm into an automated bartender: guests order a drink from a touchscreen menu or build their own, and the arm picks up a glass, assembles the drink using the dispensers, and serves it.

It runs as a fully offline local web app with a separate Operator Console (teach robot points, manage bottles/drinks, live terminal, e-stop) and Customer Display (menu, build your own drink, live preparation screen), plus inventory tracking that blocks any drink the bar has run out of ingredients for.

This setup allows the project to be adaptable to different setups and customisable.

## Setup — step by step

For steps 1, 2, 5 you can take a look at my Dobot manual (also on GitHub) for an in depth explanation.

1. Power on the Dobot CR5 and put it in TCP/IP control mode.
2. Open DobotStudio Pro and make sure the gripper scripts are uploaded to the robot.
3. Download the project zip "RobotBarman_V1" and unzip it on your Desktop. It already bundles the Dobot Python SDK (`dobot_api.py`) so you don't need to download that separately.
4. Install Python and the required libraries. Open a terminal in the unzipped project folder:

   **macOS:**
   ```bash
   python3 --version          # confirm Python 3.8+ is installed
   pip3 install -r requirements.txt
   ```

   **Windows:**
   ```bash
   python --version           # confirm Python 3.8+ is installed
   pip install -r requirements.txt
   ```

   This installs `numpy` and `requests` (needed by the Dobot SDK). PyQt5 is optional, only needed if you ever want to run the old desktop version (`main_qt.py`).

5. Connect your computer to the robot.
6. Open the project folder and run `main.py`.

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

---

# Robot Barman (Italiano)

*Progetto sviluppato tra aprile 2026 e luglio 2026. Tutta l'attrezzatura è stata fornita da Asperastra, Trieste.*

Dai anche un'occhiata al progetto sul mio sito personale: [https://martinaanese05.github.io](https://martinaanese05.github.io)

Robot Barman è un progetto che trasforma un braccio collaborativo Dobot CR5AS in un barman automatico: gli ospiti ordinano un drink da un menu touchscreen o ne creano uno personalizzato, e il braccio prende un bicchiere, prepara il drink usando i dispenser e lo serve.

Funziona come una web app locale completamente offline, con una Console Operatore separata (per insegnare i punti al robot, gestire bottiglie/drink, terminale live, e-stop) e un Display Cliente (menu, crea il tuo drink, schermata di preparazione live), oltre a un sistema di tracciamento dell'inventario che blocca qualsiasi drink per cui il bar ha esaurito gli ingredienti.

Questa configurazione rende il progetto adattabile a setup diversi e personalizzabile.

## Configurazione — passo dopo passo

Per i passaggi 1, 2, 5 puoi consultare il mio manuale del Dobot (anche su GitHub) per una spiegazione più approfondita.

1. Accendi il Dobot CR5 e mettilo in modalità di controllo TCP/IP.
2. Apri DobotStudio Pro e assicurati che gli script della pinza siano caricati sul robot.
3. Scarica lo zip del progetto "RobotBarman_V1" e decomprimilo sul Desktop. Include già l'SDK Python del Dobot (`dobot_api.py`), quindi non è necessario scaricarlo separatamente.
4. Installa Python e le librerie necessarie. Apri un terminale nella cartella del progetto decompressa:

   **macOS:**
   ```bash
   python3 --version          # conferma che Python 3.8+ sia installato
   pip3 install -r requirements.txt
   ```

   **Windows:**
   ```bash
   python --version           # conferma che Python 3.8+ sia installato
   pip install -r requirements.txt
   ```

   Questo installa `numpy` e `requests` (necessari per l'SDK del Dobot). PyQt5 è opzionale, necessario solo se vuoi eseguire la vecchia versione desktop (`main_qt.py`).

5. Collega il tuo computer al robot.
6. Apri la cartella del progetto ed esegui `main.py`.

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

   Il browser si apre automaticamente su `http://127.0.0.1:8770`. Se il braccio non è connesso, l'app si apre comunque — funziona semplicemente in modalità simulata/demo finché non riesce a raggiungere il robot.
