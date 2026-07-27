"""
main.py
=======
Entry point for the Interactive Processor Datapath Simulator and
Control Signal Generator.

Run with:
    python main.py

Requires: ttkbootstrap  (pip install ttkbootstrap)
"""

from gui import SimulatorGUI


def main():
    app = SimulatorGUI()
    app.run()


if __name__ == "__main__":
    main()
