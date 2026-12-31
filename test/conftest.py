# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : test
# -- Module  : conftest.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-07  1.0.0     DA       Report test resources and observations
# --------------------------------------------------------------------------------------------------

"""
Ver. 1.0.0 (2026-12-07)

Report focused test outcomes with elapsed time and traced allocations.
"""

from time import perf_counter
import tracemalloc

import pytest


# Public API
__all__ = []


# --------------------------------------------------------------------------------------------------
@pytest.fixture
def report_summary():
    """
    Return a reporter for use after a test's successful assertions.
    """

    # 1. Observe resources for the duration of the test.
    start = perf_counter()
    tracemalloc.start()

    def report(p_title: str, p_configuration: str, p_results: str) -> None:
        _, peak = tracemalloc.get_traced_memory()
        print(
            f'{p_title}\nConfiguration: {p_configuration}\nResults: {p_results}\n'
            f'Resources: {perf_counter() - start:.3f} s, {peak / 2**20:.3f} MiB traced\n'
            'Result: PASSED'
        )

    try:
        yield report
    finally:
        tracemalloc.stop()
