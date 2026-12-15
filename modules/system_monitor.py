import subprocess
import psutil

try:
    import pynvml
    pynvml.nvmlInit()
    _GPU_HANDLE = pynvml.nvmlDeviceGetHandleByIndex(0)
except Exception:
    pynvml = None
    _GPU_HANDLE = None


def gpu_usage():
    """Return first NVIDIA GPU utilization percentage, or None if unavailable."""
    if pynvml is not None and _GPU_HANDLE is not None:
        try:
            return float(pynvml.nvmlDeviceGetUtilizationRates(_GPU_HANDLE).gpu)
        except Exception:
            pass
    try:
        output = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=utilization.gpu",
             "--format=csv,noheader,nounits"],
            stderr=subprocess.DEVNULL, timeout=2, text=True
        )
        return float(output.strip().splitlines()[0])
    except Exception:
        return None


def snapshot(previous_net=None, previous_disk=None, interval=2.0):
    cpu = psutil.cpu_percent(interval=None)
    memory = psutil.virtual_memory()
    net = psutil.net_io_counters()
    disk = psutil.disk_io_counters()

    network_mbps = 0.0
    if previous_net and net:
        delta = (net.bytes_sent + net.bytes_recv -
                 previous_net.bytes_sent - previous_net.bytes_recv)
        network_mbps = max(0.0, delta / 1024 / 1024 / interval)

    disk_mbps = 0.0
    if previous_disk and disk:
        delta = (disk.read_bytes + disk.write_bytes -
                 previous_disk.read_bytes - previous_disk.write_bytes)
        disk_mbps = max(0.0, delta / 1024 / 1024 / interval)

    return {
        "cpu": cpu,
        "memory": memory.percent,
        "memory_used_gb": memory.used / (1024 ** 3),
        "memory_total_gb": memory.total / (1024 ** 3),
        "network_mbps": network_mbps,
        "disk_mbps": disk_mbps,
        "gpu": gpu_usage(),
        "net_counters": net,
        "disk_counters": disk,
    }


def process_rows(process_cache):
    rows = []
    alive = set()
    for proc in psutil.process_iter(
        ["pid", "name", "status", "username", "memory_info"]
    ):
        info = proc.info
        pid = info.get("pid")
        alive.add(pid)
        tracked = process_cache.setdefault(pid, proc)
        try:
            cpu = tracked.cpu_percent(None) / (psutil.cpu_count() or 1)
        except (psutil.Error, ZeroDivisionError):
            cpu = 0.0
        mem_info = info.get("memory_info")
        memory_mb = mem_info.rss / (1024 ** 2) if mem_info else 0.0
        username = info.get("username") or ""
        rows.append({
            "name": info.get("name") or "Unknown",
            "pid": pid,
            "cpu": max(0.0, cpu),
            "memory": memory_mb,
            "status": info.get("status") or "",
            "user": username.split("\\")[-1],
        })
    for pid in set(process_cache) - alive:
        process_cache.pop(pid, None)
    return rows
