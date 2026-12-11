# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : test.20_benchmarks.bf.streams
# -- Module  : benchmark_stream_plotting.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-07  1.0.0     DA       Compare synchronous stream plotting and packet admission
# -- 2026-12-08  1.1.0     DA       Measure sustained multi-task streams and per-figure refresh
# --                                - Report automatic draw intervals and final redraws separately
# --------------------------------------------------------------------------------------------------

"""
Ver. 1.1.0 (2026-12-08)

Compare synchronous stream plotting on identical seeded packets and a shared display.

Run with Python from the project checkout and a working QtAgg display. The baseline source
is extracted temporarily from Git. Each variant runs in its own interpreter.
"""

from argparse import ArgumentParser
import atexit
from io import BytesIO
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter


# Public API
__all__ = []


BASELINE = 'aa84ffc2a8fa01e58c003f50d994f509e867ed2a'
SEED = 514
PACKETS = 24
SUSTAINED_PACKETS = 384
SUSTAINED_TASKS = 4
REPETITIONS = 3
HEADLESS_PACKETS = 8000


# --------------------------------------------------------------------------------------------------
def run_variant(p_variant: str, p_workload: str) -> dict:
    """
    Run one variant and return measurements plus observable output for comparison.

    Parameters
    ----------
    p_variant : str
        Baseline, unlimited candidate, limited candidate, or reused artist experiment.
    p_workload : str
        Framework, view and figure placement, or the headless packet workload.

    Returns
    -------
    dict
        Timing observations, configuration and numerical output.
    """

    # 1. Initialize the same seed, data model and backend in each interpreter.
    import matplotlib
    import matplotlib.pyplot as plt
    import multiprocess
    import numpy as np
    import pandas
    import scipy
    from matplotlib.backends.qt_compat import QT_API, QtCore, QtWidgets

    from mlpro.bf.math import Element, ESpace
    from mlpro.bf.mt import Range
    from mlpro.bf.plot import PlotSettings, Plottable
    from mlpro.bf.streams import Feature, Instance, InstTypeNew, StreamTask, StreamWorkflow
    from mlpro.bf.various import Log
    from mlpro.oa.streams import OAStreamTask, OAStreamWorkflow

    headless = p_workload == 'headless'
    framework, view, placement = ('BF', '2D', 'separate') if headless else p_workload.split('/')
    dimensions = {'2D': 2, '3D': 3, 'ND': 5}[view]
    sustained = placement == 'mixed'
    packet_count = HEADLESS_PACKETS if headless else SUSTAINED_PACKETS if sustained else PACKETS
    task_count = SUSTAINED_TASKS if sustained else 1
    data = np.random.default_rng(seed=SEED).normal(size=(packet_count, 2, dimensions))
    space = ESpace()
    for index in range(dimensions):
        space.add_dim(Feature(p_name_short=f'x{index}', p_logging=Log.C_LOG_NOTHING))

    def packets():
        result = []
        for batch in data:
            packet = {}
            for values in batch:
                key = len(result) * len(batch) + len(packet)
                element = Element(p_set=space)
                element.set_values(p_values=values)
                inst = Instance(p_feature_data=element)
                inst.id = key
                packet[key] = (InstTypeNew, inst)
            result.append(packet)
        return result

    packet_list = packets()
    workflow_type = OAStreamWorkflow if framework == 'OA' else StreamWorkflow
    task_type = OAStreamTask if framework == 'OA' else StreamTask

    class Probe(task_type):
        C_PLOT_STANDALONE = placement == 'separate'

        def _run(self, p_instances):
            self.observed = tuple(tuple(inst.feature_values) for _, inst in p_instances.values())
            if framework == 'OA':
                self.adapt(p_instances=p_instances)

        def _adapt(self, p_instance_new):
            return False

    original_plot = None
    if p_variant == 'reuse':
        from mpl_toolkits.mplot3d import Axes3D

        original_plot = Axes3D.plot

        def reuse(p_axes, *p_args, **p_kwargs):
            marker = getattr(p_axes, '_bench_previous_stream_marker', None)
            if marker is not None and p_kwargs.get('marker') == '+':
                marker.set_data_3d(*p_args)
                return [marker]
            lines = original_plot(p_axes, *p_args, **p_kwargs)
            if p_kwargs.get('marker') == '+':
                p_axes._bench_previous_stream_marker = lines[0]
                lines[0].remove = lambda: None
            return lines

        Axes3D.plot = reuse

    observations = []
    signatures = []
    for _ in range(REPETITIONS):
        workflow = workflow_type(
            p_range_max=Range.C_RANGE_NONE, p_visualize=not headless, p_logging=Log.C_LOG_NOTHING
        )
        tasks = []
        for index in range(task_count):
            task = Probe(
                p_name=f'Probe {index}', p_visualize=not headless, p_logging=Log.C_LOG_NOTHING
            )
            if sustained:
                task.C_PLOT_STANDALONE = index == 0
            predecessors = tasks[:1] if sustained and index % 2 else None
            workflow.add_task(p_task=task, p_pred_tasks=predecessors)
            tasks.append(task)
        plots = (workflow, *tasks)
        draw_times = []
        flush_times = []
        artist_times = []
        draw_intervals = []
        figure_draws = []
        if not headless:
            options = {}
            if p_variant not in ('baseline', 'reuse'):
                options = {
                    'p_show_controls': False,
                    'p_max_fps': 25.0 if p_variant == 'limited' else 0.0,
                    'p_show_grids': view != '2D',
                }

            settings = PlotSettings(
                p_view=view, p_view_autoselect=False, p_force_fg=False, **options
            )
            workflow.set_plot_settings(p_plot_settings=settings)
            workflow.init_plot()

            def timed(p_method, p_samples):
                def measure(*p_args, **p_kwargs):
                    start = perf_counter()
                    result = p_method(*p_args, **p_kwargs)
                    p_samples.append(perf_counter() - start)
                    return result

                return measure

            def time_draw(p_figure, p_draw_starts):
                canvas = p_figure.canvas
                native_draw = canvas.draw
                automatic_start = getattr(p_figure, '_mlpro_last_draw', None)

                def draw(*p_args, **p_kwargs):
                    nonlocal automatic_start
                    started = perf_counter()
                    timestamp = getattr(p_figure, '_mlpro_last_draw', None)
                    if p_variant == 'limited' and timestamp != automatic_start:
                        if automatic_start is not None:
                            assert timestamp >= automatic_start + 0.04
                        automatic_start = timestamp

                    if p_draw_starts:
                        draw_intervals.append(started - p_draw_starts[-1])
                    p_draw_starts.append(started)
                    result = native_draw(*p_args, **p_kwargs)
                    draw_times.append(perf_counter() - started)
                    return result

                return draw

            figures = {plot._figure for plot in plots}
            for offset, figure in enumerate(sorted(figures, key=lambda figure: figure.number)):
                window = figure.canvas.manager.window
                window.setGeometry(32 + offset * 640, 32, 620, 480)
                figure.canvas.draw()
                figure.canvas.flush_events()
                draw_starts = []
                figure_draws.append(draw_starts)
                figure.canvas.draw = time_draw(p_figure=figure, p_draw_starts=draw_starts)
                figure.canvas.flush_events = timed(
                    p_method=figure.canvas.flush_events, p_samples=flush_times
                )
            for plot in plots:
                plot_kind = plot.get_plot_settings().view
                init, update, remove = plot._plot_methods[plot_kind]
                plot._plot_methods[plot_kind] = (
                    init,
                    timed(p_method=update, p_samples=artist_times),
                    remove,
                )

        # 2. Measure dispatch through successor completion on the complete packets.
        started = perf_counter()
        for packet in packet_list:
            workflow.run(p_instances=packet)
        elapsed = perf_counter() - started
        assert all(task.observed == tuple(map(tuple, data[-1])) for task in tasks)
        signature = {'packets': [task.observed for task in tasks]}
        if not headless:
            signature['ids'] = [plot._plot_inst_ids for plot in plots]
            signature['limits'] = [
                [axes.get_xlim(), axes.get_ylim()] + ([axes.get_zlim()] if view == '3D' else [])
                for axes in (plot.get_plot_settings().axes for plot in plots)
            ]
            if view == '3D':
                signature['artists'] = [
                    [list(channel) for channel in plot._plot_3d_plot.get_data_3d()]
                    for plot in plots
                ]
            elif view == '2D':
                signature['artists'] = [
                    [list(channel) for channel in plot._plot_2d_plot.get_data()] for plot in plots
                ]
            else:
                signature['artists'] = [
                    [
                        [list(channel) for channel in pair[1].get_data()]
                        for pair in plot._plot_nd_plots
                    ]
                    for plot in plots
                ]
            plt.close('all')

        signatures.append(signature)
        observations.append(
            {
                'elapsed_s': elapsed,
                'artist_s': sum(artist_times),
                'draw_s': sum(draw_times),
                'events_s': sum(flush_times),
                'draws': len(draw_times),
                'packets_per_s': packet_count / elapsed,
                'instances_per_s': packet_count * 2 / elapsed,
                'draws_per_s': len(draw_times) / elapsed,
                'mean_draw_s': sum(draw_times) / len(draw_times) if draw_times else None,
                'seconds_per_packet': elapsed / packet_count,
                'shortest_same_figure_draw_start_interval_s': min(draw_intervals, default=None),
                **{
                    f'figure_{index}_draws': len(starts)
                    for index, starts in enumerate(figure_draws, 1)
                },
                **{
                    f'figure_{index}_fps': len(starts) / elapsed
                    for index, starts in enumerate(figure_draws, 1)
                },
                **{
                    f'figure_{index}_between_draws_fps': (len(starts) - 1)
                    / (starts[-1] - starts[0])
                    if len(starts) > 1
                    else None
                    for index, starts in enumerate(figure_draws, 1)
                },
            }
        )

    assert signatures.count(signatures[0]) == REPETITIONS
    if original_plot is not None:
        Axes3D.plot = original_plot

    if not headless:
        assert str(matplotlib.get_backend()).lower() == 'qtagg'

    runtime = {
        'system': platform.platform(),
        'cpu': next(
            (
                line.split(':', 1)[1].strip()
                for line in Path('/proc/cpuinfo').read_text().splitlines()
                if line.startswith('model name')
            ),
            platform.processor(),
        )
        if Path('/proc/cpuinfo').exists()
        else platform.processor(),
        'logical_cpus_available': getattr(os, 'process_cpu_count', os.cpu_count)(),
        'python': platform.python_version(),
        'gil_enabled': getattr(sys, '_is_gil_enabled', lambda: True)(),
        'matplotlib': matplotlib.__version__,
        'qt': QtCore.qVersion(),
        'binding': QT_API,
        'numpy': np.__version__,
        'multiprocess': multiprocess.__version__,
        'scipy': scipy.__version__,
        'pandas': pandas.__version__,
        'backend': matplotlib.get_backend(),
        'display': os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY'),
        'qt_platform': QtWidgets.QApplication.instance().platformName()
        if QtWidgets.QApplication.instance()
        else None,
    }
    try:
        from resource import getrusage, RUSAGE_SELF
    except ImportError:
        peak_rss_mib = None
    else:
        divisor = 2**20 if sys.platform == 'darwin' else 2**10
        peak_rss_mib = getrusage(RUSAGE_SELF).ru_maxrss / divisor

    return {
        'runtime': runtime,
        'observations': observations,
        'signature': signatures[0],
        'worker_peak_rss_mib': peak_rss_mib,
    }


# --------------------------------------------------------------------------------------------------
def run_controls() -> dict:
    """
    Measure packet stepping, control delivery and End independently of GUI waits.

    Returns
    -------
    dict
        Individual timings for each repeated operation in seconds.
    """

    # 1. Use the same Qt display as the ordinary workload.
    from matplotlib import pyplot as plt
    from matplotlib.backends.qt_compat import QtCore
    import runpy

    example = Path(__file__).parents[3] / 'howtos/bf/streams'
    build_demo = runpy.run_path(str(example / 'howto_bf_streams_103_interactive_plotting.py'))
    results = []
    for _ in range(REPETITIONS):
        scenario = build_demo['build_demo'](p_visualize=True)
        workflow = scenario.get_workflow()
        workflow.init_plot()
        assert workflow._prepare_controls()
        settings = workflow.get_plot_settings()
        settings._set_option(p_name='step_size', p_value=3)
        settings._set_option(p_name='wait_at_end', p_value=False)
        settings._set_option(p_name='step_rate', p_value=1000)
        history = workflow.get_tasks()[0]
        history.get_plot_settings()._set_option(p_name='step_rate', p_value=1000)

        from mlpro.bf.streams import InstanceEOS, InstTypeNew

        batches = []
        for _ in range(3):
            observations = [next(scenario._iterator) for _ in range(2)]
            batches.append({instance.id: (InstTypeNew, instance) for instance in observations})
        received = []
        history._process_ctrl_instance = lambda p_instance: received.append(p_instance)

        # 2. Time exactly three admitted batch invocations and the uncharged EOS.
        begin = perf_counter()
        workflow.step()
        for packet in batches:
            workflow.run(p_instances=packet)
        step_s = perf_counter() - begin
        assert len(workflow._plot_inst_ids) == len(history._plot_inst_ids) == 6
        assert workflow._step_remaining == 0
        eos = InstanceEOS()
        figures = {plot._figure for plot in (workflow, history)}
        draw_times = []

        def time_draw(p_draw):
            def draw(*p_args, **p_kwargs):
                start = perf_counter()
                result = p_draw(*p_args, **p_kwargs)
                draw_times.append(perf_counter() - start)
                return result

            return draw

        for figure in figures:
            figure.canvas.draw = time_draw(p_draw=figure.canvas.draw)
        begin = perf_counter()
        workflow.run(p_instances={eos.id: (InstTypeNew, eos)})
        eos_s = perf_counter() - begin
        assert received == [eos]
        assert len(draw_times) == len(figures)
        eos_draw_s = sum(draw_times)
        eos_draws = len(draw_times)

        # 3. Exclude the scheduling wait preceding the End request.
        requested = []

        def end():
            requested.append(perf_counter())
            workflow.end()

        QtCore.QTimer.singleShot(0, end)
        workflow.run(p_instances=batches[0])
        end_s = perf_counter() - requested[0]
        assert len(workflow._plot_inst_ids) == 6
        results.append(
            {
                'step_s': step_s,
                'eos_s': eos_s,
                'eos_draw_s': eos_draw_s,
                'eos_draws': eos_draws,
                'end_s': end_s,
            }
        )
        plt.close('all')

    return {
        'workload': 'controls',
        'packets_per_step_request': 3,
        'instances_per_packet': 2,
        'samples': results,
        'median': {key: median(sample[key] for sample in results) for key in results[0]},
    }


# --------------------------------------------------------------------------------------------------
def main() -> None:
    """
    Execute consistently configured benchmark subprocesses and print their measurements.
    """

    # 1. Let callers run a single comparison workload or the complete matrix.
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--worker', nargs=2)
    parser.add_argument('--workload', action='append')
    arguments = parser.parse_args()
    if arguments.worker:
        variant, workload = arguments.worker
        geometry_dir = TemporaryDirectory(prefix='mlpro-benchmark-geometry-')
        atexit.register(geometry_dir.cleanup)
        Path.home = classmethod(lambda cls: Path(geometry_dir.name))
        print(
            json.dumps(
                run_controls()
                if workload == 'controls'
                else run_variant(p_variant=variant, p_workload=workload)
            )
        )
        return

    workloads = arguments.workload or [
        f'{framework}/{view}/{placement}'
        for framework in ('BF', 'OA')
        for view, placement in (('2D', 'shared'), ('ND', 'separate'), ('3D', 'separate'))
    ] + ['BF/2D/mixed', 'OA/3D/mixed', 'headless', 'controls']
    repository = Path(__file__).resolve().parents[4]
    with TemporaryDirectory(prefix='mlpro-plot-benchmark-') as directory:
        archive = subprocess.check_output(['git', 'archive', BASELINE, 'src'], cwd=repository)
        with tarfile.open(fileobj=BytesIO(archive)) as files:
            files.extractall(path=directory, filter='data')

        print(
            json.dumps(
                {
                    'baseline': BASELINE,
                    'seed': SEED,
                    'repetitions': REPETITIONS,
                    'visual_packets': PACKETS,
                    'sustained_packets': SUSTAINED_PACKETS,
                    'sustained_tasks': SUSTAINED_TASKS,
                    'headless_packets': HEADLESS_PACKETS,
                    'instances_per_packet': 2,
                    'geometry_per_figure': [620, 480],
                }
            ),
            flush=True,
        )

        # 2. Compare final observations and sample the same view in each revision.
        for workload in workloads:
            if workload == 'controls':
                environment = os.environ | {'PYTHONPATH': str(repository / 'src')}
                value = subprocess.check_output(
                    [sys.executable, __file__, '--worker', 'candidate', workload],
                    env=environment,
                    text=True,
                )
                print(value.strip(), flush=True)
                continue

            variants = ['baseline', 'unlimited']
            if workload != 'headless':
                variants.append('limited')
            if workload.endswith('3D/separate'):
                variants.append('reuse')
            reference = None
            baseline_cost = None
            for variant in variants:
                source = Path(directory) if variant in ('baseline', 'reuse') else repository
                environment = os.environ | {'PYTHONPATH': str(source / 'src')}
                value = json.loads(
                    subprocess.check_output(
                        [sys.executable, __file__, '--worker', variant, workload],
                        env=environment,
                        text=True,
                    )
                )
                if reference is None:
                    reference = value['signature']
                assert value.pop('signature') == reference, (workload, variant)
                samples = value.pop('observations')
                value['median'] = {}
                for key in samples[0]:
                    measured = [sample[key] for sample in samples if sample[key] is not None]
                    value['median'][key] = median(measured) if measured else None
                if workload == 'headless':
                    cost = value['median']['seconds_per_packet']
                    if variant == 'baseline':
                        baseline_cost = cost
                    value['headless_change_percent'] = 100 * (cost / baseline_cost - 1)
                    value['headless_change_seconds_per_packet'] = cost - baseline_cost
                value['samples'] = samples
                result = {'workload': workload, 'variant': variant, **value}
                print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
