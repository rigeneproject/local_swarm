"""Monitor risorse: RAM, swap, CPU, VRAM/GPU, disco."""
import shutil
from pathlib import Path

import psutil

try:
    import pynvml
    pynvml.nvmlInit()
    _GPU = pynvml.nvmlDeviceGetHandleByIndex(0)
    _GPU_NAME = pynvml.nvmlDeviceGetName(_GPU)
    if isinstance(_GPU_NAME, bytes):
        _GPU_NAME = _GPU_NAME.decode()
except Exception:  # noqa: BLE001
    _GPU = None
    _GPU_NAME = "n/d"

psutil.cpu_percent(None)  # prima chiamata di riferimento


def energy_j() -> float | None:
    """Contatore cumulativo di energia della GPU (NVML), in joule; None se non disponibile."""
    if _GPU is None:
        return None
    try:
        return pynvml.nvmlDeviceGetTotalEnergyConsumption(_GPU) / 1000.0
    except Exception:  # noqa: BLE001
        return None


def snapshot(disk_path: str = str(Path(__file__).resolve().parent)) -> dict:
    vm = psutil.virtual_memory()
    sw = psutil.swap_memory()
    du = shutil.disk_usage(disk_path)
    s = {
        "ram_total_gb": round(vm.total / 1e9, 1),
        "ram_used_gb": round((vm.total - vm.available) / 1e9, 1),
        "ram_free_gb": round(vm.available / 1e9, 1),
        "ram_pct": vm.percent,
        "swap_pct": sw.percent,
        "cpu_pct": psutil.cpu_percent(None),
        "disk_free_gb": round(du.free / 1e9, 1),
        "disk_pct": round(100 * du.used / du.total, 1),
        "gpu_name": _GPU_NAME,
    }
    if _GPU is not None:
        try:
            mem = pynvml.nvmlDeviceGetMemoryInfo(_GPU)
            util = pynvml.nvmlDeviceGetUtilizationRates(_GPU)
            s.update({
                "vram_used_gb": round(mem.used / 1e9, 1),
                "vram_total_gb": round(mem.total / 1e9, 1),
                "vram_pct": round(100 * mem.used / mem.total, 1),
                "gpu_util": util.gpu,
                "gpu_temp": pynvml.nvmlDeviceGetTemperature(_GPU, pynvml.NVML_TEMPERATURE_GPU),
            })
        except Exception:  # noqa: BLE001
            pass
    return s
