"""
Robot Barman - Main Entry Point (web GUI).

Launches the local, fully-offline web interface and opens it in your browser.
All robot/logic/data code is unchanged - this just starts the GUI server.

The old PyQt5 interface is still available as `python main_qt.py`.
"""

from web.server import run


def main():
    # 127.0.0.1 keeps it local-only; nothing leaves the machine.
    run(host="127.0.0.1", port=8770, open_browser=True)


if __name__ == "__main__":
    main()
