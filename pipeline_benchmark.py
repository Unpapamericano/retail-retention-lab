"""Run three fresh interpreters serially. Capture real worker CPU/peak RSS, not uv launcher."""

import ctypes
import io
import json
import os
import subprocess
import sys
from contextlib import redirect_stdout
from statistics import median, stdev
from time import perf_counter


def peak_bytes() -> int:
    if os.name != "nt":
        import resource

        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
            1 if sys.platform == "darwin" else 1024
        )

    class Counters(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint32), ("faults", ctypes.c_uint32)] + [
            (s, ctypes.c_size_t) for s in ("peak", "working", "qp", "q", "np", "n", "pf", "ppf")
        ]

    info = Counters()
    info.size = ctypes.sizeof(info)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.c_void_p(-1), ctypes.byref(info), info.size
    ):
        raise OSError("Peak working set unavailable")
    return info.peak


def worker():
    from analyze import main

    out = io.StringIO()
    with redirect_stdout(out):
        main()
    record = next(json.loads(s) for s in out.getvalue().splitlines() if s.startswith('{"event"'))
    return {
        **record.pop("stages_s"),
        "pipeline_s": record["elapsed_s"],
        "cpu_s": record["cpu_s"],
        "cpu_core_equivalents": record["cpu_s"] / record["elapsed_s"],
        "peak_bytes": peak_bytes(),
    }


def benchmark():
    runs = []
    for _ in range(3):
        start = perf_counter()
        p = subprocess.run(
            [sys.executable, __file__, "--worker"], capture_output=True, check=True, text=True
        )
        runs.append({**json.loads(p.stdout), "process_wall_s": perf_counter() - start})
    return {
        "runs": runs,
        "summary": {
            k: dict(
                median=median(v[k] for v in runs),
                min=min(v[k] for v in runs),
                max=max(v[k] for v in runs),
                sd=stdev(v[k] for v in runs),
            )
            for k in runs[0]
        },
    }


if __name__ == "__main__":
    print(json.dumps(worker() if "--worker" in sys.argv else benchmark(), indent=2))
