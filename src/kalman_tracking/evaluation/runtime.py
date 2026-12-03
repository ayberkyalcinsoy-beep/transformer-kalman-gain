"""Run time per filter step."""

import time
from collections.abc import Callable
from typing import Any

import numpy as np


def time_per_step(
    run: Callable[[], Any],
    n_steps: int,
    warmup: int,
    repeats: int,
    clock: Callable[[], float] = time.perf_counter,
) -> float:
    """Median time per step of `run`, which filters one track of `n_steps` steps.

    `run` is first called `warmup` times without timing, then `repeats` times; each timed
    call gives its duration divided by `n_steps`. Returns the median of these, in seconds.
    """
    if n_steps < 1 or repeats < 1 or warmup < 0:
        raise ValueError(
            f"need n_steps >= 1, repeats >= 1 and warmup >= 0, got {n_steps}, {repeats}, {warmup}"
        )
    for _ in range(warmup):
        run()
    durations = []
    for _ in range(repeats):
        start = clock()
        run()
        durations.append((clock() - start) / n_steps)
    return float(np.median(durations))
