# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : test.10_unit_tests.bf.streams
# -- Module  : test_01_stream_controls.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-07  1.0.0     DA       Verify stream control propagation and termination
# -- 2026-12-08  1.1.0     DA       Verify immutable controls in the task and plot lifecycles
# --                                - Check specialized and headless exhaustion paths
# -- 2026-12-15  1.2.0     DA       Supply the plot backend in specialized control tests
# --------------------------------------------------------------------------------------------------

"""
Ver. 1.2.0 (2026-12-15)

Verify stream control propagation, packet admission and exhaustion boundaries.
"""

from threading import Event

import pytest

from mlpro.bf.mt import Range
from mlpro.bf.ops import Mode
from mlpro.bf.streams import Instance, InstanceControl, InstanceEOS, InstTypeNew
from mlpro.bf.streams import Stream, StreamScenario, StreamTask, StreamWorkflow
from mlpro.bf.various import Log
from mlpro.oa.streams import OAStreamTask


# Public API
__all__ = []



# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class RecordingTask(StreamTask):
    """
    Observe normal processing, plot callbacks and original control instances.
    """

# --------------------------------------------------------------------------------------------------
    def __init__(self, p_name: str, p_range_max: int = Range.C_RANGE_NONE) -> None:
        super().__init__(
            p_name=p_name,
            p_range_max=p_range_max,
            p_duplicate_data=True,
            p_logging=Log.C_LOG_NOTHING,
        )
        self.packets = []
        self.controls = []
        self.plot_calls = 0


# --------------------------------------------------------------------------------------------------
    def _run(self, p_instances) -> None:
        self.packets.append(tuple(p_instances))


# --------------------------------------------------------------------------------------------------
    def _process_ctrl_instance(self, p_instance: InstanceControl) -> None:
        self.controls.append(p_instance)


# --------------------------------------------------------------------------------------------------
    def update_plot(self, **p_kwargs) -> None:
        self.plot_calls += 1





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class Packet(Instance):
    """
    Represent a test observation without a numerical plot.
    """


# --------------------------------------------------------------------------------------------------
    def copy(self):
        return self





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class FiniteStream(Stream):
    """
    Yield a fixed number of observations and report the terminal source read.
    """

# --------------------------------------------------------------------------------------------------
    def __init__(self, p_length: int, p_exhausted: Event | None = None) -> None:
        super().__init__(p_logging=Log.C_LOG_NOTHING)
        self.length = p_length
        self.exhausted = p_exhausted


# --------------------------------------------------------------------------------------------------
    def _reset(self) -> None:
        pass


# --------------------------------------------------------------------------------------------------
    def _get_next(self) -> Instance:
        if self._next_inst_id == self.length:
            if self.exhausted is not None:
                self.exhausted.set()
            raise StopIteration
        return Packet(p_feature_data=None)





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class TestScenario(StreamScenario):
    """
    Bind an explicitly supplied stream and workflow.
    """

    __test__ = False


# --------------------------------------------------------------------------------------------------
    def _setup(self, p_mode, p_visualize, p_logging, p_stream, p_workflow):
        return p_stream, p_workflow


# --------------------------------------------------------------------------------------------------
def make_workflow(p_range: int = Range.C_RANGE_NONE) -> StreamWorkflow:
    """
    Create a headless workflow for one of the tested execution ranges.
    """

    return StreamWorkflow(p_range_max=p_range, p_logging=Log.C_LOG_NOTHING)


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    'p_range', [Range.C_RANGE_NONE, Range.C_RANGE_THREAD], ids=['synchronous', 'threaded']
)
def test_singleton_control_through_fanout_and_join(p_range, report_summary):
    """
    Preserve original control identity and route ordinary and empty packets.
    """

    # 1. Include the default hook and a task that would adapt ordinary observations.
    class AdaptiveProbe(OAStreamTask):
        def _run(self, p_instances):
            pytest.fail('Controls must bypass adaptation and ordinary processing')

    workflow = make_workflow(p_range=p_range)
    root = RecordingTask(p_name='root', p_range_max=p_range)
    default = StreamTask(p_name='default', p_duplicate_data=True, p_logging=Log.C_LOG_NOTHING)
    adaptive = AdaptiveProbe(p_name='adaptive', p_logging=Log.C_LOG_NOTHING, p_ada=True)
    join = RecordingTask(p_name='join', p_range_max=p_range)
    workflow.add_task(p_task=root)
    workflow.add_task(p_task=default, p_pred_tasks=[root])
    workflow.add_task(p_task=adaptive, p_pred_tasks=[root])
    workflow.add_task(p_task=join, p_pred_tasks=[default, adaptive])

    # 2. Verify propagation through a join and through the default hook.
    published = []

    def observe_completion(p_event_id, p_event_object):
        result = join.get_so().get_instances(p_task_ids=[join.get_tid()])
        published.append(next(iter(result.values()))[1])

    join.register_event_handler(
        p_event_id=join.C_EVENT_FINISHED, p_event_handler=observe_completion
    )
    control = InstanceControl()
    assert control.copy() is control
    workflow.run(p_instances={control.id: (InstTypeNew, control)}, p_wait=True)
    assert root.controls == join.controls == [control]
    assert root.controls[0] is join.controls[0] is published[0] is control
    assert root.packets == join.packets == []
    assert root.plot_calls == join.plot_calls == 0

    # 3. Preserve dispatch and plotting callbacks for ordinary and empty input.
    ordinary = make_workflow()
    task = RecordingTask(p_name='task')
    ordinary.add_task(p_task=task)
    ordinary.run(p_instances={4: (InstTypeNew, Packet(p_feature_data=None))})
    ordinary.run(p_instances={})
    assert task.packets == [(4,), ()]
    assert task.plot_calls == 0
    report_summary('Control routing', f'range {p_range}, fan-out and join', 'same instance at join')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    'p_length,p_cycle_limit,p_expected',
    [
        pytest.param(0, 0, 0, id='empty'),
        pytest.param(3, 0, 3, id='exhausted'),
        pytest.param(3, 2, 2, id='cycle-limit'),
    ],
)
def test_eos_once_per_reset(p_length, p_cycle_limit, p_expected, monkeypatch, report_summary):
    """
    Send EOS once at exhaustion and omit it at a cycle limit.
    """

    # 1. Observe processing across two independent iterator resets.
    workflow = make_workflow()
    task = RecordingTask(p_name='sink')
    workflow.add_task(p_task=task)
    for plot in (task, workflow):
        monkeypatch.setattr(
            plot, '_draw_pending_plot', lambda: pytest.fail('Headless EOS requested a draw')
        )
    scenario = TestScenario(
        p_mode=Mode.C_MODE_SIM,
        p_cycle_limit=p_cycle_limit,
        p_logging=Log.C_LOG_NOTHING,
        p_stream=FiniteStream(p_length=p_length),
        p_workflow=workflow,
    )

    for repetition in (1, 2):
        scenario.reset()
        result = scenario.run()
        assert len(task.packets) == repetition * p_expected
        assert result[3] == bool(p_cycle_limit)
        assert result[5] == (not p_cycle_limit)
        assert len(task.controls) == (0 if p_cycle_limit else repetition)
        assert all(isinstance(control, InstanceEOS) for control in task.controls)
        if not p_cycle_limit:
            assert scenario._run_cycle()[-1]
            assert len(task.controls) == repetition

    report_summary(
        'EOS per reset',
        f'{p_length} inputs, limit {p_cycle_limit}',
        f'{len(task.packets)} ordinary packets, {len(task.controls)} controls',
    )


# --------------------------------------------------------------------------------------------------
def test_eos_waits_for_outstanding_async_packet(report_summary):
    """
    Keep a threaded predecessor and successor ordered before the EOS packet.
    """

    # 1. Hold the predecessor until the source reports exhaustion.
    source_exhausted = Event()

    class HeldTask(RecordingTask):
        def _run(self, p_instances):
            if not source_exhausted.wait(timeout=3):
                raise RuntimeError('Source did not reach exhaustion')
            super()._run(p_instances=p_instances)

    workflow = make_workflow(p_range=Range.C_RANGE_THREAD)
    first = HeldTask(p_name='first', p_range_max=Range.C_RANGE_THREAD)
    sink = RecordingTask(p_name='sink', p_range_max=Range.C_RANGE_THREAD)
    workflow.add_task(p_task=first)
    workflow.add_task(p_task=sink, p_pred_tasks=[first])
    scenario = TestScenario(
        p_mode=Mode.C_MODE_SIM,
        p_logging=Log.C_LOG_NOTHING,
        p_workflow=workflow,
        p_stream=FiniteStream(p_length=1, p_exhausted=source_exhausted),
    )

    # 2. Verify data reaches the sink before EOS resets shared state.
    scenario.reset()
    assert scenario.run()[5]
    assert first.packets == sink.packets == [(0,)]
    assert len(first.controls) == len(sink.controls) == 1
    assert first.controls[0] is sink.controls[0]
    assert isinstance(sink.controls[0], InstanceEOS)
    report_summary(
        'Threaded EOS ordering',
        'one threaded predecessor and successor',
        'ordinary packet finished before the original EOS reached both',
    )


# --------------------------------------------------------------------------------------------------
def test_ordinary_copy_is_before_async_submission(report_summary):
    """
    Duplicate ordinary data on the caller thread before task execution.
    """

    # 1. Observe both phases without assuming the worker scheduling order.
    from threading import get_ident

    operations = []
    caller = get_ident()

    class CopyProbe(Packet):
        def copy(self):
            operations.append(('copy', get_ident()))
            return Packet(p_feature_data=None)

    class Worker(RecordingTask):
        def _run(self, p_instances):
            operations.append(('run', get_ident()))
            assert not isinstance(next(iter(p_instances.values()))[1], CopyProbe)

    workflow = make_workflow(p_range=Range.C_RANGE_THREAD)
    workflow.add_task(p_task=Worker(p_name='worker', p_range_max=Range.C_RANGE_THREAD))
    workflow.run(p_instances={0: (InstTypeNew, CopyProbe(p_feature_data=None))}, p_wait=True)
    assert [operation for operation, _ in operations] == ['copy', 'run']
    assert operations[0][1] == caller and operations[1][1] != caller
    report_summary(
        'Ordinary packet copying',
        'threaded duplicate-enabled task',
        'copy finished on caller before threaded processing',
    )


# --------------------------------------------------------------------------------------------------
def test_generic_task_plot_arguments_and_completion(report_summary):
    """
    Forward generic plot arguments and keep the original completion order.
    """

    # 1. Observe processing, plotting and completion on a generic task.
    from mlpro.bf.mt import Task

    seen = []

    class Probe(Task):
        def _run(self, **p_kwargs):
            seen.append(('data', p_kwargs))

        def update_plot(self, **p_kwargs):
            seen.append(('plot', p_kwargs))

    task = Probe(p_range_max=Range.C_RANGE_NONE, p_logging=Log.C_LOG_NOTHING)
    # Explicitly install a callback to test generic lifecycle independently of headless plotting.
    task.update_plot = Probe.update_plot.__get__(task)
    task.register_event_handler(
        p_event_id=task.C_EVENT_FINISHED,
        p_event_handler=lambda **p_kwargs: seen.append(('finished', None)),
    )
    inputs = {'p_update_plot': False, 'label': 'plot arguments'}
    task.run(**inputs)
    assert seen == [('data', inputs), ('plot', inputs), ('finished', None)]
    report_summary(
        'Generic task lifecycle',
        'ordinary synchronous task',
        'data, plot and completion kept their original argument and event order',
    )


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_master', [False, True], ids=['task', 'master'])
def test_control_guard_precedes_data_plot(p_master, monkeypatch, report_summary):
    """
    Guard both explicit controls and shared fallback before view selection and data plotting.
    """

    # 1. Observe the actual data plot method without creating a native window.
    from mlpro.bf.plot import Plottable, PlotSettings
    from mlpro.bf.streams import StreamShared

    obj = make_workflow() if p_master else StreamTask(p_logging=Log.C_LOG_NOTHING)
    # Exercise the actual class implementation without enabling a native backend.
    obj.update_plot = type(obj).update_plot.__get__(obj)
    obj._visualize = True
    obj._plot_initialized = True
    obj._plot_settings = PlotSettings(p_view='ND')
    obj._so = StreamShared(p_range=Range.C_RANGE_NONE)
    calls = []
    monkeypatch.setattr(
        Plottable,
        'update_plot',
        lambda self, **p_kwargs: calls.append(('plot', p_kwargs['p_instances'])),
    )
    monkeypatch.setattr(
        obj, '_finalize_plot_view', lambda p_inst_ref: calls.append(('select', p_inst_ref))
    )

    # 2. A control bypasses both view selection and the actual data plot.
    control = InstanceEOS()
    packet = {control.id: (InstTypeNew, control)}
    obj.update_plot(p_instances=packet)
    obj.get_so().reset(p_instances=packet)
    obj.update_plot()
    assert calls == [] and not hasattr(obj, '_plot_view_finalized')

    # 3. Empty and ordinary packets retain their usual plot behavior.
    obj.update_plot(p_instances={})
    ordinary = Packet(p_feature_data=None)
    obj.update_plot(p_instances={3: (InstTypeNew, ordinary)})
    assert calls == [('plot', {}), ('select', ordinary), ('plot', {3: (InstTypeNew, ordinary)})]
    report_summary(
        'Data plot control guard',
        'master' if p_master else 'stream task',
        'controls bypassed selection and plotting, empty and ordinary data forwarded',
    )


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_kind', ['change-detector', 'cluster-analyzer', 'moving-average'])
def test_specialized_plots_skip_control(p_kind, monkeypatch, report_summary):
    """
    Skip specialized plot work for both explicit and shared control packets.
    """

    # 1. Exercise the override without allocating a native window or stream algorithm state.
    from mlpro.bf.streams import StreamShared
    from mlpro.oa.streams.tasks.changedetectors.basics import ChangeDetector
    from mlpro.oa.streams.tasks.clusteranalyzers.basics import ClusterAnalyzer
    from mlpro.oa.streams.tasks.statistics.moving_average import MovingAverage

    class ClusterProbe(ClusterAnalyzer):
        def get_cluster_influences(self, p_instance):
            raise AssertionError('The plot guard must not ask about cluster influence')

        def get_cluster_memberships(self, p_instance):
            raise AssertionError('The plot guard must not ask about cluster membership')

    task_type = {
        'change-detector': ChangeDetector,
        'cluster-analyzer': ClusterProbe,
        'moving-average': MovingAverage,
    }[p_kind]
    task = object.__new__(task_type)
    task._visualize = True
    task._id = 'task'
    task._so = StreamShared(p_range=Range.C_RANGE_NONE)
    calls = []

    class Decoration:
        def update_plot(self, **p_kwargs):
            calls.append(p_kwargs)

    if p_kind == 'cluster-analyzer':
        task.clusters = {1: Decoration()}
    elif p_kind == 'moving-average':
        task.crosshair = Decoration()
        task._plot_settings = type('Settings', (), {'view': '2D'})()
        monkeypatch.setattr(
            OAStreamTask, '_update_data_plot', lambda self, **p_kwargs: calls.append(p_kwargs)
        )

    # 2. Exercise an initialized figure's pending redraw before specialized decoration.
    from types import SimpleNamespace
    from mlpro.bf.plot.backends.basics import PlotBackend

    task._plot_backend = PlotBackend()
    draws = []
    bound_settings = SimpleNamespace(_refresh_required=True)
    task._bound_plot = (bound_settings, None)
    task._figure = SimpleNamespace(
        _mlpro_plots={task: task._bound_plot},
        _mlpro_bound_settings=(bound_settings,),
        _mlpro_axes={},
        _mlpro_last_draw=12.0,
        _mlpro_event_services=0,
        canvas=SimpleNamespace(
            draw=lambda: draws.append('draw'), flush_events=lambda: draws.append('flush')
        ),
    )
    other = InstanceControl()
    task.update_plot(p_instances={other.id: (InstTypeNew, other)})
    assert bound_settings._refresh_required and not draws

    control = InstanceEOS()
    packet = {control.id: (InstTypeNew, control)}
    task.update_plot(p_instances=packet)
    assert draws == ['draw', 'flush'] and not bound_settings._refresh_required
    task.get_so().reset(p_instances=packet)
    task.update_plot()
    assert draws == ['draw', 'flush']
    bound_settings._refresh_required = True
    task.update_plot()
    assert draws == ['draw', 'flush', 'draw', 'flush']
    assert task._figure._mlpro_last_draw == 12.0 and not calls
    if p_kind != 'change-detector':
        task.update_plot(p_instances={})
        assert calls

    report_summary(
        'Specialized plot control guard',
        p_kind,
        'explicit and shared EOS drew pending changes, other controls stayed neutral',
    )
