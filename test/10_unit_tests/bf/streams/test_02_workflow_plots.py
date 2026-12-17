# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : test.10_unit_tests.bf.streams
# -- Module  : test_02_workflow_plots.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-07  1.0.0     DA       Verify live plotting and Qt workflow interaction
# -- 2026-12-08  1.1.0     DA       Verify native toolbar, settings restore and suppressed redraws
# --                                - Verify final redraw of tasks, master and helpers
# -- 2026-12-09  1.2.0     DA       Verify 2D and 3D fading and native marker choices
# --                                - Verify ND histories and workflow recording boundaries
# --                                - Verify the rolling refresh window during admitted steps
# -- 2026-12-10  1.3.0     DA       Verify inactive settings and delegated update counts
# -- 2026-12-15  1.4.0     DA       Remove obsolete instance pacing tests
# --                                - Verify visible scatter history and age weights
# --                                - Align live horizon and status tooltip tests
# --------------------------------------------------------------------------------------------------

"""
Ver. 1.4.0 (2026-12-15)

Verify plot ownership, automatic refresh and native Qt workflow interaction.
"""

from pathlib import Path
import os
import runpy

import pytest

from mlpro.bf.exceptions import ParamError
from mlpro.bf.plot import PlotSettings
from mlpro.bf.streams import InstanceEOS


# Public API
__all__ = []


# --------------------------------------------------------------------------------------------------
@pytest.fixture
def qt_demo(monkeypatch, tmp_path):
    """
    Run the example in a display-backed Qt session with isolated geometry settings.
    """

    # 1. Load a supported GUI backend and isolate persistent window configuration.
    if not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY') or os.name == 'nt'):
        pytest.skip('Qt smoke test requires a desktop display')

    import matplotlib.pyplot as plt
    from matplotlib.backends.qt_compat import QtCore

    monkeypatch.setattr(Path, 'home', classmethod(lambda cls: tmp_path))
    example = Path(__file__).parents[3] / 'howtos/bf/streams'
    ns = runpy.run_path(str(example / 'howto_bf_streams_103_interactive_plotting.py'))
    scenario = ns['build_demo'](p_visualize=True)
    workflow = scenario.get_workflow()
    if not workflow.get_visualization() or str(plt.get_backend()).lower() != 'qtagg':
        pytest.skip('QtAgg required')

    workflow.init_plot()
    # Suppress the intentional waits if an assertion fails in a Qt timer callback.
    timer = QtCore.QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(workflow.end)
    timer.start(15000)
    try:
        yield scenario
    finally:
        timer.stop()
        workflow.remove_plot(p_refresh=False)
        plt.close('all')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_dark_mode', [False, True], ids=['light', 'dark'])
def test_toolbar_settings_and_final_inspection(
    qt_demo, tmp_path, monkeypatch, p_dark_mode, report_summary
):
    """
    Drive real Qt actions while paused and at natural exhaustion.
    """

    # 1. Arrange both native windows and find the workflow toolbar actions.
    from matplotlib.backends.qt_compat import QtCore, QtWidgets

    workflow = qt_demo.get_workflow()
    history = workflow.get_tasks()[0]
    master = workflow._figure
    settings = workflow.get_plot_settings()
    assert master.canvas.manager.window.isVisible()
    assert history._figure.canvas.manager.window.isVisible()
    assert history.get_plot_settings() is not settings
    master.canvas.manager.window.move(80, 90)
    history._figure.canvas.manager.window.move(740, 90)
    workflow._store_window_geometry()
    geometry = workflow._cfg_file.get(p_key=workflow._cfg_key)
    workflow._edit_plot_option(p_name='dark_mode', p_value=p_dark_mode)

    errors = []
    save_path = tmp_path / 'final.png'
    monkeypatch.setattr(
        QtWidgets.QFileDialog,
        'getSaveFileName',
        lambda *p_args, **p_kwargs: (str(save_path), 'PNG'),
    )

    def guarded(p_action):
        def run():
            try:
                p_action()
            except Exception as exception:
                errors.append(exception)
                workflow.end()

        return run

    def button(p_label):
        return next(
            action
            for action in master.canvas._mlpro_toolbar.actions()
            if action.text().replace('&', '') == p_label
        )

    def start_step():
        assert not hasattr(workflow, '_plot_view_finalized')
        selector = workflow._controls.selector
        selector.setEditText('3')
        selector.lineEdit().editingFinished.emit()
        assert settings.step_size == 3
        button('Step Forward').trigger()
        assert workflow._controls.toggle.text() == 'Pause'
        assert not workflow._controls.step.isEnabled()
        QtCore.QTimer.singleShot(100, guarded(p_action=inspect_pause))

    def inspect_pause():
        if workflow._step_remaining:
            QtCore.QTimer.singleShot(30, guarded(p_action=inspect_pause))
            return
        assert len(workflow._plot_inst_ids) == len(history._plot_inst_ids) == 3
        workflow._plot_backend._show_settings(p_plot=workflow)
        dialog = master.canvas.manager.window.findChild(QtWidgets.QDialog)
        dark = dialog.findChild(QtWidgets.QCheckBox, 'dark_mode')
        dark.click()
        assert settings.dark_mode is not p_dark_mode
        assert history.get_plot_settings().dark_mode is False
        projection = dialog.findChild(QtWidgets.QComboBox, 'view_3d_projection')
        projection.setCurrentIndex(1)
        assert settings.view_3d_projection == 'ortho'
        focal = dialog.findChild(QtWidgets.QLineEdit, 'view_3d_focal_length')
        focal.setText('-1')
        focal.editingFinished.emit()
        assert settings.view_3d_focal_length == 0.3
        step_size = dialog.findChild(QtWidgets.QLineEdit, 'step_size')
        step_size.setText('10')
        step_size.editingFinished.emit()
        assert workflow._controls.selector.currentText() == '10'
        dialog.close()
        settings._set_option(p_name='step_rate', p_value=20)
        history.get_plot_settings()._set_option(p_name='step_rate', p_value=20)
        recovered = workflow._cfg_file.get(p_key=workflow._cfg_key)
        assert {k: v for k, v in recovered.items() if k != 'plot_settings'} == geometry
        assert recovered['plot_settings']['step_size'] == 10
        assert controls.toggle.text() == 'Play' and controls.step.isEnabled()
        button('Play').trigger()
        assert controls.toggle.text() == 'Pause' and not controls.step.isEnabled()
        QtCore.QTimer.singleShot(25, guarded(p_action=inspect_end))

    def inspect_end():
        if not workflow._inspecting:
            QtCore.QTimer.singleShot(25, guarded(p_action=inspect_end))
            return
        assert workflow._controls.exhausted and len(workflow._plot_inst_ids) == 160
        assert not controls.toggle.isEnabled() and not controls.step.isEnabled()
        assert controls.end.isEnabled()
        from PySide6.QtTest import QTest

        axes = settings.axes
        azimuth = axes.azim
        centre = master.canvas.rect().center()
        QTest.mousePress(master.canvas, QtCore.Qt.MouseButton.LeftButton, pos=centre)
        QTest.mouseMove(master.canvas, centre + QtCore.QPoint(65, 30))
        QTest.mouseRelease(
            master.canvas, QtCore.Qt.MouseButton.LeftButton, pos=centre + QtCore.QPoint(65, 30)
        )
        assert axes.azim != azimuth
        master.canvas.toolbar.save_figure()
        assert save_path.stat().st_size > 1000
        button('End').trigger()

    # 2. Let the original caller service the timers during admission and final inspection.
    assert workflow._prepare_controls()
    controls = workflow._controls
    assert controls.toggle.text() == 'Play' and controls.step.isEnabled()
    assert all(
        not action.icon().isNull() and action.toolTip()
        for action in (controls.toggle, controls.step, controls.end)
    )
    QtCore.QTimer.singleShot(0, guarded(p_action=start_step))
    result = qt_demo.run()
    assert not errors, errors
    assert result[5] and workflow._end_requested
    report_summary(
        'Qt workflow tools',
        'real Qt toolbar, two windows, 3 then 157 packets',
        'paused edit, final inspection, native Save and End',
    )


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_when', ['paused', 'admitted'])
def test_end_stops_before_next_dispatch(qt_demo, p_when, monkeypatch, report_summary):
    """
    End from pause or during an admitted packet without emitting EOS.
    """

    # 1. Record each complete task call and request End at the selected boundary.
    from matplotlib.backends.qt_compat import QtCore

    workflow = qt_demo.get_workflow()
    history = workflow.get_tasks()[0]
    packets = []
    monkeypatch.setattr(
        history,
        '_process_ctrl_instance',
        lambda p_instance: pytest.fail(f'Unexpected {type(p_instance).__name__}'),
    )

    def run(p_instances):
        packets.append(tuple(p_instances))
        workflow.end()

    monkeypatch.setattr(history, '_run', run)
    qt_demo.set_cycle_limit(p_limit=1)
    action = workflow.end if p_when == 'paused' else workflow.play
    assert workflow._prepare_controls()
    QtCore.QTimer.singleShot(0, action)
    result = qt_demo.run()

    # 2. Verify End returns without dispatching a later packet or reporting exhaustion.
    assert not result[3] and not result[5]
    assert packets == ([] if p_when == 'paused' else [(0,)])
    report_summary('Early End', p_when, f'{len(packets)} complete ordinary packets, no EOS')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_mode', ['hidden', 'toolbar-free', 'asynchronous'])
def test_ineligible_controls_do_not_wait(qt_demo, p_mode, monkeypatch, report_summary):
    """
    Do not start a GUI wait when interaction is unavailable.
    """

    # 1. Exercise the exact workflow eligibility branches without worker-thread painting.
    workflow = qt_demo.get_workflow()
    if p_mode == 'hidden':
        workflow.get_plot_settings().show_controls = False
    elif p_mode == 'toolbar-free':
        workflow._figure.canvas._mlpro_toolbar.hide()
    else:
        from mlpro.bf.mt import Range

        workflow._range = Range.C_RANGE_THREAD
        monkeypatch.setattr(
            workflow._plot_backend,
            'on_gui_thread',
            lambda: pytest.fail('Asynchronous workflow offered controls'),
        )

    monkeypatch.setattr(workflow, 'update_plot', lambda **p_kwargs: None)
    for task in workflow.get_tasks():
        monkeypatch.setattr(task, 'update_plot', lambda **p_kwargs: None)
    workflow.run(p_instances={0: ('+', InstanceEOS())}, p_wait=True)
    assert workflow._controls is None
    report_summary('Noninteractive dispatch', p_mode, 'EOS returned without GUI wait')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_mode', ['hidden-controls', 'no-final-wait'])
def test_eos_redraws_pending_figures(qt_demo, p_mode, report_summary):
    """
    Draw pending figures once, even when the session cannot enter final inspection.
    """

    # 1. Configure a separate helper window and another binding to the history figure.
    from mlpro.bf.streams import InstanceControl, StreamHelper
    from mlpro.bf.various import Log

    class VisualHelper(StreamHelper):
        C_PLOT_ACTIVE = True

    workflow = qt_demo.get_workflow()
    history = workflow.get_tasks()[0]
    history_settings = history.get_plot_settings()
    shared = VisualHelper(p_logging=Log.C_LOG_NOTHING)
    separate = VisualHelper(p_window_title='Event-driven helper', p_logging=Log.C_LOG_NOTHING)
    shared_settings = PlotSettings(p_view=history_settings.view, p_axes=history_settings.axes)
    shared.init_plot(p_figure=history._figure, p_plot_settings=shared_settings)
    separate.init_plot(p_plot_settings=PlotSettings(p_view='2D'))
    workflow.add_helper(p_helper=shared)
    workflow.add_helper(p_helper=separate)

    master_settings = workflow.get_plot_settings()
    master_settings.show_controls = p_mode != 'hidden-controls'
    master_settings.wait_at_end = p_mode == 'hidden-controls'
    master_settings.start_paused = False
    master_settings.step_rate = history_settings.step_rate = 1000

    # 2. Admit an ordinary packet and leave the master and both helper bindings dirty.
    instance = next(qt_demo._iterator)
    workflow.run(p_instances={instance.id: ('+', instance)})
    separate.get_plot_settings().axes.plot([0, 1], [1, 0])
    separate.get_plot_settings()._refresh_required = True
    assert master_settings._refresh_required and history_settings._refresh_required
    history_settings._refresh_required = False
    shared_settings._refresh_required = True
    figures = [plot._figure for plot in (workflow, history, separate)]
    draws = []
    for figure in figures:
        figure._mlpro_last_draw = 1e15
        figure.canvas.mpl_connect('draw_event', lambda event: draws.append(event.canvas.figure))
    axes = master_settings.axes
    camera = axes.azim, axes.elev, axes.roll
    refresh_steps = master_settings._plot_step_counter, history_settings._plot_step_counter
    budget = workflow._step_remaining
    master_ids, history_ids = list(workflow._plot_inst_ids), list(history._plot_inst_ids)

    # 3. Ignore other controls and verify final drawing through actual Qt canvases.
    other = InstanceControl()
    workflow.run(p_instances={other.id: ('+', other)})
    assert draws == []
    eos = InstanceEOS()
    packet = {eos.id: ('+', eos)}
    workflow.run(p_instances=packet)
    assert len(draws) == 3 and set(draws) == set(figures)
    assert not workflow._inspecting and workflow._step_remaining == budget
    assert (axes.azim, axes.elev, axes.roll) == camera
    assert refresh_steps == (
        master_settings._plot_step_counter, history_settings._plot_step_counter
    )
    assert list(workflow._plot_inst_ids) == master_ids
    assert list(history._plot_inst_ids) == history_ids
    assert all(figure._mlpro_last_draw == 1e15 for figure in figures)
    assert not any(
        settings._refresh_required
        for figure in figures
        for settings, _ in figure._mlpro_plots.values()
    )

    # 4. A repeated plot request on a clean figure adds no redraw.
    workflow.update_plot(p_instances=packet)
    history.update_plot()
    assert len(draws) == 3
    shared.remove_plot(p_refresh=False)
    separate.remove_plot(p_refresh=False)
    report_summary(
        'Final Qt redraw',
        f'{p_mode}, master, shared task figure and separate event-driven helper',
        'three draws, clean repeat skipped, camera and automatic timing preserved',
    )


# --------------------------------------------------------------------------------------------------
def test_batch_step_and_optional_inspection(qt_demo, monkeypatch, report_summary):
    """
    Step over entire batches and gate the pending batch after successor processing.
    """

    # 1. Observe the original and modified packets on opposite sides of the graph.
    from matplotlib.backends.qt_compat import QtCore

    from mlpro.bf.streams import StreamTask
    from mlpro.bf.various import Log

    workflow = qt_demo.get_workflow()
    history = workflow.get_tasks()[0]
    successor = StreamTask(p_name='sink', p_logging=Log.C_LOG_NOTHING)
    workflow.add_task(p_task=successor, p_pred_tasks=[history])
    first, last = [], []
    expected = []

    for _ in range(3):
        data = [next(qt_demo._iterator) for _ in range(2)]
        expected.append({instance.id: ('+', instance) for instance in data})

    def prune(p_instances):
        first.append(tuple(p_instances))
        p_instances.pop(next(iter(p_instances)))

    monkeypatch.setattr(history, '_run', prune)
    monkeypatch.setattr(history, 'update_plot', lambda **p_kwargs: None)
    monkeypatch.setattr(successor, '_run', lambda p_instances: last.append(tuple(p_instances)))
    assert workflow._prepare_controls()
    workflow.get_plot_settings().step_size = 2
    workflow.get_plot_settings().wait_at_end = False
    workflow.step()

    # 2. Complete two batches, admit the third from the pause, then deliver EOS immediately.
    workflow.run(p_instances=expected[0])
    workflow.run(p_instances=expected[1])
    assert not workflow._step_remaining
    assert first == [(0, 1), (2, 3)] and last == [(1,), (3,)]
    pre_admission = []

    def resume():
        pre_admission.append(len(last))
        workflow.play()

    QtCore.QTimer.singleShot(0, resume)
    workflow.run(p_instances=expected[2])
    workflow.pause()
    received = []
    monkeypatch.setattr(
        successor, '_process_ctrl_instance', lambda p_instance: received.append(p_instance)
    )
    message = InstanceEOS()
    workflow.run(p_instances={message.id: ('+', message)})
    assert pre_admission == [2] and last == [(1,), (3,), (5,)]
    assert received == [message] and not workflow._inspecting
    report_summary(
        'Batch steps and EOS',
        'three two-instance packets, one removal per packet',
        'two completed steps, one resumed packet, one uncharged EOS',
    )


# --------------------------------------------------------------------------------------------------
def test_plot_inheritance_and_marker_colors(qt_demo, report_summary):
    """
    Share embedded settings, copy inherited standalone settings and preserve explicit colors.
    """

    # 1. Bind one inherited embedded task and one inherited standalone task.
    from matplotlib.colors import to_rgba

    from mlpro.bf.streams import StreamTask
    from mlpro.bf.various import Log

    class Embedded(StreamTask):
        C_PLOT_STANDALONE = False

    workflow = qt_demo.get_workflow()
    embedded = Embedded(p_name='embedded', p_visualize=True, p_logging=Log.C_LOG_NOTHING)
    standalone = StreamTask(p_name='standalone', p_visualize=True, p_logging=Log.C_LOG_NOTHING)
    workflow.add_task(p_task=embedded)
    workflow.add_task(p_task=standalone)
    workflow.init_plot()

    settings = workflow.get_plot_settings()
    assert embedded.get_plot_settings() is settings
    assert embedded._figure is workflow._figure
    assert standalone.get_plot_settings() is not settings
    assert standalone.get_plot_settings().dark_mode == settings.dark_mode
    assert standalone._figure is not workflow._figure

    # 2. Verify a theme edit retints defaults without replacing the artist or its explicit color.
    embedded.color = 'magenta'
    instance = next(qt_demo._iterator)
    packet = {instance.id: ('+', instance)}
    workflow.update_plot(p_instances=packet)
    embedded.update_plot(p_instances=packet)
    standalone.update_plot(p_instances=packet)
    assert tuple(workflow._plot_3d_plot.get_facecolors()[0]) == to_rgba('#75baff')
    assert tuple(embedded._plot_3d_plot.get_facecolors()[0]) == to_rgba('magenta')
    workflow._edit_plot_option(p_name='dark_mode', p_value=False)
    assert tuple(workflow._plot_3d_plot.get_facecolors()[0]) == to_rgba('blue')
    assert tuple(embedded._plot_3d_plot.get_facecolors()[0]) == to_rgba('magenta')
    assert tuple(standalone._plot_3d_plot.get_facecolors()[0]) == to_rgba('#75baff')
    artist = workflow._plot_3d_plot
    instance = next(qt_demo._iterator)
    workflow.update_plot(p_instances={instance.id: ('+', instance)})
    assert workflow._plot_3d_plot is artist
    report_summary(
        'Figure inheritance',
        'master, embedded task and standalone task',
        'shared theme updated, explicit color kept, standalone copy isolated, 3D artist reused',
    )


# --------------------------------------------------------------------------------------------------
def test_settings_restore_per_owner(qt_demo, monkeypatch, report_summary):
    """
    Restore saved runtime fields and retain geometry and caller-owned startup settings.
    """

    # 1. Save independent edits for the named workflow and history task.
    from matplotlib.backends.qt_compat import QtCore

    from mlpro.bf.plot import Plottable
    from mlpro.bf.streams import StreamTask
    from mlpro.bf.various import Log

    class Embedded(StreamTask):
        C_PLOT_STANDALONE = False

    original = qt_demo.get_workflow()
    embedded = Embedded(p_name='Embedded', p_visualize=True, p_logging=Log.C_LOG_NOTHING)
    original.add_task(p_task=embedded)
    original.init_plot()
    history = original.get_tasks()[0]
    original._edit_plot_option(p_name='force_fg', p_value=True)
    original._edit_plot_option(p_name='force_fg', p_value=False)
    original._edit_plot_option(p_name='show_axes', p_value=False)
    original._edit_plot_option(p_name='step_size', p_value=10)
    original._edit_plot_option(p_name='show_legend', p_value=False)
    history._edit_plot_option(p_name='dark_mode', p_value=True)
    history._edit_plot_option(p_name='plot_horizon', p_value=25)
    original._store_window_geometry()
    config = original._cfg_file
    old_geometry = config.get(p_key=original._cfg_key)
    record = config.get(p_key=original._cfg_key)
    assert record['plot_settings']['show_axes'] is False
    assert config.get(p_key=history._cfg_key)['plot_settings']['dark_mode'] is True
    record['plot_settings'].update(max_fps='invalid', start_paused=False)
    config.set(p_key=original._cfg_key, p_values=record)

    # 2. Simulate restart with the same workflow and task order and a changed initial default.
    ns = runpy.run_path(
        str(
            Path(__file__).parents[3]
            / 'howtos/bf/streams'
            / 'howto_bf_streams_103_interactive_plotting.py'
        )
    )
    restored = ns['build_demo'](p_visualize=True).get_workflow()
    restored.get_plot_settings().force_fg = True
    copy = Embedded(p_name='Embedded', p_visualize=True, p_logging=Log.C_LOG_NOTHING)
    restored.add_task(p_task=copy)

    try:
        restored.init_plot()
        settings = restored.get_plot_settings()
        own = restored.get_tasks()[0].get_plot_settings()
        assert restored._cfg_key == original._cfg_key
        assert copy.get_plot_settings() is settings and own is not settings
        assert not settings.force_fg and not settings.show_axes and settings.step_size == 10
        assert settings.start_paused and settings.max_fps == 25
        assert not settings.show_legend
        assert own.dark_mode and own.plot_horizon == 25 and settings.plot_horizon == 500
        flag = QtCore.Qt.WindowType.WindowStaysOnTopHint
        assert not restored._plot_window.windowFlags() & flag
        assert {k: v for k, v in config.get(p_key=original._cfg_key).items()
                if k != 'plot_settings'} == {k: v for k, v in old_geometry.items()
                                            if k != 'plot_settings'}
        assert restored._prepare_controls() and restored._controls.selector.currentText() == '10'
        assert not restored._playing
    finally:
        restored.remove_plot(p_refresh=False)

    report_summary(
        'Settings restart',
        'named workflow, inherited embedded task and independent task',
        'geometry and validated edits restored, startup and invalid fields preserved',
    )


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_master_updates', [True, False], ids=['step-rate', 'no-master-draw'])
def test_suppressed_draws_keep_controls_responsive(
    qt_demo, monkeypatch, p_master_updates, report_summary
):
    """
    Service native actions during sustained ordinary packets without forcing any draw.
    """

    # 1. Queue native actions from the existing synchronous task loop.
    from matplotlib.backends.qt_compat import QtCore

    workflow = qt_demo.get_workflow()
    task = workflow.get_tasks()[0]
    master_canvas = workflow._figure.canvas
    workflow.get_plot_settings().step_rate = 10000
    task.get_plot_settings().step_rate = 10000
    assert workflow._prepare_controls()
    controls = workflow._controls
    draws = []
    completed = []
    admitted = []
    paused = []
    draw = master_canvas.draw
    if not p_master_updates:
        monkeypatch.setattr(workflow, 'update_plot', lambda **p_kwargs: None)

    def track_draw(*p_args, **p_kwargs):
        draws.append(len(completed))
        return draw(*p_args, **p_kwargs)

    monkeypatch.setattr(master_canvas, 'draw', track_draw)

    def resume():
        paused.append((len(completed), controls.toggle.text()))
        controls.toggle.trigger()

    def pause():
        controls.toggle.trigger()
        QtCore.QTimer.singleShot(0, resume)

    def process(p_instances):
        index = next(iter(p_instances))
        admitted.append(index)
        if index == 31:
            QtCore.QTimer.singleShot(0, pause)
        elif index == 63:
            QtCore.QTimer.singleShot(0, controls.end.trigger)
        completed.append(index)

    monkeypatch.setattr(task, '_run', process)
    QtCore.QTimer.singleShot(0, controls.toggle.trigger)

    # 2. Dispatch whole packets with the original caller's synchronous loop.
    for index in range(70):
        instance = next(qt_demo._iterator)
        assert instance.id == index
        workflow.run(p_instances={instance.id: ('+', instance)})
        if workflow._end_requested:
            break

    assert admitted == completed == list(range(64))
    assert paused == [(32, 'Play')]
    assert not draws and workflow._end_requested
    report_summary(
        'Sparse redraw controls',
        '64 packets, step rate 10000, Qt',
        'Play, Pause and End serviced with zero canvas draws',
    )



# --------------------------------------------------------------------------------------------------
def test_view_selection_keeps_toolbar_and_shared_bindings(qt_demo, report_summary):
    """
    Replace an empty automatic axes without replacing the active workflow toolbar.
    """

    # 1. Bind an automatic ND view and an embedded consumer of its settings.
    from mlpro.bf.streams import StreamTask, StreamWorkflow
    from mlpro.bf.various import Log
    from mlpro.bf.plot import PlotSettings

    class Embedded(StreamTask):
        C_PLOT_STANDALONE = False

    wf = StreamWorkflow(p_name='Autoselect', p_visualize=True,
                        p_range_max=StreamWorkflow.C_RANGE_NONE, p_logging=Log.C_LOG_NOTHING)
    task = Embedded(p_name='Embedded', p_visualize=True, p_logging=Log.C_LOG_NOTHING)
    wf.add_task(p_task=task)
    settings = PlotSettings(p_view='ND', p_force_fg=False)
    wf.set_plot_settings(p_plot_settings=settings)
    wf.init_plot()
    figure, previous_axes = wf._figure, settings.axes
    assert wf._prepare_controls()
    toolbar = wf._controls

    # 2. Send 3D data through the existing admission and initialization paths.
    try:
        wf.step()
        instance = next(qt_demo._iterator)
        wf.run(p_instances={instance.id: ('+', instance)})
        assert settings.axes.name == '3d' and previous_axes not in figure.axes
        assert wf._controls is toolbar and toolbar.step.isEnabled()
        assert task.get_plot_settings() is settings
        assert figure._mlpro_axes == {settings.axes: wf}
        assert wf._plot_3d_plot.axes is task._plot_3d_plot.axes is settings.axes
    finally:
        wf.remove_plot(p_refresh=False)

    report_summary('Shared view initialization', 'ND startup with an embedded stream task',
                   'switched to native 3D on the first packet and kept the toolbar')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_view', ['2D', '3D'], ids=['2d', '3d'])
def test_observation_fading_reuses_scatter(qt_demo, report_summary, p_view):
    """
    Rank visible observations across append, removal and retention.
    """

    # 1. Drive the ordinary plotting entry point with deterministic example observations.
    import math

    import numpy as np
    from matplotlib import rcParams

    workflow = qt_demo.get_workflow()
    view_3d = p_view == '3D'
    if not view_3d:
        workflow.remove_plot(p_refresh=False)
        workflow.init_plot(p_plot_settings=PlotSettings(p_view=p_view, p_view_autoselect=False))
    artist_name = '_plot_3d_plot' if view_3d else '_plot_2d_plot'
    settings = workflow.get_plot_settings()
    settings.step_rate = 100
    settings.data_horizon = 3
    settings.plot_horizon = 2
    settings.marker_shape = 'o'
    settings.marker_alpha = 0.5
    observations = [next(qt_demo._iterator) for _ in range(5)]
    first = observations[0]
    workflow.update_plot(p_instances={first.id: ('+', first)})
    scatter = getattr(workflow, artist_name)
    assert list(settings.axes.collections) == [scatter]
    assert not settings.axes.lines
    if view_3d:
        assert not scatter.get_depthshade()
        workflow._edit_plot_option(p_name='view_3d_depthshade', p_value=True)
        workflow._edit_plot_option(p_name='view_3d_depthshade_minalpha', p_value=0.75)
        assert scatter.get_depthshade()
        assert scatter._mlpro_applied_depth == (True, 0.75)
        workflow._edit_plot_option(p_name='view_3d_depthshade', p_value=None)
        assert not scatter.get_depthshade()
    else:
        assert not hasattr(scatter, 'get_depthshade')
    workflow._edit_plot_option(p_name='temporal_fading', p_value=True)
    assert np.allclose(scatter.get_facecolors()[:, 3], [0.5])
    workflow.update_plot(p_instances={item.id: ('+', item) for item in observations[1:4]})
    assert getattr(workflow, artist_name) is scatter
    assert workflow._plot_inst_ids == [item.id for item in observations[1:4]]
    workflow._figure.canvas.draw()
    assert len(scatter._offsets3d[0] if view_3d else scatter.get_offsets()) == 2
    workflow._edit_plot_option(p_name='plot_horizon', p_value=0)
    weight = (math.exp(-2) - math.exp(-4)) / (1 - math.exp(-4))
    assert settings.fading_curve == 'exponential'
    assert np.allclose(np.sort(scatter.get_facecolors()[:, 3]), [0.05, 0.05 + 0.45 * weight, 0.5])

    # 2. Remove an interior observation and add one at the end of the retained order.
    workflow._edit_plot_option(p_name='fading_curve', p_value='linear')
    middle, newest = observations[2], observations[4]
    workflow.update_plot(p_instances={middle.id: ('-', middle), newest.id: ('+', newest)})
    assert workflow._plot_inst_ids == [observations[i].id for i in (1, 3, 4)]
    workflow._figure.canvas.draw()
    assert np.allclose(np.sort(scatter.get_facecolors()[:, 3]), [0.05, 0.275, 0.5])

    # 3. Toggle fading and style while retaining the same scatter and limits.
    axes = settings.axes
    limits = (axes.get_xlim(), axes.get_ylim())
    if view_3d:
        limits += (axes.get_zlim(),)
        workflow._edit_plot_option(p_name='view_3d_depthshade_minalpha', p_value=0.75)
        assert not scatter.get_depthshade()
        workflow._edit_plot_option(p_name='view_3d_depthshade', p_value=True)
        assert scatter.get_depthshade()
        assert scatter._mlpro_applied_depth == (True, 0.75)
        workflow._edit_plot_option(p_name='view_3d_depthshade_minalpha', p_value=None)
        assert scatter._mlpro_applied_depth == (True, rcParams['axes3d.depthshade_minalpha'])
    # Restrict and expand the visible tail without changing the retained data or limits.
    if view_3d:
        workflow._edit_plot_option(p_name='view_3d_depthshade', p_value=False)
    retained = workflow._plot_inst_ids.copy()
    for horizon, count in ((2, 2), (1, 1), (0, 3), (10, 3), (-1, 3)):
        workflow._edit_plot_option(p_name='plot_horizon', p_value=horizon)
        assert workflow._plot_inst_ids == retained
        if view_3d:
            coords = np.column_stack(scatter._offsets3d)
            expected = np.column_stack((workflow._plot_3d_xdata, workflow._plot_3d_ydata,
                                        workflow._plot_3d_zdata))[-count:]
        else:
            coords = scatter.get_offsets()
            expected = np.column_stack((workflow._plot_2d_xdata, workflow._plot_2d_ydata))[-count:]
        assert np.allclose(coords, expected)
        assert np.allclose(np.sort(scatter.get_facecolors()[:, 3]),
                           np.linspace(0.05, 0.5, count) if count > 1 else [0.5])
        assert (axes.get_xlim(), axes.get_ylim()) == limits[:2]
        if view_3d:
            assert axes.get_zlim() == limits[2]
    workflow._edit_plot_option(p_name='plot_horizon', p_value=0)
    if view_3d:
        workflow._edit_plot_option(p_name='view_3d_depthshade', p_value=True)
    workflow._edit_plot_option(p_name='temporal_fading', p_value=False)
    assert getattr(workflow, artist_name) is scatter and list(axes.collections) == [scatter]
    if view_3d:
        assert scatter.get_depthshade()
    current_limits = (axes.get_xlim(), axes.get_ylim())
    if view_3d:
        current_limits += (axes.get_zlim(),)
    assert limits == current_limits
    workflow._edit_plot_option(p_name='marker_shape', p_value=None)
    workflow._edit_plot_option(p_name='marker_alpha', p_value=None)
    from matplotlib.markers import MarkerStyle

    plus = MarkerStyle('+')
    assert np.array_equal(
        scatter.get_paths()[0].vertices, plus.get_path().transformed(plus.get_transform()).vertices
    )
    assert list(scatter.get_sizes()) == [16]
    workflow.update_plot(p_instances={observations[i].id: ('-', observations[i])
                                      for i in (1, 3, 4)})
    assert not workflow._plot_inst_ids
    workflow._figure.canvas.draw()
    assert len(scatter.get_offsets()) == 0
    if view_3d:
        workflow._remove_plot_3d()
    else:
        workflow._remove_plot_2d()
    assert scatter not in axes.collections
    report_summary(f'{p_view} stream fading', 'Singleton, retention, removal and two curves',
                   'Scatter identity, style restoration, empty history and cleanup verified')


# --------------------------------------------------------------------------------------------------
def test_qt_data_point_choices_and_eligibility(qt_demo, report_summary):
    """
    Preserve custom saved colors and expose point controls only on eligible views.
    """

    # 1. Open a 3D binding with a saved color outside the standard named swatches.
    from matplotlib.backends.qt_compat import QtWidgets
    from mlpro.bf.streams import StreamTask

    class MarkerTask(StreamTask):
        C_PLOT_ACTIVE = True

    workflow = qt_demo.get_workflow()
    figure = workflow._figure
    settings = workflow.get_plot_settings()
    custom = (0.13, 0.27, 0.39, 0.42)
    workflow._edit_plot_option(p_name='marker_edge_color', p_value=custom)
    item = next(qt_demo._iterator)
    workflow.update_plot(p_instances={item.id: ('+', item)})
    scatter = workflow._plot_3d_plot
    workflow._plot_backend._show_settings(p_plot=workflow)
    dialog = figure.canvas._mlpro_settings_dialog

    def groups():
        return {widget.text(): widget for widget in dialog.findChildren(QtWidgets.QToolButton)}

    groups_3d = groups()
    parent = groups_3d['2D/3D Data Points']
    fading = groups_3d['Temporal Fading']
    styling = groups_3d['Marker Style']
    assert not parent.isChecked() and not fading.isVisible() and not styling.isVisible()
    parent.click()
    assert fading.isVisible() and styling.isVisible()
    fading.click()
    assert fading.isChecked() and not styling.isChecked()
    styling.click()
    assert fading.isChecked() and styling.isChecked()
    choices = dialog.findChild(QtWidgets.QComboBox, 'marker_edge_color')
    assert choices.currentData() == custom
    assert choices.currentText().startswith('Current')
    assert not choices.itemIcon(choices.currentIndex()).isNull()
    shape = dialog.findChild(QtWidgets.QComboBox, 'marker_shape')
    assert shape.itemText(0) == 'Default'
    assert shape.findData('o') >= 0 and not shape.itemIcon(shape.findData('o')).isNull()

    scroll = dialog.findChild(QtWidgets.QScrollArea)
    form = scroll.widget()
    toggle = dialog.findChild(QtWidgets.QCheckBox, 'temporal_fading')
    dialog.resize(dialog.width(), 360)
    QtWidgets.QApplication.processEvents()
    scroll.ensureWidgetVisible(toggle)
    value = scroll.verticalScrollBar().value()
    assert value > 0
    for target in (True, False):
        toggle.click()
        figure.canvas.draw()
        assert settings.temporal_fading is target
        assert workflow._plot_3d_plot is scatter
        assert scroll.widget() is form and scroll.verticalScrollBar().value() == value
        assert all(group.isChecked() for group in (parent, fading, styling))

    # 2. Switch views in the same editor without overwriting the custom value.
    selector = dialog.findChild(QtWidgets.QComboBox, 'mlpro-settings-target')
    for view in ('2D', 'ND'):
        task = MarkerTask(p_visualize=True)
        other = PlotSettings(p_view=view, p_axes=figure.add_subplot(122))
        task.init_plot(p_figure=figure, p_plot_settings=other)
        try:
            selector.setCurrentIndex(selector.findData(other))
            assert '2D/3D Data Points' in groups()
            assert '3D Camera and Depth Shading' in groups()
            assert list(groups()).index('Marker Style') < list(groups()).index('Temporal Fading')
        finally:
            task.remove_plot(p_refresh=False)
    selector.setCurrentIndex(selector.findData(settings))
    choices = dialog.findChild(QtWidgets.QComboBox, 'marker_edge_color')
    assert choices.currentData() == settings.marker_edge_color == custom
    restored = PlotSettings(p_view='3D')
    config, key = settings._plot_config
    restored._restore_options(p_config=config, p_key=key)
    assert restored.marker_edge_color == custom
    choices.setCurrentIndex(0)
    assert settings.marker_edge_color is None
    report_summary('Qt visual marker choices', '3D, 2D, ND and a custom RGBA color',
                   'Nested controls, icons, persistence and Default verified')


# --------------------------------------------------------------------------------------------------
def test_normalizer_3d_scatter_uses_renormalized_history(qt_demo, monkeypatch, report_summary):
    """
    Render the normalizer's retained coordinates after a parameter change.
    """

    # 1. Update a retained 3D packet through the normalizer's inherited plot path.
    import numpy as np
    from mlpro.oa.streams.tasks.normalizers.minmax import NormalizerMinMax

    task = NormalizerMinMax(p_visualize=True)
    workflow = qt_demo.get_workflow()
    figure = workflow._figure
    axes = figure.add_subplot(122, projection='3d')
    task.init_plot(
        p_figure=figure, p_plot_settings=PlotSettings(p_view='3D', p_axes=axes, p_step_rate=100),
    )
    try:
        first, second = next(qt_demo._iterator), next(qt_demo._iterator)
        task.update_plot(p_instances={first.id: ('+', first)})
        artist = task._plot_3d_plot
        expected = np.array([task._plot_3d_xdata[0], task._plot_3d_ydata[0]]) + 10

        def renormalize(p_data, p_dim):
            p_data[:] = [value + 10 for value in p_data]

        monkeypatch.setattr(task, 'renormalize', renormalize)
        task._update_plot_data_3d()
        task.update_plot(p_instances={second.id: ('+', second)})
        assert task._plot_3d_plot is artist
        assert np.allclose(artist.get_offsets()[0], expected)
        assert not axes.lines
    finally:
        task.remove_plot(p_refresh=False)

    report_summary('Normalizer 3D scatter', 'MinMax retained history and a new observation',
                   'Renormalized coordinates reached the same native artist')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_boundary', ['exhaustion', 'end'])
def test_recording_at_workflow_boundaries(qt_demo, monkeypatch, tmp_path, report_summary, p_boundary):
    """
    Finalize independent figure recordings at a workflow boundary and count host input once.
    """

    # 1. Step a batch through master, shared task and independent task.
    from matplotlib.animation import PillowWriter
    from matplotlib.backends.qt_compat import QtWidgets

    from mlpro.bf.streams import StreamTask
    from mlpro.bf.various import Log

    class Embedded(StreamTask):
        C_PLOT_STANDALONE = False

        def _run(self, p_instances):
            p_instances.clear()

    workflow = qt_demo.get_workflow()
    embedded = Embedded(p_name='embedded', p_visualize=True, p_logging=Log.C_LOG_NOTHING)
    workflow.add_task(p_task=embedded)
    workflow.init_plot()
    workflow._edit_plot_option(p_name='wait_at_end', p_value=False)
    history = workflow.get_tasks()[0]
    master_session = workflow._plot_backend._get_session(p_figure=workflow._figure)
    history_session = history._plot_backend._get_session(p_figure=history._figure)
    assert embedded._figure is workflow._figure
    assert master_session is not history_session
    events = []
    destination = [tmp_path / 'master.gif', tmp_path / 'history.gif']

    def setup(p_writer, fig, outfile, dpi):
        p_writer.fig, p_writer.outfile, p_writer.dpi = fig, outfile, dpi
        events.append((fig, 'setup'))

    def grab(p_writer):
        events.append((p_writer.fig, 'grab'))

    def finish(p_writer):
        p_writer.outfile.write_bytes(b'complete')
        events.append((p_writer.fig, 'finish'))

    monkeypatch.setattr(PillowWriter, 'setup', setup)
    monkeypatch.setattr(PillowWriter, 'grab_frame', grab)
    monkeypatch.setattr(PillowWriter, 'finish', finish)
    paths = iter(destination)
    monkeypatch.setattr(QtWidgets.QFileDialog, 'getSaveFileName', lambda *_: (str(next(paths)), ''))
    for plot, session in ((workflow, master_session), (history, history_session)):
        plot._edit_plot_option(p_name='video_format', p_value='GIF')
        plot._edit_plot_option(p_name='video_enabled', p_value=True)
        plot.get_plot_settings().step_rate = 1
        plot.get_plot_settings().max_fps = 0
        session.record_action.trigger()

    assert workflow._prepare_controls()
    assert not master_session._refresh_active and not history_session._refresh_active
    workflow.step()
    assert master_session._refresh_active and history_session._refresh_active
    samples = [next(qt_demo._iterator) for _ in range(3)]
    workflow.run(p_instances={item.id: ('+', item) for item in samples})
    assert master_session.instances == history_session.instances == 3
    assert master_session._instance_widgets[0].text() == '3'
    assert history_session._instance_widgets[0].text() == '3'
    assert workflow._step_remaining == 0
    assert not master_session._refresh_active and not history_session._refresh_active
    for session in (master_session, history_session):
        assert [operation for figure, operation in events if figure is session.figure] == [
            'setup', 'grab',
        ]
        session.complete_refresh()
        assert [operation for figure, operation in events if figure is session.figure] == [
            'setup', 'grab',
        ]

    # 2. Flush pending frames at exhaustion or End before releasing the writers.
    if p_boundary == 'exhaustion':
        eos = InstanceEOS()
        workflow.run(p_instances={eos.id: ('+', eos)})
        assert workflow._controls.exhausted
    else:
        workflow.end()
        workflow.run(p_instances={samples[-1].id: ('+', samples[-1])})
    for session, output in zip((master_session, history_session), destination):
        assert [operation for figure, operation in events if figure is session.figure] == [
            'setup', 'grab', 'finish'
        ]
        assert output.read_bytes() == b'complete'
        assert session.writer is None and session.instances == 3
    report_summary('Workflow recording boundary', p_boundary,
                   'Master and independent task finalized after their pending refresh')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_task', ['minmax', 'z-transform', 'moving-average'])
def test_nd_history_numeric_features_and_renormalization(
    qt_demo, monkeypatch, report_summary, p_task
):
    """
    Preserve retention, timestamp conversion and feature indices in an adaptive ND plot.
    """

    # 1. Bind numeric and non-numeric dimensions in the same feature space.
    from datetime import timedelta
    from types import SimpleNamespace

    import numpy as np

    from mlpro.bf.math import Element, ESpace
    from mlpro.bf.streams import Feature, Instance
    from mlpro.bf.various import Log
    from mlpro.oa.streams.tasks.normalizers.minmax import NormalizerMinMax
    from mlpro.oa.streams.tasks.normalizers.ztrans import NormalizerZTransform
    from mlpro.oa.streams.tasks.statistics.moving_average import MovingAverage

    space = ESpace()
    for name, base_set in (('x', 'R'), ('label', 'DO'), ('y', 'R')):
        space.add_dim(Feature(p_name_short=name, p_base_set=base_set, p_logging=Log.C_LOG_NOTHING))

    def observation(p_id, p_x, p_y):
        element = Element(p_set=space)
        element.set_values(p_values=[p_x, 'class', p_y])
        instance = Instance(p_feature_data=element, p_tstamp=timedelta(seconds=p_id))
        instance.set_id(p_id=p_id)
        return instance

    figure = qt_demo.get_workflow()._figure
    axes = figure.add_subplot(122)
    settings = PlotSettings(
        p_view='ND', p_axes=axes, p_view_autoselect=False, p_plot_horizon=2, p_data_horizon=3,
    )
    task_type = {
        'minmax': NormalizerMinMax, 'z-transform': NormalizerZTransform,
        'moving-average': MovingAverage,
    }[p_task]
    task = task_type(p_visualize=True, p_logging=Log.C_LOG_NOTHING)
    task.init_plot(p_figure=figure, p_plot_settings=settings)
    try:
        # 2. Trim an extreme value and check native line coordinates and drawable limits.
        first = observation(0, -50, 80)
        second = observation(1, 2, 20)
        third = observation(2, 3, 30)
        fourth = observation(3, 4, 40)
        task.update_plot(p_instances={item.id: ('+', item) for item in (first, second, third, fourth)})
        x_line, y_line = axes.lines
        assert task._plot_inst_ids == [1, 2, 3]
        assert list(x_line.get_xdata()) == [1, 2, 3]
        assert list(x_line.get_ydata()) == [2, 3, 4]
        assert list(y_line.get_ydata()) == [20, 30, 40]
        assert axes.get_xlim() == (2, 3)
        assert axes.get_ylim() == (2, 40)

        # 3. Renormalize both retained features using their original feature-space indices.
        dimensions = []

        def renormalize(p_data, p_dim):
            dimensions.append(p_dim)
            p_data[:] = [value + 10 * (p_dim + 1) for value in p_data]

        if p_task == 'moving-average':
            task._update_plot_data_nd(p_normalizer=SimpleNamespace(renormalize=renormalize))
        else:
            monkeypatch.setattr(task, 'renormalize', renormalize)
            task._update_plot_data_nd()
        task.update_plot(p_instances={second.id: ('-', second)})
        assert dimensions == [0, 2]
        assert list(axes.lines) == [x_line, y_line]
        assert np.array_equal(x_line.get_xdata(), [2, 3])
        assert np.array_equal(x_line.get_ydata(), [13, 14])
        assert np.array_equal(y_line.get_ydata(), [60, 70])
        assert axes.get_ylim() == (13, 70)
    finally:
        task.remove_plot(p_refresh=False)

    report_summary('ND history and renormalization', '3 retained samples, 2 numeric features',
                   'Native lines, exact limits, source column indices and retention verified')


# --------------------------------------------------------------------------------------------------
def test_preconfigure_stream_modes_before_data(qt_demo, report_summary):
    """
    Persist inactive view settings and apply them after first-data view selection.
    """

    from matplotlib.backends.qt_compat import QtWidgets
    from mlpro.bf.streams import StreamTask
    from mlpro.bf.various import Log

    task = StreamTask(p_name='Mode settings', p_visualize=True, p_logging=Log.C_LOG_NOTHING)
    settings = PlotSettings(p_view='2D')
    task.init_plot(p_plot_settings=settings)
    try:
        figure = task._figure
        session = task._plot_backend._get_session(p_figure=figure)
        task._plot_backend._show_settings(p_plot=task)
        dialog = figure.canvas._mlpro_settings_dialog
        assert dialog.findChild(QtWidgets.QLineEdit, 'plot_horizon') is not None
        projection = dialog.findChild(QtWidgets.QComboBox, 'view_3d_projection')
        assert projection is not None
        frames = session.frames
        projection.setCurrentIndex(projection.findData('ortho'))
        task._edit_plot_option(p_name='view_3d_depthshade', p_value=True)
        assert session.frames == frames and settings.axes.name != '3d'
        task._edit_plot_option(p_name='plot_horizon', p_value=17)
        assert session.frames == frames + 1 and settings.axes.name != '3d'
        assert settings.plot_horizon == 17

        item = next(qt_demo._iterator)
        task.update_plot(p_instances={item.id: ('+', item)})
        assert settings.view == '3D' and settings.axes.name == '3d'
        assert task._plot_3d_plot.get_depthshade()
        assert settings.axes._focal_length == float('inf')
        assert session.updates == 1
        config, key = settings._plot_config
        saved = PlotSettings(p_view='ND')
        saved._restore_options(p_config=config, p_key=key)
        assert saved.plot_horizon == 17 and saved.view_3d_projection == 'ortho'
    finally:
        task.remove_plot(p_refresh=False)

    report_summary('Mode settings before data', '2D to automatic 3D selection',
                   'Stored 3D settings activated and visible history persisted')


# --------------------------------------------------------------------------------------------------
def test_shared_and_delegated_update_metrics(qt_demo, monkeypatch, report_summary):
    """
    Count every admitted update on shared and independent figures.
    """

    from mlpro.bf.various import Log
    from mlpro.oa.streams.tasks.statistics.moving_average import MovingAverage

    workflow = qt_demo.get_workflow()
    figure = workflow._figure
    session = workflow._plot_backend._get_session(p_figure=figure)
    history = workflow.get_tasks()[0]
    history_session = history._plot_backend._get_session(p_figure=history._figure)
    average = MovingAverage(p_visualize=True, p_logging=Log.C_LOG_NOTHING)
    average.init_plot(p_figure=figure, p_plot_settings=workflow.get_plot_settings())
    try:
        # 1. Delegate through the real crosshair wrapper without requiring computed coordinates.
        methods = average.crosshair._plot_methods
        initialize, _, remove = methods['3D']
        monkeypatch.setitem(methods, '3D', (initialize, lambda **p_kwargs: False, remove))
        item = next(qt_demo._iterator)
        packet = {item.id: ('+', item)}
        start = session.updates
        average.update_plot(p_instances=packet)
        assert session.updates == start + 2
        workflow.update_plot(p_instances=packet)
        history.update_plot(p_instances=packet)
        assert session.updates == start + 3 and history_session.updates == 1

        # 2. Intercept an exhaustion packet before update dispatch.
        eos = InstanceEOS()
        average.update_plot(p_instances={eos.id: ('+', eos)})
        assert session.updates == start + 3
    finally:
        average.remove_plot(p_refresh=False)

    workflow.update_plot(p_instances=packet)
    assert session.updates == start + 4

    report_summary('Shared update accounting', 'Workflow, crosshair delegate and separate history',
                   'Verified one count per admitted call and no count for end of stream')


# --------------------------------------------------------------------------------------------------
def test_preconfigured_history_applies_after_nd_selection(qt_demo, report_summary):
    """
    Apply the preselected history horizon when the first packet selects ND.
    """

    from mlpro.bf.math import Element, ESpace
    from mlpro.bf.streams import Feature, Instance, StreamTask
    from mlpro.bf.various import Log

    task = StreamTask(p_name='ND settings', p_visualize=True, p_logging=Log.C_LOG_NOTHING)
    settings = PlotSettings(p_view='2D')
    task.init_plot(p_plot_settings=settings)
    try:
        task._edit_plot_option(p_name='plot_horizon', p_value=2)
        task._edit_plot_option(p_name='marker_shape', p_value='o')
        space = ESpace()
        for index in range(4):
            space.add_dim(Feature(p_name_short=f'x{index}', p_logging=Log.C_LOG_NOTHING))
        for index in range(4):
            data = Element(p_set=space)
            data.set_values(p_values=[index, index + 1, index + 2, index + 3])
            observation = Instance(p_feature_data=data, p_tstamp=index)
            observation.set_id(p_id=index)
            task.update_plot(p_instances={index: ('+', observation)})
        assert settings.view == 'ND'
        assert settings.axes.get_xlim() == (2, 3)
        assert len(settings.axes.lines) == 4 and not settings.axes.collections
        assert settings.marker_shape == 'o'
    finally:
        task.remove_plot(p_refresh=False)

    report_summary('Preconfigured ND horizon', 'Automatic 2D-to-ND transition',
                   'Saved horizon applied and point style kept inactive')


# --------------------------------------------------------------------------------------------------
def test_stream_status_tooltips(qt_demo, report_summary):
    """
    Display native hover tooltips for all five stream metrics.
    """

    from matplotlib.backends.qt_compat import QtCore, QtGui, QtWidgets

    workflow = qt_demo.get_workflow()
    session = workflow._plot_backend._get_session(p_figure=workflow._figure)
    metrics = (session._instance_widgets[0], *session.labels)
    assert [label.parentWidget().layout().itemAt(0).widget().text().rstrip(':') for label in metrics] == [
        'Instances', 'Updates', 'Artists', 'Frames', 'FPS',
    ]
    window = session.window
    window.raise_()
    window.activateWindow()
    QtWidgets.QApplication.processEvents()
    for label in metrics:
        assert label.toolTip(), f'Missing tooltip for {label.text()}'
        QtWidgets.QToolTip.hideText()
        # Deliver the native tooltip event without relying on pointer focus or hover timing.
        pos = label.rect().center()
        event = QtGui.QHelpEvent(QtCore.QEvent.Type.ToolTip, pos, label.mapToGlobal(pos))
        QtWidgets.QApplication.sendEvent(label, event)
        QtWidgets.QApplication.processEvents()
        assert QtWidgets.QToolTip.isVisible(), f'No native tooltip for {label.text()}'
        assert QtWidgets.QToolTip.text() == label.toolTip()
        QtWidgets.QToolTip.hideText()
    report_summary('Stream status tooltips', 'Five native Qt labels',
                   'All metric tooltips appeared on native tooltip events')
