# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : test.10_unit_tests
# -- Module  : test_01_stream_controls.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-07  1.0.0     BA       Verify stream control propagation and termination
# --------------------------------------------------------------------------------------------------

"""
Ver. 1.0.0 (2026-12-07)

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


class RecordingTask(StreamTask):
    """
    Observe normal processing, plot callbacks and original control instances.
    """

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

    def _run(self, p_instances) -> None:
        self.packets.append(tuple(p_instances))

    def _process_ctrl_instance(self, p_instance: InstanceControl) -> None:
        self.controls.append(p_instance)

    def update_plot(self, **p_kwargs) -> None:
        self.plot_calls += 1


class NoCopy(InstanceControl):
    """
    Fail if the ordinary duplication path receives a control.
    """

    def copy(self):
        pytest.fail('A control was copied')


class Packet(Instance):
    """
    Represent a test observation without a numerical plot.
    """

    def copy(self):
        return self


class FiniteStream(Stream):
    """
    Yield a fixed number of observations and report the terminal source read.
    """

    def __init__(self, p_length: int, p_exhausted: Event | None = None) -> None:
        super().__init__(p_logging=Log.C_LOG_NOTHING)
        self.length = p_length
        self.exhausted = p_exhausted

    def _reset(self) -> None:
        pass

    def _get_next(self) -> Instance:
        if self._next_inst_id == self.length:
            if self.exhausted is not None:
                self.exhausted.set()
            raise StopIteration
        return Packet(p_feature_data=None)


class TestScenario(StreamScenario):
    """
    Bind an explicitly supplied stream and workflow.
    """

    __test__ = False

    def _setup(self, p_mode, p_visualize, p_logging, p_stream, p_workflow):
        return p_stream, p_workflow


# --------------------------------------------------------------------------------------------------
def make_workflow(p_range: int = Range.C_RANGE_NONE) -> StreamWorkflow:
    """
    Create a headless workflow for one of the tested execution ranges.
    """

    return StreamWorkflow(p_range_max=p_range, p_logging=Log.C_LOG_NOTHING)


# --------------------------------------------------------------------------------------------------
def test_singleton_control_through_fanout_and_join(report_summary):
    """
    Preserve original control identity and route ordinary and empty packets.
    """

    # 1. Include the default hook and a task that would adapt ordinary observations.
    class AdaptiveProbe(OAStreamTask):
        def _run(self, p_instances):
            pytest.fail('Controls must bypass adaptation and ordinary processing')

    workflow = make_workflow()
    root = RecordingTask(p_name='root')
    default = StreamTask(p_name='default', p_duplicate_data=True, p_logging=Log.C_LOG_NOTHING)
    adaptive = AdaptiveProbe(p_name='adaptive', p_logging=Log.C_LOG_NOTHING, p_ada=True)
    join = RecordingTask(p_name='join')
    workflow.add_task(p_task=root)
    workflow.add_task(p_task=default, p_pred_tasks=[root])
    workflow.add_task(p_task=adaptive, p_pred_tasks=[root])
    workflow.add_task(p_task=join, p_pred_tasks=[default, adaptive])


    # 2. Verify propagation through a join and through the default hook.
    control = NoCopy()
    workflow.update_plot = lambda **p_kwargs: pytest.fail('A control reached the master plot')
    workflow.run(p_instances={control.id: (InstTypeNew, control)})
    assert root.controls == join.controls == [control]
    assert root.controls[0] is join.controls[0] is control
    assert root.packets == join.packets == []
    assert root.plot_calls == join.plot_calls == 0


    # 3. Preserve dispatch and plotting callbacks for ordinary and empty input.
    ordinary = make_workflow()
    task = RecordingTask(p_name='task')
    ordinary.add_task(p_task=task)
    ordinary.run(p_instances={4: (InstTypeNew, Packet(p_feature_data=None))})
    ordinary.run(p_instances={})
    assert task.packets == [(4,), ()]
    assert task.plot_calls == 2
    report_summary('Control routing', 'synchronous, fan-out and join', 'same instance at join')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    'p_length,p_cycle_limit,p_expected',
    [
        pytest.param(0, 0, 0, id='empty'),
        pytest.param(3, 0, 3, id='exhausted'),
        pytest.param(3, 2, 2, id='cycle-limit'),
    ],
)
def test_eos_once_per_reset(p_length, p_cycle_limit, p_expected, report_summary):
    """
    Send EOS once at exhaustion and omit it at a cycle limit.
    """

    # 1. Observe processing across two independent iterator resets.
    workflow = make_workflow()
    task = RecordingTask(p_name='sink')
    workflow.add_task(p_task=task)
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
