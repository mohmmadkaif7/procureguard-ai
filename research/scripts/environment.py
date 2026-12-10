"""Capture the backend, local model and hardware used by the experiment."""

import ctypes
import importlib.metadata
import os
import platform
import subprocess
import sys

from common import ROOT, file_hash

import httpx

from config import settings


def windows_hardware():
    import winreg

    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
        cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    os_fields = {}
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as key:
        for name in ("DisplayVersion", "EditionID", "UBR"):
            try:
                os_fields[name] = winreg.QueryValueEx(key, name)[0]
            except FileNotFoundError:
                continue
    version = sys.getwindowsversion()
    installed_kib = ctypes.c_ulonglong()
    read_memory = ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory
    installed_bytes = installed_kib.value * 1024 if read_memory(ctypes.byref(installed_kib)) else None
    return {
        "processor": cpu, "installed_ram_bytes": installed_bytes,
        "os": f"Windows {11 if version.build >= 22000 else 10}",
        "os_build": version.build, "os_details": os_fields,
    }


def capture_environment():
    with httpx.Client(base_url=settings.OLLAMA_URL, timeout=5, trust_env=False) as client:
        version = client.get("/api/version").raise_for_status().json()["version"]
        tags = client.get("/api/tags").raise_for_status().json()["models"]
        model = next((item for item in tags if item["name"] == settings.MODEL_NAME), None)
        loaded_models = client.get("/api/ps").raise_for_status().json()["models"]
    if model is None:
        raise ValueError(f"{settings.MODEL_NAME} is missing from the local Ollama installation.")
    hardware = windows_hardware() if sys.platform == "win32" else {
        "processor": platform.processor(), "os": platform.platform(),
        "installed_ram_bytes": os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE"),
    }
    packages = {}
    for package in ("fastapi", "starlette", "httpx", "pydantic", "pydantic-settings", "filelock",
                    "numpy", "pandas", "scipy", "scikit-learn", "matplotlib"):
        try:
            packages[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            packages[package] = None
    tracked_sources = (
        "main.py", "config.py", "agents/assessment.py", "agents/prompts.py", "models/schemas.py",
        "rag/knowledge_base.py", "utils/llm_client.py", "samples.py", "agents/record_evidence.py",
    )
    return {
        **hardware, "logical_processors": os.cpu_count(), "python": platform.python_version(),
        "packages": packages, "ollama_version": version, "model": model,
        "loaded_models_at_start": loaded_models,
        "ollama_timeout_seconds": settings.OLLAMA_TIMEOUT_SECONDS,
        "ollama_policy": settings.model_dump(include={
            "OLLAMA_TIMEOUT_SECONDS", "OLLAMA_CONNECT_TIMEOUT_SECONDS", "OLLAMA_QUEUE_TIMEOUT_SECONDS",
            "OLLAMA_CONNECT_RETRIES", "OLLAMA_STRUCTURED_RETRIES", "OLLAMA_KEEP_ALIVE",
        }),
        "backend_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "backend_sha256": {name: file_hash(ROOT / "backend" / name) for name in tracked_sources},
    }
