"""Run the evaluation with per-agent Windows host CPU and physical memory measurements."""

import asyncio
import ctypes
import sys
from contextlib import contextmanager
from ctypes import wintypes
from unittest.mock import patch

import run_evaluation
from approaches import OllamaTrace


class MemoryStatus(ctypes.Structure):
    _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD)] + [
        (name, ctypes.c_uint64) for name in (
            "total_physical", "available_physical", "total_page", "available_page",
            "total_virtual", "available_virtual", "available_extended",
        )
    ]


def host_sample():
    kernel = ctypes.windll.kernel32
    idle, kernel_time, user = (wintypes.FILETIME() for _ in range(3))
    memory = MemoryStatus()
    memory.length = ctypes.sizeof(memory)
    if not kernel.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel_time), ctypes.byref(user)):
        raise ctypes.WinError()
    if not kernel.GlobalMemoryStatusEx(ctypes.byref(memory)):
        raise ctypes.WinError()
    idle_ticks, kernel_ticks, user_ticks = [
        (item.dwHighDateTime << 32) + item.dwLowDateTime for item in (idle, kernel_time, user)
    ]
    return idle_ticks, kernel_ticks + user_ticks, memory.total_physical - memory.available_physical


class HostTrace(OllamaTrace):
    host_start = None
    sampler = None

    async def sample_memory(self):
        while True:
            await asyncio.sleep(1)
            self.peak_used = max(self.peak_used, host_sample()[2])

    async def progress(self, event):
        await super().progress(event)
        if event.get("state") == "analyzing":
            self.host_start = host_sample()
            self.peak_used = self.host_start[2]
            self.sampler = asyncio.create_task(self.sample_memory())
        elif event.get("state") in {"completed", "failed"} and self.host_start is not None:
            idle, total, used = host_sample()
            start_idle, start_total, start_used = self.host_start
            delta = total - start_total
            event["host_profile"] = {
                "mean_system_cpu_percent": 100 * (1 - (idle - start_idle) / delta) if delta else None,
                "start_used_physical_bytes": start_used,
                "end_used_physical_bytes": used,
                "peak_sampled_used_physical_bytes": max(used, self.peak_used),
            }
            self.host_start = None
            self.sampler.cancel()
            await asyncio.gather(self.sampler, return_exceptions=True)


@contextmanager
def keep_system_awake():
    set_execution_state = ctypes.windll.kernel32.SetThreadExecutionState
    set_execution_state.argtypes = (wintypes.DWORD,)
    set_execution_state.restype = wintypes.DWORD
    continuous = 0x80000000
    system_required = 0x00000001
    active = set_execution_state(continuous | system_required)
    if active:
        print("Windows idle sleep is inhibited for this benchmark process.", flush=True)
    else:
        print("Windows did not accept the benchmark's idle sleep request.", flush=True)
    try:
        yield
    finally:
        if active:
            set_execution_state(continuous)


if __name__ == "__main__":
    if sys.platform != "win32":
        sys.exit("This profiler requires Windows host performance counters.")
    with keep_system_awake(), patch.object(run_evaluation, "OllamaTrace", HostTrace):
        run_evaluation.main()
