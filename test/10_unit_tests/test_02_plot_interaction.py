# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : test.10_unit_tests
# -- Module  : test_02_plot_interaction.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-07  1.0.0     BA       Verify live plotting and Qt workflow interaction
# --------------------------------------------------------------------------------------------------

"""
Ver. 1.0.0 (2026-12-07)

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
    example = Path(__file__).parents[1] / 'howtos/bf/streams'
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
        plt.close('all')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    'p_options',
    [
        pytest.param({'p_max_fps': -1}, id='negative-ceiling'),
        pytest.param({'p_max_fps': float('nan')}, id='non-finite-ceiling'),
        pytest.param({'p_step_size': 0}, id='zero-step-size'),
        pytest.param({'p_step_rate': 0}, id='zero-step-rate'),
        pytest.param({'p_3d_focal_length': 0}, id='zero-focal-length'),
        pytest.param({'p_3d_box_aspect': (1, 0, 3)}, id='invalid-box-aspect'),
    ],
)
def test_invalid_plot_settings(p_options, report_summary):
    """
    Reject invalid runtime configuration at construction.
    """

    # 1. Apply the same constraints as the editor.
    with pytest.raises(ParamError):
        PlotSettings(p_view=PlotSettings.C_VIEW_3D, **p_options)

    report_summary('Settings validation', str(p_options), 'invalid value rejected')


# --------------------------------------------------------------------------------------------------
def test_refresh_ceiling_and_axes_ownership(qt_demo, monkeypatch, report_summary):
    """
    Apply the host ceiling only after the step and dirty checks.
    """

    # 1. Create a second independently configured axes on the master figure.
    from mlpro.bf.plot import Plottable
    from mlpro.bf.plot import basics

    class Embedded(Plottable):
        C_PLOT_ACTIVE = True

    workflow = qt_demo.get_workflow()
    settings = workflow.get_plot_settings()
    embedded = Embedded(p_visualize=True)
    settings_2 = PlotSettings(
        p_view='3D', p_pos_x=2, p_id=2, p_max_fps=0, p_3d_init_roll=12, p_3d_auto_rotate_roll=2
    )
    embedded.init_plot(p_figure=workflow._figure, p_plot_settings=settings_2)
    assert settings.axes is not settings_2.axes
    assert settings_2.axes.roll == 12

    now = [5.0]
    calls = []
    canvas = workflow._figure.canvas
    monkeypatch.setattr(basics, 'monotonic', lambda: now[0])
    monkeypatch.setattr(canvas, 'draw', lambda: calls.append('draw'))
    monkeypatch.setattr(canvas, 'flush_events', lambda: calls.append('flush'))
    settings._set_option(p_name='max_fps', p_value=4)
    settings._set_option(p_name='step_rate', p_value=2)
    settings._refresh_required = True
    workflow.refresh_plot()
    assert not calls


    # 2. Draw first, suppress an early draw using the host's ceiling and retain demand.
    workflow.refresh_plot()
    assert calls == ['draw', 'flush']
    assert settings_2.axes.roll == 14
    now[0] = 5.24
    settings_2._refresh_required = True
    embedded.refresh_plot()
    assert calls[-1:] == ['flush']
    assert settings_2._refresh_required and settings_2.axes.roll == 14
    now[0] = 5.25
    embedded.refresh_plot()
    assert calls == ['draw', 'flush', 'flush', 'draw', 'flush']
    assert not settings_2._refresh_required
    assert settings_2.axes.roll == 16


    # 3. Preserve a new manual camera position and support unlimited refresh.
    settings.axes.view_init(azim=20, elev=40, roll=17)
    now[0] = 5.55
    settings_2._refresh_required = True
    embedded.refresh_plot()
    assert settings.axes.azim == 21.5 and settings.axes.elev == 40
    settings._set_option(p_name='max_fps', p_value=0)
    settings_2._refresh_required = True
    embedded.refresh_plot()
    assert calls.count('draw') == 4

    embedded.remove_plot(p_refresh=False)
    assert settings_2._last_registered is None
    settings.register(p_plot_obj=workflow)
    assert settings.is_last_registered(p_plot_obj=workflow)
    report_summary(
        'Figure refresh',
        'two independently configured 3D axes, 4 FPS then unlimited',
        'four draws, one flush-only refresh, rotation once per actual draw',
    )


# --------------------------------------------------------------------------------------------------
def test_toolbar_settings_and_final_inspection(qt_demo, tmp_path, monkeypatch, report_summary):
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
            for action in master.canvas.toolbar.actions()
            if action.text().replace('&', '') == p_label
        )

    def start_step():
        assert not hasattr(workflow, '_plot_view_finalized')
        selector = workflow._controls.selector
        selector.setEditText('3')
        selector.lineEdit().editingFinished.emit()
        assert settings.step_size == 3
        button('Step Forward').trigger()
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
        assert not settings.dark_mode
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
        assert workflow._cfg_file.get(p_key=workflow._cfg_key) == geometry
        button('Play').trigger()
        QtCore.QTimer.singleShot(25, guarded(p_action=inspect_end))

    def inspect_end():
        if not workflow._inspecting:
            QtCore.QTimer.singleShot(25, guarded(p_action=inspect_end))
            return
        assert workflow._controls.exhausted and len(workflow._plot_inst_ids) == 160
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
        workflow._figure.canvas.toolbar.hide()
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
    monkeypatch.setattr(successor, '_process_ctrl_instance',
                        lambda p_instance: received.append(p_instance))
    message = InstanceEOS()
    workflow.run(p_instances={message.id: ('+', message)})
    assert pre_admission == [2] and last == [(1,), (3,), (5,)]
    assert received == [message] and not workflow._inspecting
    report_summary('Batch steps and EOS', 'three two-instance packets, one removal per packet',
                   'two completed steps, one resumed packet, one uncharged EOS')



# --------------------------------------------------------------------------------------------------
def test_plot_inheritance_and_marker_colors(qt_demo, report_summary):
    """
    Share embedded settings, copy inherited standalone settings and preserve explicit colors.
    """

    # 1. Bind one inherited embedded task and one inherited standalone task.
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
    assert workflow._plot_3d_plot.get_color() == '#75baff'
    assert embedded._plot_3d_plot.get_color() == 'magenta'
    workflow._edit_plot_option(p_name='dark_mode', p_value=False)
    assert workflow._plot_3d_plot.get_color() == 'blue'
    assert embedded._plot_3d_plot.get_color() == 'magenta'
    assert standalone._plot_3d_plot.get_color() == '#75baff'
    artist = workflow._plot_3d_plot
    instance = next(qt_demo._iterator)
    workflow.update_plot(p_instances={instance.id: ('+', instance)})
    assert workflow._plot_3d_plot is artist
    report_summary(
        'Figure inheritance',
        'master, embedded task and standalone task',
        'shared theme updated, explicit color kept, standalone copy isolated, 3D artist reused',
    )
