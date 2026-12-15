# Python Task Manager Pro

A native desktop Task Manager clone written in Python with Tkinter, psutil, and Matplotlib.
It is not an HTML/web application.

## Screenshot

[Task_Manager_Photo!](screenshots/Modern_Dark_Task_Manager_Performance_Dashboard.png)

## Features
- Live process list: name, PID, CPU, memory, status, user
- Process search and sortable columns
- End task (with confirmation), suspend, and resume
- Performance graphs for CPU, memory, disk throughput, network throughput
- Optional NVIDIA GPU utilization (pynvml or `nvidia-smi`)
- Dark themed native desktop GUI
- Windows, Linux, and macOS support (some process actions require elevated permissions)

## Install

### Windows
Install Python 3.11+ from https://www.python.org/downloads/ (enable “Add Python to PATH”).
In PowerShell, from this folder:

```powershell
py -m pip install -r requirements.txt
py task_manager.py
```

### Ubuntu / Debian
```bash
sudo apt update
sudo apt install python3-tk python3-venv
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python task_manager.py
```

### macOS
Ensure Python includes Tkinter, then:
```bash
python3 -m pip install -r requirements.txt
python3 task_manager.py
```

## Notes
- NVIDIA GPU monitoring is optional. Install NVIDIA drivers and `nvidia-ml-py` for NVML support; `nvidia-smi` is used as a fallback.
- CPU usage is sampled over refresh intervals; the initial sample may be low/zero.
- Avoid terminating system-critical processes. Some actions need administrator/root privileges.
- Services and startup application management are not implemented in this initial version.