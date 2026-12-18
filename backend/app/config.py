import os
import platform
import psutil
from pathlib import Path

# Directories
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
VOICES_DIR = DATA_DIR / "voices"
AUDIO_DIR = DATA_DIR / "audio"
SAMPLES_DIR = DATA_DIR / "samples"
DB_DIR = DATA_DIR / "db"
TEMP_DIR = DATA_DIR / "temp"

for d in [DATA_DIR, VOICES_DIR, AUDIO_DIR, SAMPLES_DIR, DB_DIR, TEMP_DIR]:
    d.mkdir(parents=True, exist_ok=True)

DB_PATH = DB_DIR / "voiceforge.db"

# Audio Settings
SAMPLE_RATE = 24000
CHANNELS = 1

def get_hardware_info():
    """Detects CPU, RAM, GPU, and disk specs for local inference recommendation."""
    ram_gb = round(psutil.virtual_memory().total / (1024 ** 3), 2)
    cpu_cores = psutil.cpu_count(logical=False) or 4
    logical_cores = psutil.cpu_count(logical=True) or 8
    
    # Check GPU
    gpu_name = "Integrated / CPU Mode"
    has_gpu = False
    vram_gb = 0.0
    
    try:
        import torch
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            has_gpu = True
            vram_gb = round(torch.cuda.get_device_properties(0).total_memory / (1024 ** 3), 2)
    except Exception:
        pass

    # Disk space
    disk = psutil.disk_usage(str(BASE_DIR))
    disk_free_gb = round(disk.free / (1024 ** 3), 2)

    # Recommendation
    if has_gpu and vram_gb >= 6.0:
        performance_tier = "Fast (GPU Accelerated)"
    elif ram_gb >= 12.0 and logical_cores >= 8:
        performance_tier = "Fast (Multi-Core CPU)"
    elif ram_gb >= 8.0:
        performance_tier = "Moderate (Optimized CPU)"
    else:
        performance_tier = "Light (Basic Mode)"

    return {
        "os": platform.platform(),
        "cpu": platform.processor() or "Multi-Core Processor",
        "cpuCores": cpu_cores,
        "logicalCores": logical_cores,
        "ramTotalGb": ram_gb,
        "ramAvailableGb": round(psutil.virtual_memory().available / (1024 ** 3), 2),
        "gpu": gpu_name,
        "hasGpu": has_gpu,
        "vramGb": vram_gb,
        "diskFreeGb": disk_free_gb,
        "performanceTier": performance_tier,
        "recommendedModes": {
            "voiceCloning": True,
            "hindiTTS": True,
            "translation": True,
            "chatterboxV3": True,
            "indicF5": True
        }
    }
