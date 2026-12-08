# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : test.10_unit_tests.bf.plot
# -- Module  : test_01_plot_settings.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-08  1.0.0     DA       Verify native plot settings and the binding lifecycle
# --                                - Simulate draw duration on a shared figure
# --------------------------------------------------------------------------------------------------

"""
Ver. 1.0.0 (2026-12-08)

Verify native plotting and settings without a stream workflow.
"""

import os

import pytest

from mlpro.bf.exceptions import ParamError
from mlpro.bf.plot import Plottable, PlotSettings


# Public API
__all__ = []



# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class Visual(Plottable):
    """
    Expose the native plot lifecycle for focused tests.
    """

    C_PLOT_ACTIVE = True


# --------------------------------------------------------------------------------------------------
@pytest.fixture
def qt_plot(monkeypatch, tmp_path):
    """
    Open a 3D Qt plot with isolated configuration storage.
    """

    # 1. Use only a display-backed QtAgg session for the native tests.
    from pathlib import Path

    if not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY') or os.name == 'nt'):
        pytest.skip('Qt smoke test requires a desktop display')

    import matplotlib.pyplot as plt

    monkeypatch.setattr(Path, 'home', classmethod(lambda cls: tmp_path))
    plot = Visual(p_visualize=True)
    if not plot.get_visualization() or plt.get_backend().lower() != 'qtagg':
        pytest.skip('QtAgg required')

    plot.init_plot(
        p_plot_settings=PlotSettings(p_view='3D', p_dark_mode=True, p_3d_auto_rotate_azim=1.5)
    )
    try:
        yield plot
    finally:
        plot.remove_plot(p_refresh=False)
        plt.close('all')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    'p_options',
    [
        pytest.param({'p_max_fps': -1}, id='negative-ceiling'),
        pytest.param({'p_max_instances_per_sec': -1}, id='negative-ips'),
        pytest.param({'p_max_instances_per_sec': float('inf')}, id='non-finite-ips'),
        pytest.param({'p_show_legend': 1}, id='non-boolean-legend'),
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
def test_refresh_ceiling_and_axes_ownership(qt_plot, monkeypatch, report_summary):
    """
    Apply the host ceiling only after the step and dirty checks.
    """

    # 1. Create a second independently configured axes on the master figure.
    from mlpro.bf.plot import Plottable
    from mlpro.bf.plot import basics

    class Embedded(Plottable):
        C_PLOT_ACTIVE = True

    workflow = qt_plot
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
    assert calls == ['flush']
    calls.clear()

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
@pytest.mark.parametrize('p_duration', [10, 60], ids=['10-ms', '60-ms'])
def test_refresh_ceiling_measures_draw_starts(qt_plot, monkeypatch, p_duration, report_summary):
    """
    Include the time spent drawing in the figure host's 40 ms interval.
    """

    # 1. Simulate a renderer with a known duration on an independently configured plot.
    from mlpro.bf.plot import basics

    host = qt_plot
    figure = host._figure
    guest = Visual(p_visualize=True)
    guest.init_plot(
        p_figure=figure,
        p_plot_settings=PlotSettings(p_view='3D', p_pos_x=2, p_id=2, p_max_fps=0),
    )
    now = [0]
    calls = []

    def draw():
        assert figure._mlpro_last_draw == now[0] / 1000
        calls.append(('draw', now[0]))
        now[0] += p_duration

    monkeypatch.setattr(basics, 'monotonic', lambda: now[0] / 1000)
    monkeypatch.setattr(figure.canvas, 'draw', draw)
    monkeypatch.setattr(figure.canvas, 'flush_events', lambda: calls.append(('flush', now[0])))

    # 2. Draw first at zero, then request a draw from the guest on the same figure.
    host.get_plot_settings()._refresh_required = True
    host.refresh_plot()
    assert calls == [('draw', 0), ('flush', p_duration)]
    assert figure._mlpro_last_draw == 0

    settings = guest.get_plot_settings()
    settings._refresh_required = True
    if p_duration == 10:
        for before_boundary in (10, 39):
            now[0] = before_boundary
            guest.refresh_plot()
            assert calls[-1] == ('flush', now[0])
            assert settings._refresh_required
            assert figure._mlpro_last_draw == 0
        assert [time for action, time in calls if action == 'draw'] == [0]
        now[0] = 40

    second_start = now[0]
    guest.refresh_plot()
    assert calls[-2:] == [('draw', second_start), ('flush', second_start + p_duration)]
    assert not settings._refresh_required
    assert figure._mlpro_last_draw == second_start / 1000

    # 3. Disabling the host ceiling admits the guest again immediately.
    host.get_plot_settings().max_fps = 0
    settings._refresh_required = True
    guest.refresh_plot()
    assert calls[-2:] == [
        ('draw', second_start + p_duration),
        ('flush', second_start + 2 * p_duration),
    ]
    guest.remove_plot(p_refresh=False)
    report_summary(
        'Draw-start refresh interval',
        f'25 FPS and two plot settings, simulated {p_duration} ms draw',
        f'second draw starts at {second_start} ms, uncapped draw starts at once',
    )


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_view', ['2D', '3D', 'ND'])
@pytest.mark.parametrize(
    'p_show_axes,p_show_grids',
    [
        pytest.param(True, True, id='axes-grid'),
        pytest.param(False, True, id='grid-only'),
        pytest.param(True, False, id='axes-only'),
        pytest.param(False, False, id='neither'),
    ],
)
def test_axes_and_grids_after_draw(
    qt_plot, monkeypatch, p_view, p_show_axes, p_show_grids, report_summary
):
    """
    Verify independent axes visibility, with actual native grid drawing.
    """

    # 1. Bind an explicit axes with a custom decoration state and a retained artist.
    figure = qt_plot._figure
    axes = figure.add_subplot(1, 2, 2, projection='3d' if p_view == '3D' else None)
    if p_view == '3D':
        axes.xaxis.set_ticks_position('upper')
        axes.xaxis.set_label_position('lower')
        (artist,) = axes.plot([0, 1], [1, 0], [1, 2])
        gridlines = axes.xaxis.gridlines
    else:
        axes.set_xticks([0, 0.5, 1])
        axes.xaxis.tick_top()
        axes.spines['top'].set_visible(False)
        (artist,) = axes.plot([0, 1], [1, 0])
        gridlines = axes.xaxis.get_gridlines()[0]

    settings = PlotSettings(
        p_view=p_view,
        p_axes=axes,
        p_force_fg=False,
        p_show_axes=p_show_axes,
        p_show_grids=p_show_grids,
    )
    plot = Visual(p_visualize=True)
    plot.init_plot(p_figure=figure, p_plot_settings=settings)
    calls = []
    draw = gridlines.draw

    def track(p_renderer):
        if gridlines.get_visible():
            calls.append(True)
        draw(p_renderer)

    monkeypatch.setattr(gridlines, 'draw', track)

    # 2. Draw and verify the actual grid and the native decoration state.
    figure.canvas.draw()
    assert bool(calls) is p_show_grids
    if p_view == '3D':
        assert axes.xaxis.get_ticks_position() == ('upper' if p_show_axes else 'none')
        assert axes.xaxis.get_label_position() == ('lower' if p_show_axes else 'none')
    else:
        assert axes.xaxis.get_tick_params()['top'] is p_show_axes
        assert axes.xaxis.label.get_visible() is p_show_axes
        assert not axes.spines['top'].get_visible()

    # 3. Restore decorations without replacing axes or the plotted data.
    plot._edit_plot_option(p_name='show_axes', p_value=True)
    figure.canvas.draw()
    assert settings.axes is axes and artist.axes is axes and len(axes.lines) == 1
    if p_view == '3D':
        assert axes.xaxis.get_ticks_position() == 'upper'
        assert axes.xaxis.get_label_position() == 'lower'
    else:
        assert axes.xaxis.get_tick_params()['top'] and not axes.spines['top'].get_visible()
    plot.remove_plot(p_refresh=False)
    assert axes in figure.axes and artist.axes is axes
    report_summary(
        'Axes and grids',
        f'{p_view}, axes={p_show_axes}, grids={p_show_grids}',
        'native grid and decoration states verified after drawing',
    )


# --------------------------------------------------------------------------------------------------
def test_dynamic_binding_releases_removed_owners(qt_plot, report_summary):
    """
    Promote the surviving axes and figure owner and release removed references.
    """

    # 1. Populate shared external axes and bind two explicitly configured plots.
    from gc import collect
    from weakref import ref

    from matplotlib import pyplot as plt
    from matplotlib.backends.qt_compat import QtCore

    figure, second = plt.figure(), plt.figure()
    axes = figure.add_subplot()
    replacement = second.add_subplot()
    (artist,) = axes.plot([0, 1], [1, 2])
    first = Visual(p_visualize=True)
    survivor = Visual(p_visualize=True)
    first_settings = PlotSettings(p_view='2D', p_axes=axes, p_dark_mode=True)
    survived = PlotSettings(p_view='2D', p_axes=axes, p_dark_mode=False)
    first.init_plot(p_figure=figure, p_plot_settings=first_settings)
    survivor.init_plot(p_figure=figure, p_plot_settings=survived)
    reference = ref(first)
    first._plot_backend._show_settings(p_plot=first)
    assert figure._mlpro_axes[axes] is first and figure._mlpro_settings is first_settings

    # 2. Remove and collect the first owner while keeping the native axes and artist.
    first.remove_plot(p_refresh=False)
    first.remove_plot(p_refresh=False)
    del first
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
    collect()
    assert reference() is None
    assert not first_settings._registered_obj
    assert figure._mlpro_axes[axes] is survivor and figure._mlpro_settings is survived
    assert artist.axes is axes

    # 3. Reassign and re-add the surviving plot without retaining its old binding.
    survivor.init_plot(
        p_figure=second, p_plot_settings=PlotSettings(p_view='2D', p_axes=replacement)
    )
    assert not figure._mlpro_axes and figure._mlpro_settings is None
    assert not hasattr(figure.canvas, '_mlpro_open_settings_menu')
    assert not survived._registered_obj and artist.axes is axes
    assert second._mlpro_axes[replacement] is survivor
    survivor.remove_plot(p_refresh=False)
    survivor.init_plot(p_figure=figure, p_plot_settings=survived)
    assert figure._mlpro_axes[axes] is survivor and artist.axes is axes
    survivor.remove_plot(p_refresh=False)
    assert axes in figure.axes and not survived._registered_obj
    report_summary(
        'Dynamic plot bindings',
        'two figures, shared explicit 2D axes',
        'promoted survivor, collected removed owner and released final bindings',
    )


# --------------------------------------------------------------------------------------------------
def test_default_and_explicit_foreground(qt_plot, report_summary):
    """
    Apply the default foreground flag and honor an explicit False.
    """

    # 1. Verify native Qt window flags in both settings configurations.
    from matplotlib.backends.qt_compat import QtCore

    flag = QtCore.Qt.WindowType.WindowStaysOnTopHint
    assert qt_plot.get_plot_settings().force_fg
    assert qt_plot._plot_window.windowFlags() & flag
    other = Visual(p_visualize=True)
    other.init_plot(p_plot_settings=PlotSettings(p_view='2D', p_force_fg=False))
    assert not other._plot_window.windowFlags() & flag
    other.remove_plot(p_refresh=False)
    report_summary('Qt foreground', 'default and explicit False', 'native flags match settings')



# --------------------------------------------------------------------------------------------------
def test_geometry_only_record_preserves_settings(qt_plot, monkeypatch, report_summary):
    """
    Recover legacy geometry independently of optional settings records.
    """

    # 1. Store the legacy window-only record.
    figure = qt_plot._figure
    config = qt_plot._cfg_file
    key = qt_plot._cfg_key
    window = qt_plot._plot_window
    window.setGeometry(29, 42, 525, 393)
    qt_plot._store_window_geometry()
    assert 'plot_settings' not in config.get(p_key=key)

    # 2. Open the same window and verify that the configured defaults still apply.
    from matplotlib import pyplot as plt

    settings = PlotSettings(p_view='3D', p_show_grids=False, p_max_fps=15, p_force_fg=False)
    new = Visual(p_visualize=True)
    new.init_plot(p_plot_settings=settings, p_window_title=key)
    assert new._plot_window.geometry().getRect() == (29, 42, 525, 393)
    assert not settings.show_grids and settings.show_axes and settings.max_fps == 15
    new.remove_plot(p_refresh=False)
    qt_plot.remove_plot(p_refresh=False)
    plt.close(figure)
    report_summary('Legacy geometry', 'geometry-only JSON, 3D viewport',
                   'restored geometry and kept initial editable fields')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_view', ['2D', '3D', 'ND'])
def test_legend_visibility(qt_plot, p_view, report_summary):
    """
    Hide, rebuild and restore a native legend without replacing data artists.
    """

    figure = qt_plot._figure
    axes = figure.add_subplot(1, 2, 2, projection='3d' if p_view == '3D' else None)
    plot = Visual(p_visualize=True)
    settings = PlotSettings(p_view=p_view, p_axes=axes, p_show_legend=False)
    plot.init_plot(p_figure=figure, p_plot_settings=settings)
    try:
        (artist,) = axes.plot([0, 1], [1, 0], label='Data')
        settings.create_legend(p_title='Example')
        assert not axes.get_legend().get_visible()
        settings.rebuild_legend()
        assert not axes.get_legend().get_visible()
        plot._edit_plot_option(p_name='show_legend', p_value=True)
        assert axes.get_legend().get_visible()
        plot._edit_plot_option(p_name='show_legend', p_value=False)
        settings.rebuild_legend()
        assert not axes.get_legend().get_visible()
        assert artist.axes is axes and not settings.copy().show_legend
        report_summary('Legend visibility', p_view, 'hide, rebuild, show and hide verified')
    finally:
        plot.remove_plot(p_refresh=False)
