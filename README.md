
# TCP Congestion Control Simulation (Tahoe, Reno, NewReno)

This project contains a lightweight discrete-event simulator implemented in Python to compare
three TCP congestion control variants: **Tahoe**, **Reno**, and **NewReno**.

## What is included
- `simulator.py` : Core simulator code implementing simplified behaviors of the algorithms.
- `run_simulation.py` : Example runner that runs the simulation for each variant, produces plots and `summary_stats.csv`.
- `output/` : Directory where example plots and CSV will be written when you run the runner script.
- `requirements.txt` : Python dependencies.
- `README.md` : This file.

## How to run locally
1. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   source venv/Scripts/activate
   # on Windows: venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the simulation:
   ```bash
   python run_simulation.py
   ```
   The script will create an `output/` directory containing plots:
   - `cwnd_Tahoe.png`, `cwnd_Reno.png`, `cwnd_NewReno.png`, `cwnd_comparative.png`
   and a `summary_stats.csv`.

## Notes & Extensions
- The simulator is intentionally simplified to be readable and extensible:
  - Time step simulation (`dt`) with packet-level queuing at a single bottleneck.
  - RTT and retransmission timeout approximations (RTO = 4 * RTT).
  - Reno/NewReno behaviors approximated (suitable for educational comparisons).
- You can extend the topology to multi-flow scenarios, add explicit ACK loss, variable RTT, per-packet RTT measurement, and link-level drop models.

## Contact / Next steps
- A multi-flow scenario (e.g., 2 competing flows).
- NS3 script conversion guidance.
- More precise TCP timer modeling (SRTT, RTTVAR).
