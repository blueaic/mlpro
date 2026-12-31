# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : test.10_unit_tests.bf.plot
# -- Module  : test_01_plot_settings.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-08  1.0.0     DA       Verify native plot settings and the binding lifecycle
# -- 2026-12-09  1.1.0     DA       Verify image reuse, plane limits, Qt settings and native hover
# --                                - Simulate draw duration on a shared figure
# --                                - Verify figure recording, status metrics and toolbar branding
# --                                - Verify the dedicated toolbar, resolution choices and rolling FPS
# -- 2026-12-10  1.2.0     DA       Verify fixed framing, toolbar placement and five status metrics
# -- 2026-12-15  1.3.0     DA       Verify waiting FPS pacing and remove IPS validation
# --                                - Verify integer FPS validation
# -- 2026-12-15  1.3.1     DA       Verify native 3D axis drawing transitions
# -- 2026-12-15  1.3.2     DA       Cover repeated Point plot initialization
# -- 2026-12-15  1.3.3     DA       Verify Point position artist reuse
# --------------------------------------------------------------------------------------------------

"""
Ver. 1.3.3 (2026-12-15)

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
        pytest.param({'p_max_fps': 2.5}, id='fractional-ceiling'),
        pytest.param({'p_max_fps': 25.0}, id='float-ceiling'),
        pytest.param({'p_max_fps': True}, id='boolean-ceiling'),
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
def test_refresh_pacing_and_step_rate(qt_plot, monkeypatch, report_summary):
    """
    Pace only requested draws and retain changes across skipped steps.
    """

    from mlpro.bf.plot import basics

    plot = qt_plot
    settings = plot.get_plot_settings()
    figure = plot._figure
    now = [5.0]
    calls = []
    waits = []

    def wait(p_duration):
        waits.append(p_duration)
        now[0] += p_duration

    monkeypatch.setattr(basics, 'monotonic', lambda: now[0])
    monkeypatch.setattr(basics, 'sleep', wait)
    monkeypatch.setattr(figure.canvas, 'draw', lambda: calls.append('draw'))
    monkeypatch.setattr(figure.canvas, 'flush_events', lambda: calls.append('flush'))
    figure._mlpro_last_draw = None
    settings._plot_step_counter = 0
    settings._set_option(p_name='max_fps', p_value=4)
    assert type(settings.max_fps) is int
    settings.step_rate = 2
    settings._refresh_required = True
    azim = settings.axes.azim

    # 1 Skip the first step without waiting or losing pending changes
    plot.refresh_plot()
    assert not calls and not waits
    assert settings._refresh_required and settings.axes.azim == azim


    # 2 Draw immediately on the first eligible step
    plot.refresh_plot()
    assert calls == ['draw', 'flush']
    assert not waits and not settings._refresh_required
    assert settings.axes.azim == pytest.approx(azim + 1.5)


    # 3 Wait for the next eligible draw rather than dropping it
    now[0] = 5.24
    settings._refresh_required = True
    plot.refresh_plot()
    assert not waits and settings._refresh_required
    plot.refresh_plot()
    assert waits == pytest.approx([0.01])
    assert calls == ['draw', 'flush', 'draw', 'flush']
    assert not settings._refresh_required
    assert settings.axes.azim == pytest.approx(azim + 3.0)


    # 4 Avoid waiting or drawing when no changes are pending
    plot.refresh_plot()
    plot.refresh_plot()
    assert len(waits) == 1 and len(calls) == 4

    report_summary('Refresh pacing', '4 FPS, draw step 2',
                   'only eligible dirty draws wait and no requested draw is dropped')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_duration', [10, 60], ids=['10-ms', '60-ms'])
def test_refresh_ceiling_measures_draw_starts(qt_plot, monkeypatch, p_duration, report_summary):
    """
    Include the time spent drawing in the minimum 40 ms draw-start interval.
    """

    from mlpro.bf.plot import basics

    plot = qt_plot
    figure = plot._figure
    settings = plot.get_plot_settings()
    settings.max_fps = 25
    settings.step_rate = 1
    figure._mlpro_last_draw = None
    now = [0.0]
    calls = []
    waits = []

    def draw():
        assert figure._mlpro_last_draw == pytest.approx(now[0])
        calls.append(now[0])
        now[0] += p_duration / 1000

    def wait(p_duration):
        waits.append(p_duration)
        now[0] += p_duration

    monkeypatch.setattr(basics, 'monotonic', lambda: now[0])
    monkeypatch.setattr(basics, 'sleep', wait)
    monkeypatch.setattr(figure.canvas, 'draw', draw)
    monkeypatch.setattr(figure.canvas, 'flush_events', lambda: None)

    # 1 Draw the first frame immediately
    settings._refresh_required = True
    plot.refresh_plot()
    assert calls == [0] and not waits


    # 2 Wait only for the remaining interval before the next draw
    settings._refresh_required = True
    plot.refresh_plot()
    second_start = max(0.04, p_duration / 1000)
    assert calls == pytest.approx([0, second_start])
    assert waits == pytest.approx([0.03] if p_duration == 10 else [])
    assert not settings._refresh_required


    # 3 Disable pacing without changing the refresh demand
    settings.max_fps = 0
    settings._refresh_required = True
    count = len(waits)
    plot.refresh_plot()
    assert len(waits) == count
    assert calls[-1] == pytest.approx(second_start + p_duration / 1000)

    report_summary('Draw-start refresh interval', f'25 FPS, {p_duration} ms draw',
                   f'second draw starts at {second_start * 1000:g} ms')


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
    # 4. Exercise both transitions into and out of the native 3D fast path.
    if p_view == '3D':
        axis_calls = []
        native_draw = axes.xaxis.draw

        def track_axis(p_renderer):
            axis_calls.append(True)
            native_draw(p_renderer)

        monkeypatch.setattr(axes.xaxis, 'draw', track_axis)
        for show_axes, show_grids in (
            (False, False), (False, True), (False, False), (True, False), (True, True)
        ):
            plot._edit_plot_option(p_name='show_axes', p_value=show_axes)
            plot._edit_plot_option(p_name='show_grids', p_value=show_grids)
            axis_calls.clear()
            calls.clear()
            figure.canvas.draw()
            assert bool(axis_calls) is (show_axes or show_grids)
            assert bool(calls) is show_grids
            assert axes.xaxis.get_ticks_position() == ('upper' if show_axes else 'none')
            assert axes.xaxis.get_label_position() == ('lower' if show_axes else 'none')
            assert settings.axes is axes and artist.axes is axes and len(axes.lines) == 1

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
    assert new._plot_window.geometry().getRect()[:2] == (29, 42)
    assert new._plot_window.geometry().getRect()[2:] == (525, 393)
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


# --------------------------------------------------------------------------------------------------
def test_image_style_validation_and_copy(tmp_path, report_summary):
    """
    Reject malformed edits atomically and retain independent image plane records.
    """

    # 1. Initialize optional settings and verify native normalization.
    image = tmp_path / 'image.png'
    settings = PlotSettings(
        p_view='3D', p_background_image=image, p_marker_fill_color='red',
        p_3d_image_planes=[{'orientation': 'XZ', 'enabled': True}, {}, {}, {}, {}, {}],
    )
    assert settings.background_image == str(image)
    assert not settings.show_background and not settings.show_foreground
    settings._set_option(p_name='background_image', p_value=None)
    assert not settings.show_background
    settings._set_option(p_name='show_background', p_value=True)
    settings._set_option(p_name='background_image', p_value=image)
    assert settings.show_background
    assert settings.marker_fill_color == (1, 0, 0, 1)
    assert settings.view_3d_image_planes[0]['orientation'] == 'xz'
    assert settings.foreground_size == 0.15
    assert settings.fading_min_alpha == 0.1
    copied = settings.copy()
    copied.view_3d_image_planes[0]['resolution'] = 1
    assert settings.view_3d_image_planes[0]['resolution'] == 100
    records = [{'resolution': 1}, {'resolution': 1000}, {}, {}, {}, {}]
    settings._set_option(p_name='view_3d_image_planes', p_value=records)
    assert [plane['resolution'] for plane in settings.view_3d_image_planes] == [
        1, 1000, 100, 100, 100, 100,
    ]
    for invalid in (0, 1001, 1.5, True):
        with pytest.raises(ParamError):
            settings._set_option(
                p_name='view_3d_image_planes', p_value=[{'resolution': invalid}, *records[1:]]
            )
    records[0]['enabled'] = True
    settings._set_option(p_name='view_3d_image_planes', p_value=records)
    with pytest.raises(ParamError):
        settings._set_option(p_name='foreground_size', p_value=float('nan'))
    assert settings.foreground_size == 0.15
    with pytest.raises(ParamError):
        settings._set_option(p_name='view_3d_image_planes', p_value=[{}] * 5 + [{'alpha': 2}])
    assert settings.view_3d_image_planes[0]['enabled'] is True
    recovered = settings._normalize_planes(
        p_value=[{'alpha': 2, 'position': 1}, {'orientation': 'YZ'}], p_restore=True
    )
    assert recovered[0]['alpha'] == 1
    assert recovered[0]['position'] == 1
    assert recovered[1]['orientation'] == 'yz'
    recovered = settings._normalize_planes(
        p_value=[{'resolution': 5000}, {'resolution': 750}], p_restore=True
    )
    assert recovered[0]['resolution'] == 1
    assert recovered[1]['resolution'] == 750
    report_summary('Style validation', '6 slots and a local image', 'Atomic and independent')


# --------------------------------------------------------------------------------------------------
def test_canvas_images_and_plane_surfaces(tmp_path, report_summary):
    """
    Verify renderer-relative canvas bounds and native 3D surfaces on an Agg canvas.
    """

    # 1. Use a translucent, rectangular raster to distinguish fit and opacity.
    from io import BytesIO

    import numpy as np
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.image import imsave, imread
    from mlpro.bf.plot._images import canvas_bounds, sync_canvas, sync_planes

    figure = Figure(figsize=(4, 3), dpi=100)
    FigureCanvasAgg(figure)
    axes = figure.add_subplot(projection='3d')
    image = tmp_path / 'raster.png'
    data = np.broadcast_to(np.array([1, 0, 0, 0.5]), (8, 16, 4))
    imsave(image, data)
    settings = PlotSettings(
        p_view='3D', p_background_image=image, p_foreground_image=image,
        p_show_background=True, p_show_foreground=True,
        p_background_alpha=0.5,
        p_3d_image_planes=[
            {'image': image, 'enabled': True, 'position': 0.4 + (slot % 2) * 0.1,
             'orientation': ('xy', 'xz', 'yz')[slot % 3], 'resolution': 4}
            for slot in range(6)
        ],
    )
    initial_fill = axes.patch.get_fill()
    sync_canvas(p_figure=figure, p_settings=settings)
    cache, artists, _, _ = figure._mlpro_canvas_images
    assert artists['background'].get_alpha() == 0.5
    assert not axes.patch.get_fill()
    assert all(not axis.pane.get_fill() for axis in (axes.xaxis, axes.yaxis, axes.zaxis))
    for fit, expected in {
        'cover': (-100, 0, 600, 300), 'contain': (0, 50, 400, 200),
        'stretch': (0, 0, 400, 300), 'original': (192, 146, 16, 8),
    }.items():
        settings.background_fit = fit
        assert canvas_bounds(figure, settings, 'background', data.shape).bounds == expected
    for vertical, y in (('bottom', 8), ('middle', 135), ('top', 262)):
        for horizontal, x in (('left', 8), ('center', 170), ('right', 332)):
            settings.foreground_position = f'{vertical}-{horizontal}'
            assert canvas_bounds(figure, settings, 'foreground', data.shape).bounds == (
                x, y, 60, 30,
            )
    pixels = cache['background'][1]
    sync_canvas(p_figure=figure, p_settings=settings)
    assert cache['background'][1] is pixels
    figure.set_size_inches(5, 3)
    with BytesIO() as output:
        figure.savefig(output, dpi=200)
        output.seek(0)
        exported = imread(output, format='png')
        assert exported.shape[:2] == (600, 1000)
        assert np.any(exported[..., 0] > exported[..., 1])
    limits = axes.get_xlim3d(), axes.get_ylim3d(), axes.get_zlim3d()
    sync_planes(p_axes=axes, p_settings=settings)
    assert len(axes.collections) == 6
    assert limits == (axes.get_xlim3d(), axes.get_ylim3d(), axes.get_zlim3d())
    assert all(np.allclose(artist.get_facecolors()[:, 3], 127 / 255)
               for artist in axes.collections)
    slender = tmp_path / 'slender.png'
    imsave(slender, np.repeat(data[:1, :1], 1000, axis=1))
    settings.view_3d_image_planes[0].update(image=str(slender), resolution=1000)
    sync_planes(p_axes=axes, p_settings=settings)
    assert len(axes._mlpro_image_planes[2][0][1].get_facecolors()) == 1000
    settings.view_3d_image_planes[0]['position'] = 4
    sync_planes(p_axes=axes, p_settings=settings)
    assert len(axes.collections) == 5
    sync_planes(p_axes=axes, p_settings=None)
    assert len(axes.collections) == 0
    settings.show_background = False
    sync_canvas(p_figure=figure, p_settings=settings)
    assert axes.patch.get_fill() == initial_fill
    assert 'background' not in artists
    report_summary('Canvas and planes', '4 fits, 2 layers, 6 planes', 'Resize and export verified')


# --------------------------------------------------------------------------------------------------
def test_native_settings_button_and_groups(qt_plot, monkeypatch, report_summary):
    """
    Open the grouped settings editor directly from a standalone Qt toolbar.
    """

    # 1. Verify native order, modeless access and group defaults.
    from matplotlib.backends.qt_compat import QtGui, QtWidgets

    canvas = qt_plot._figure.canvas
    button = canvas._mlpro_toolbar.findChild(QtWidgets.QToolButton, 'mlpro-plot-settings-button')
    assert button.toolTip() == 'Plot settings'
    toolbar = canvas._mlpro_toolbar
    actions = [action for action in toolbar.actions() if not action.isSeparator()]
    assert toolbar is not canvas.toolbar and not toolbar.isMovable() and not toolbar.isFloatable()
    window = canvas.manager.window
    center = toolbar.mapTo(window, toolbar.rect().center())
    assert canvas.toolbar.geometry().top() <= center.y() <= canvas.toolbar.geometry().bottom()
    margin = window.width() - 1 - toolbar.mapTo(window, toolbar.rect().topRight()).x()
    assert 0 <= margin <= 8
    assert toolbar.widgetForAction(actions[-2]) is button
    assert not button.icon().isNull() and button.iconSize().width() == 26
    assert all(not action.objectName().startswith('mlpro-') for action in canvas.toolbar.actions())
    documentation = actions[-1]
    assert documentation.objectName() == 'mlpro-documentation-action'
    assert not documentation.icon().isNull()
    assert documentation.toolTip() == (
        'MLPro – The integrative middleware framework for standardized machine learning '
        'in Python'
    )
    opened = []
    monkeypatch.setattr(QtGui.QDesktopServices, 'openUrl', lambda url: opened.append(url.toString()))
    documentation.trigger()
    assert opened == ['https://mlpro.readthedocs.io/']
    button.click()
    dialog = canvas._mlpro_settings_dialog
    assert dialog is not None and not dialog.isModal()
    assert not dialog.findChild(QtWidgets.QComboBox, 'mlpro-settings-target').isVisible()
    groups = {widget.text(): widget for widget in dialog.findChildren(QtWidgets.QToolButton)}
    assert groups['Appearance'].isChecked()
    assert groups['Refresh pacing'].isChecked()
    assert not groups['3D Plane Images'].isChecked()
    assert not groups['3D Camera and Depth Shading'].isChecked()
    assert not groups['Plane 6'].isChecked()
    assert list(groups)[-3:] == ['Background Image', 'Foreground Image', 'Video Recording']
    assert not groups['Background Image'].isChecked()
    assert not groups['Foreground Image'].isChecked()
    assert dialog.findChild(QtWidgets.QScrollArea).widgetResizable()
    assert groups['Plane 6'].toolTip()
    second = Visual(p_visualize=True)
    axes = qt_plot._figure.add_subplot(122)
    axes.set_title('Independent')
    second_settings = PlotSettings(p_view='2D', p_axes=axes)
    second.init_plot(p_figure=qt_plot._figure, p_plot_settings=second_settings)
    try:
        selector = dialog.findChild(QtWidgets.QComboBox, 'mlpro-settings-target')
        assert selector.count() == 2 and selector.isVisible()
        choice = selector.findData(second_settings)
        assert selector.itemText(choice).startswith('Independent (')
        selector.setCurrentIndex(choice)
        assert dialog.findChild(QtWidgets.QLineEdit, 'view_3d_focal_length') is not None
        assert dialog.findChild(QtWidgets.QLineEdit, 'max_fps') is None
        checkbox = dialog.findChild(QtWidgets.QCheckBox, 'show_grids')
        checkbox.click()
        assert second_settings.show_grids is False
        assert qt_plot.get_plot_settings().show_grids is True
    finally:
        second.remove_plot(p_refresh=False)
    assert selector.count() == 1 and not selector.isVisible()

    report_summary('Qt settings editor', 'Standalone 3D figure', 'Direct access and group defaults')


# --------------------------------------------------------------------------------------------------
def test_background_reconciles_only_changed_inputs(monkeypatch, tmp_path, report_summary):
    """
    Trace image operations without coupling assertions to native resampling.
    """

    # 1. Count MLPro placement, cache, image and native property changes.
    from collections import Counter

    import numpy as np
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.image import imsave
    from mlpro.bf.plot import _images

    counts = Counter()

    def trace(p_object, p_name):
        original = getattr(p_object, p_name)

        def counted(*p_args, **p_kwargs):
            counts[p_name] += 1
            return original(*p_args, **p_kwargs)

        monkeypatch.setattr(p_object, p_name, counted)

    trace(_images, 'imread')
    trace(_images, 'canvas_bounds')
    for name in ('set_data', 'set_alpha', 'set_interpolation'):
        trace(_images.BboxImage, name)
    figure = Figure(figsize=(3, 2))
    FigureCanvasAgg(figure)
    axes = figure.add_subplot()
    image = tmp_path / 'image.png'
    imsave(image, np.ones((8, 16, 4)))
    settings = PlotSettings(p_view='2D', p_background_image=image)
    _images.sync_canvas(figure, settings)
    assert not counts and axes.patch.get_fill()
    settings.show_background = True
    _images.sync_canvas(figure, settings)
    artist = figure._mlpro_canvas_images[1]['background']
    figure.canvas.draw()
    assert counts['imread'] == counts['set_data'] == counts['canvas_bounds'] == 1
    counts.clear()
    for _ in range(3):
        _images.sync_canvas(figure, settings)
        figure.canvas.draw()
    assert not counts

    # 2. Invalidate placement and opacity independently, and retry an explicit reload.
    settings.background_fit = 'contain'
    settings.background_alpha = 0.4
    _images.sync_canvas(figure, settings)
    figure.canvas.draw()
    assert counts == {'set_alpha': 1, 'canvas_bounds': 1}
    figure.set_size_inches(4, 3)
    figure.canvas.draw()
    assert counts['canvas_bounds'] == 2
    _images.sync_canvas(figure, settings, 'background_image')
    assert counts['imread'] == counts['set_data'] == 1
    assert figure._mlpro_canvas_images[1]['background'] is artist
    replacement = PlotSettings(
        p_view='2D', p_show_background=True, p_background_image=tmp_path / 'missing'
    )
    _images.sync_canvas(figure, replacement)
    assert axes.patch.get_fill()
    assert 'background' not in figure._mlpro_canvas_images[1]
    _images.sync_canvas(figure, replacement)
    assert counts['imread'] == 2
    report_summary('Background reuse', 'Three unchanged draws, fit, resize and reload',
                   'Placement and source updates followed their inputs')


# --------------------------------------------------------------------------------------------------
def test_qt_hover_displays_native_tooltips(qt_plot, monkeypatch, tmp_path, report_summary):
    """
    Move the pointer across toolbar, labels, fields and nested controls.
    """

    # 1. Verify the actual tooltip popup from pointer movement.
    from PySide6.QtTest import QTest
    from matplotlib.backends.qt_compat import QtCore, QtGui, QtWidgets

    canvas = qt_plot._figure.canvas
    button = canvas._mlpro_toolbar.findChild(QtWidgets.QToolButton, 'mlpro-plot-settings-button')

    def hover(p_widget):
        QtWidgets.QToolTip.hideText()
        window = p_widget.window()
        window.activateWindow()
        QtWidgets.QApplication.processEvents()
        QtGui.QCursor.setPos(window.mapToGlobal(QtCore.QPoint(1, 1)))
        QTest.qWait(20)
        QTest.mouseMove(p_widget, p_widget.rect().center())
        for _ in range(30):
            if QtWidgets.QToolTip.isVisible() and QtWidgets.QToolTip.text() == p_widget.toolTip():
                return
            QTest.qWait(50)
        under_pointer = QtWidgets.QApplication.widgetAt(QtGui.QCursor.pos())
        pytest.fail(
            f'No native tooltip for {p_widget.objectName() or p_widget.toolTip()}. '
            f'Widget under pointer: {under_pointer!r}, position {QtGui.QCursor.pos()}, '
            f'window {window.geometry()}, widget {p_widget.mapToGlobal(p_widget.rect().center())}, '
            f'tooltip text {QtWidgets.QToolTip.text()!r}'
        )

    for metric in qt_plot._plot_backend._get_session(p_figure=qt_plot._figure).labels:
        hover(metric)
    hover(button)
    QtWidgets.QToolTip.hideText()
    button.click()
    dialog = canvas._mlpro_settings_dialog
    scroll = dialog.findChild(QtWidgets.QScrollArea)
    groups = {widget.text(): widget for widget in dialog.findChildren(QtWidgets.QToolButton)}
    groups['Background Image'].click()
    groups['3D Plane Images'].click()
    groups['Plane 1'].click()
    dialog.move(20, 20)
    # Offscreen Qt can route a test pointer move to either overlapping top-level window.
    canvas.manager.window.move(dialog.frameGeometry().right() + 40, 20)
    dialog.activateWindow()
    QtWidgets.QApplication.processEvents()

    def scroll_to(p_widget):
        point = p_widget.mapTo(scroll.widget(), p_widget.rect().center())
        scroll.ensureVisible(point.x(), point.y(), 0, 40)
        QtWidgets.QApplication.processEvents()

    scroll_to(groups['Plane 1'])
    hover(groups['Plane 1'])
    for name in (
        'background_image_label', 'background_image_path', 'background_image_browse',
        'background_image_clear', 'show_background', 'plane_0_resolution',
    ):
        widget = dialog.findChild(QtWidgets.QWidget, name)
        scroll_to(widget)
        hover(widget)
    resolution = dialog.findChild(QtWidgets.QLineEdit, 'plane_0_resolution')
    label = dialog.findChild(QtWidgets.QLabel, 'plane_0_resolution_label')
    status = dialog.findChild(QtWidgets.QLabel, 'mlpro-settings-status')
    settings = qt_plot.get_plot_settings()
    assert label.text() == 'Resolution (1-1000)'
    assert 'longest raster edge' in resolution.toolTip()
    for text, expected, message in (
        ('1', 1, ''), ('1000', 1000, ''), ('0', 1, 'adjusted from 0 to 1'),
        ('1001', 1000, 'adjusted from 1001 to 1000'),
        ('27.5', 1000, 'whole number'), ('bad', 1000, 'whole number'),
    ):
        resolution.setText(text)
        resolution.editingFinished.emit()
        assert resolution.text() == str(expected)
        assert settings.view_3d_image_planes[0]['resolution'] == expected
        assert settings.view_3d_image_planes[1]['resolution'] == 100
        assert message in status.text() if message else not status.text()

    # 2. Browse and clear the reference without changing the existing visibility switch.
    settings = qt_plot.get_plot_settings()
    image = str(tmp_path / 'chosen.png')
    monkeypatch.setattr(QtWidgets.QFileDialog, 'getOpenFileName', lambda *_: (image, ''))
    for layer in ('background', 'foreground'):
        browse = dialog.findChild(QtWidgets.QPushButton, f'{layer}_image_browse')
        clear = dialog.findChild(QtWidgets.QPushButton, f'{layer}_image_clear')
        browse.click()
        assert getattr(settings, f'{layer}_image') == image
        assert not getattr(settings, f'show_{layer}')
        visible = dialog.findChild(QtWidgets.QCheckBox, f'show_{layer}')
        visible.click()
        clear.click()
        assert getattr(settings, f'{layer}_image') is None
        assert getattr(settings, f'show_{layer}')
    config, key = settings._plot_config
    restored = PlotSettings(p_view='3D')
    restored._restore_options(p_config=config, p_key=key)
    assert restored.show_background and restored.show_foreground
    QtWidgets.QToolTip.hideText()
    report_summary('Native Qt hover', 'Toolbar, image actions, labels and resolution',
                   'Each tooltip popup became visible after pointer movement')


# --------------------------------------------------------------------------------------------------
def test_recording_options_and_refresh_accounting(qt_plot, monkeypatch, tmp_path, report_summary):
    """
    Lock active recording geometry, preserve preferences and count completed screen refreshes.
    """

    # 1. Set a deterministic clock and validate the preferences and their defaults.
    from matplotlib.animation import PillowWriter
    from matplotlib.backends.qt_compat import QtWidgets

    from mlpro.bf.plot.backends import qtagg

    figure = qt_plot._figure
    canvas = figure.canvas
    session = qt_plot._plot_backend._get_session(p_figure=figure)
    settings = qt_plot.get_plot_settings()
    clock = [100.0]
    monkeypatch.setattr(qtagg, 'monotonic', lambda: clock[0])
    session._refresh_time = None
    session._refresh_intervals.clear()
    assert (settings.video_format, settings.aspect_ratio, settings.video_height,
            settings.video_fps, settings.video_crf) == ('MP4', 'Individual', 0, 25, 18)
    assert settings.show_statusbar
    assert not session._instance_widgets
    assert not session.record_action.isEnabled()
    for name, value in (
        ('video_format', 'AVI'), ('aspect_ratio', '2:1'), ('video_height', 50),
        ('video_fps', 24), ('video_crf', 50), ('show_statusbar', 1),
    ):
        with pytest.raises(ParamError):
            qt_plot._edit_plot_option(p_name=name, p_value=value)
    height = canvas.height()
    qt_plot._edit_plot_option(p_name='aspect_ratio', p_value='4:3')
    assert canvas.height() == height
    assert canvas.width() == round(4 * height / 3)
    assert all(value % 2 == 0 for value in session._frame_size())
    qt_plot._edit_plot_option(p_name='video_format', p_value='GIF')
    qt_plot._edit_plot_option(p_name='video_height', p_value=480)

    qt_plot._plot_backend._show_settings(p_plot=qt_plot)
    dialog = canvas._mlpro_settings_dialog
    resolution = dialog.findChild(QtWidgets.QComboBox, 'video_height')
    assert dialog.findChild(QtWidgets.QLabel, 'mlpro-recording-dimensions') is None
    assert resolution.currentText() == '640 × 480 (480p)'

    # 2. Select a path and spy on native writer operations.
    operations = []
    output = tmp_path / 'recorded.gif'

    def setup(p_writer, fig, outfile, dpi):
        p_writer.fig = fig
        p_writer.outfile = outfile
        p_writer.dpi = dpi
        operations.append('setup')

    def grab(p_writer):
        assert p_writer.fig.canvas is not canvas
        assert p_writer.frame_size == (640, 480)
        clock[0] += 2
        operations.append('grab')

    def finish(p_writer):
        operations.append('finish')
        p_writer.outfile.write_bytes(b'finished')

    monkeypatch.setattr(PillowWriter, 'setup', setup)
    monkeypatch.setattr(PillowWriter, 'grab_frame', grab)
    monkeypatch.setattr(PillowWriter, 'finish', finish)
    monkeypatch.setattr(
        QtWidgets.QFileDialog, 'getSaveFileName', lambda *_: (str(output), '')
    )
    limits = session.window.minimumSize(), session.window.maximumSize()
    azimuth = settings.axes.azim
    old_frames = session.frames
    qt_plot._edit_plot_option(p_name='video_enabled', p_value=True)
    session.record_action.trigger()
    assert session.record_action.text() == 'Stop'
    assert not resolution.isEnabled()
    assert not dialog.isEnabled() and not session.settings_button.isEnabled()
    assert session.window.minimumSize() == session.window.maximumSize()
    with pytest.raises(ParamError):
        qt_plot._edit_plot_option(p_name='video_fps', p_value=60)

    # 3. Capture final pending and settings draws. Exclude native export and event servicing.
    qt_plot._service_plot_events()
    figure.savefig(tmp_path / 'still.png')
    qt_plot._draw_pending_plot()
    assert operations == ['setup']
    settings._refresh_required = True
    qt_plot._draw_pending_plot()
    assert settings.axes.azim == azimuth
    qt_plot._edit_plot_option(p_name='show_grids', p_value=False)
    assert operations == ['setup', 'grab', 'grab']
    assert session.frames == old_frames + 2
    assert session.labels[3].text() == '0.5'

    qt_plot._edit_plot_option(p_name='show_statusbar', p_value=False)
    assert session.statusbar.isHidden()
    assert session.frames == old_frames + 2
    session.record_action.trigger()
    assert operations == ['setup', 'grab', 'grab', 'finish']
    assert output.read_bytes() == b'finished'
    assert session.record_action.text() == 'Record'
    assert resolution.isEnabled() and session.settings_button.isEnabled()
    assert limits == (session.window.minimumSize(), session.window.maximumSize())
    restored = PlotSettings(p_view='3D')
    config, key = settings._plot_config
    restored._restore_options(p_config=config, p_key=key)
    assert (restored.video_format, restored.aspect_ratio, restored.video_height) == (
        'GIF', '4:3', 480
    )
    assert not restored.show_statusbar and session.writer is None
    report_summary('Qt recording lifecycle', 'GIF spy and deterministic clock',
                   'Two actual refreshes captured with geometry, export and status invariants')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    'p_format,p_fps,p_delay',
    [
        pytest.param('GIF', 15, 60, id='gif-15'),
        pytest.param('GIF', 25, 40, id='gif-25'),
        pytest.param('GIF', 30, 30, id='gif-30'),
        pytest.param('GIF', 60, 10, id='gif-60'),
        pytest.param('MP4', 30, None, id='mp4-30'),
    ],
)
def test_native_recording_output(
    qt_plot, monkeypatch, tmp_path, report_summary, p_format, p_fps, p_delay
):
    """
    Read back native GIF and MP4 files and check frame size and playback timing.
    """

    # 1. Use real writers and a deterministic canvas with two distinct pictures.
    import json
    from shutil import which
    from subprocess import check_output

    from matplotlib.animation import FFMpegWriter
    from matplotlib.backends.qt_compat import QtWidgets
    from PIL import Image

    if p_format == 'MP4' and (not FFMpegWriter.isAvailable() or which('ffprobe') is None):
        pytest.skip('MP4 smoke test requires FFmpeg and ffprobe')
    figure = qt_plot._figure
    session = qt_plot._plot_backend._get_session(p_figure=figure)
    output = tmp_path / f'recording.{p_format.lower()}'
    monkeypatch.setattr(
        QtWidgets.QFileDialog, 'getSaveFileName', lambda *_: (str(output), '')
    )
    qt_plot._edit_plot_option(p_name='aspect_ratio', p_value='16:9')
    qt_plot._edit_plot_option(p_name='video_enabled', p_value=True)
    for name, value in (('video_format', p_format), ('video_height', 480), ('video_fps', p_fps)):
        qt_plot._edit_plot_option(p_name=name, p_value=value)
    foreground = tmp_path / 'foreground.png'
    Image.new('RGB', (12, 12), (0, 255, 0)).save(foreground)
    for name, value in (
        ('foreground_image', foreground), ('foreground_position', 'top-left'),
        ('foreground_alpha', 1.0), ('show_foreground', True),
    ):
        qt_plot._edit_plot_option(p_name=name, p_value=value)
    dimensions = session._frame_size()
    foreground_pixel = (int(dimensions[0] * 0.08), int(dimensions[0] * 0.08))
    errors = []
    monkeypatch.setattr(session, '_show_recording_error', lambda p_error: errors.append(p_error))
    session.record_action.trigger()
    assert session.writer is not None, errors
    for background in ('red', 'red', 'blue'):
        figure.set_facecolor(background)
        qt_plot._draw_figure(p_figure=figure)
    session.record_action.trigger()

    # 2. Check the native frame count, timing and visible figure content.
    if p_format == 'GIF':
        with Image.open(output) as image:
            assert image.n_frames == 2 and image.size == dimensions
            assert image.convert('RGB').getpixel((0, 0)) == (255, 0, 0)
            assert image.convert('RGB').getpixel(foreground_pixel) == (0, 255, 0)
            image.seek(1)
            assert image.info['duration'] == p_delay
            assert image.convert('RGB').getpixel((0, 0)) == (0, 0, 255)
    else:
        metadata = json.loads(check_output([
            'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_streams',
            '-of', 'json', str(output),
        ]))['streams'][0]
        assert (metadata['width'], metadata['height']) == dimensions
        assert metadata['codec_name'] == 'h264' and metadata['pix_fmt'] == 'yuv420p'
        assert metadata['avg_frame_rate'] == f'{p_fps}/1' and metadata['nb_frames'] == '3'
    report_summary('Native movie writer', f'{p_format}, {dimensions}, {p_fps} FPS',
                   'Readable output, dimensions and native timing verified')


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    'p_outcome', ['cancel', 'unavailable', 'setup', 'grab', 'finish', 'empty', 'close']
)
def test_recording_cleanup(qt_plot, monkeypatch, tmp_path, report_summary, p_outcome):
    """
    Recover from an interrupted recording without replacing an existing output.
    """

    # 1. Configure writer outcomes and retain a sentinel at the selected path.
    from matplotlib.animation import PillowWriter
    from matplotlib.backends.qt_compat import QtWidgets

    figure = qt_plot._figure
    session = qt_plot._plot_backend._get_session(p_figure=figure)
    qt_plot._edit_plot_option(p_name='video_format', p_value='GIF')
    output = tmp_path / 'recording.gif'
    output.write_bytes(b'original')
    errors = []
    calls = []

    def setup(p_writer, fig, outfile, dpi):
        calls.append('setup')
        if p_outcome == 'setup':
            raise OSError('setup error')
        p_writer.fig, p_writer.outfile, p_writer.dpi = fig, outfile, dpi

    def grab(p_writer):
        calls.append('grab')
        if p_outcome == 'grab':
            raise OSError('grab error')
        p_writer.outfile.write_bytes(b'frame')

    def finish(p_writer):
        calls.append('finish')
        if p_outcome == 'finish':
            raise OSError('finish error')

    monkeypatch.setattr(
        QtWidgets.QFileDialog, 'getSaveFileName',
        lambda *_: ('' if p_outcome == 'cancel' else str(output), ''),
    )
    monkeypatch.setattr(
        PillowWriter, 'isAvailable', classmethod(lambda cls: p_outcome != 'unavailable')
    )
    monkeypatch.setattr(PillowWriter, 'setup', setup)
    monkeypatch.setattr(PillowWriter, 'grab_frame', grab)
    monkeypatch.setattr(PillowWriter, 'finish', finish)
    monkeypatch.setattr(session, '_show_recording_error', lambda p_error: errors.append(str(p_error)))

    # 2. Drive the native action and close boundary as applicable.
    limits = session.window.minimumSize(), session.window.maximumSize()
    qt_plot._edit_plot_option(p_name='video_enabled', p_value=True)
    session.record_action.trigger()
    if session.writer is not None:
        if p_outcome == 'close':
            qt_plot.get_plot_settings()._refresh_required = True
            session.window.close()
        else:
            if p_outcome != 'empty':
                qt_plot._draw_figure(p_figure=figure)
            if session.writer is not None:
                session.record_action.trigger()
    assert session.writer is None and not session.record_action.isChecked()
    assert limits == (session.window.minimumSize(), session.window.maximumSize())
    assert output.read_bytes() == (b'frame' if p_outcome == 'close' else b'original')
    assert list(tmp_path.glob('*.gif')) == [output]
    assert bool(errors) == (p_outcome in ('unavailable', 'setup', 'grab', 'finish'))
    if p_outcome == 'close':
        assert calls == ['setup', 'grab', 'finish']
    report_summary('Recording cleanup', p_outcome, 'Output, writer, and resize state verified')


# --------------------------------------------------------------------------------------------------
def test_qt_statusbar_without_toolbar(qt_plot, report_summary):
    """
    Expose the status bar on a native Qt plot even without a navigation toolbar.
    """

    # 1. Open a separate figure with native toolbar creation disabled.
    import matplotlib
    from matplotlib import pyplot as plt

    settings = PlotSettings(p_view='2D')
    plot = Visual(p_visualize=True)
    with matplotlib.rc_context({'toolbar': 'None'}):
        plot.init_plot(p_plot_settings=settings)
    try:
        canvas = plot._figure.canvas
        session = plot._plot_backend._get_session(p_figure=plot._figure)
        assert canvas.toolbar is None
        assert session.statusbar.isVisible()
        assert session.frames == 1
        report_summary('Qt status bar', 'Standalone figure without toolbar',
                       'Visible status and completed initial refresh verified')
    finally:
        plot.remove_plot(p_refresh=False)
        plt.close(plot._figure)


# --------------------------------------------------------------------------------------------------
def test_recording_output_geometry(qt_plot, report_summary):
    """
    Resolve all supported resolutions for each ratio and migrate a legacy preference.
    """

    from matplotlib.backends.qt_compat import QtWidgets

    figure = qt_plot._figure
    session = qt_plot._plot_backend._get_session(p_figure=figure)
    settings = qt_plot.get_plot_settings()
    heights = (480, 720, 1080, 1440, 2160, 4320)
    qt_plot._plot_backend._show_settings(p_plot=qt_plot)
    dialog = figure.canvas._mlpro_settings_dialog
    resolution = dialog.findChild(QtWidgets.QComboBox, 'video_height')
    assert dialog.findChild(QtWidgets.QLabel, 'mlpro-recording-dimensions') is None
    statusbar = dialog.findChild(QtWidgets.QCheckBox, 'show_statusbar')
    assert 'rolling FPS' in statusbar.toolTip()
    assert float(session.labels[3].text()) >= 0

    def labels():
        return [resolution.itemText(index) for index in range(resolution.count())]

    ratio_control = dialog.findChild(QtWidgets.QComboBox, 'aspect_ratio')
    assert [ratio_control.itemText(i) for i in range(ratio_control.count())] == [
        'Individual', '4:3', '16:9', '1:1',
    ]
    assert ratio_control.currentData() == 'Individual'
    assert labels() == ['Individual'] and resolution.currentData() == 0
    size = dialog.findChild(QtWidgets.QLineEdit, 'video_capture_size')
    assert size.isReadOnly()
    width, height = figure.canvas.get_width_height(physical=True)
    assert size.text() == f'{width // 2 * 2} × {height // 2 * 2} px'
    qt_plot._edit_plot_option(p_name='video_format', p_value='GIF')
    assert size.text() == f'{width} × {height} px'
    with pytest.raises(ParamError):
        PlotSettings(p_view='3D', p_aspect_ratio='Free')

    for ratio, widths in (
        ('16:9', (854, 1280, 1920, 2560, 3840, 7680)),
        ('4:3', (640, 960, 1440, 1920, 2880, 5760)),
        ('1:1', heights),
    ):
        ratio_control.setCurrentIndex(ratio_control.findData(ratio))
        names = ('480p', 'HD', '1080p / Full HD', '1440p / QHD', '4K UHD', '8K UHD')
        if ratio != '16:9':
            names = tuple(f'{height}p' for height in heights)
        assert resolution.currentData() == 0
        assert labels() == ['Individual'] + [
            f'{width} × {height} ({name})'
            for width, height, name in zip(widths, heights, names)
        ]
        for width, height in zip(widths, heights):
            resolution.setCurrentIndex(resolution.findData(height))
            assert session._frame_size() == (width, height)
        assert resolution.currentData() == settings.video_height == 4320

    qt_plot._edit_plot_option(p_name='aspect_ratio', p_value='16:9')
    resolution.setCurrentIndex(resolution.findData(4320))
    session.window.resize(session.window.width() + 32, session.window.height() + 18)
    assert session._frame_size() == (7680, 4320)
    session.window.resize(session.window.width() + 40, session.window.height())
    assert ratio_control.currentData() == 'Individual'
    assert labels() == ['Individual'] and resolution.currentData() == 0
    config, key = settings._plot_config
    config.set(p_key=key, p_values={'plot_settings': {
        'video_dpi': 200, 'video_format': 'GIF', 'video_aspect_ratio': 'Free',
        'fading_curve': 'linear',
    }})
    restored = PlotSettings(p_view='3D', p_video_height=720)
    restored._restore_options(p_config=config, p_key=key)
    assert restored.video_height == 0 and restored.video_format == 'GIF'
    assert restored.aspect_ratio == 'Individual' and restored.fading_curve == 'linear'
    report_summary('Recording dimensions', 'Six heights and three framing modes',
                   'Verified resize independence, exact 8K output and legacy settings')


# --------------------------------------------------------------------------------------------------
def test_rolling_refresh_window(qt_plot, monkeypatch, report_summary):
    """
    Use the last 25 active intervals and exclude paused time from refresh timing.
    """

    from mlpro.bf.plot.backends import qtagg

    session = qt_plot._plot_backend._get_session(p_figure=qt_plot._figure)
    clock = [100.0]
    monkeypatch.setattr(qtagg, 'monotonic', lambda: clock[0])
    session.set_refresh_active(p_active=False)
    session.set_refresh_active(p_active=True)
    session.complete_refresh()
    assert not session._refresh_intervals
    for interval in range(1, 28):
        clock[0] += interval
        session.complete_refresh()
    assert list(session._refresh_intervals) == list(range(3, 28))
    assert session._refresh_fps == pytest.approx(25 / sum(range(3, 28)))
    session.set_refresh_active(p_active=False)
    frozen = session.labels[3].text()
    clock[0] += 1000
    session.complete_refresh()
    assert session.labels[3].text() == frozen
    session.set_refresh_active(p_active=True)
    session.complete_refresh()
    clock[0] += 0.25
    session.complete_refresh()
    assert session.labels[3].text() == '4.0'
    report_summary('Rolling FPS', '27 active intervals and a 1000-second pause',
                   'Verified window rollover, pause freeze and fresh resume baseline')


# --------------------------------------------------------------------------------------------------
def test_qt_update_metrics(qt_plot, report_summary):
    """
    Distinguish logical calls from independent draws and retain hidden counters.
    """

    figure = qt_plot._figure
    session = qt_plot._plot_backend._get_session(p_figure=figure)
    assert [label.parentWidget().layout().itemAt(0).widget().text().rstrip(':') for label in session.labels] == [
        'Updates', 'Artists', 'Frames', 'FPS',
    ]
    frames = session.frames
    qt_plot.get_plot_settings().step_rate = 100
    qt_plot.update_plot()
    assert session.updates == 1 and session.frames == frames
    assert session.labels[0].text() == '0'
    qt_plot._edit_plot_option(p_name='dark_mode', p_value=False)
    assert session.frames == frames + 1 and session.updates == 1
    assert session.labels[0].text() == '1'

    qt_plot._edit_plot_option(p_name='show_statusbar', p_value=False)
    qt_plot.update_plot()
    assert session.updates == 2 and session.statusbar.isHidden()
    qt_plot._edit_plot_option(p_name='show_statusbar', p_value=True)
    assert session.labels[0].text() == '1'
    qt_plot._draw_figure(p_figure=figure)
    assert session.labels[0].text() == '2'
    report_summary('Qt status metrics', 'Suppressed refresh, independent draw and hidden update',
                   'Verified metric order, independent redraws and hidden counter continuity')


# --------------------------------------------------------------------------------------------------
def test_qt_artist_metrics(qt_plot):
    """Count live data artists separately from decorations and keep metric widths stable."""

    session = qt_plot._plot_backend._get_session(p_figure=qt_plot._figure)
    axes = qt_plot.get_plot_settings().axes
    session.update_status()
    data, total = map(int, session.labels[1].text().split('/'))
    widths = [label.parentWidget().width() for label in session.labels]
    line, = axes.plot([0, 1], [0, 1], label='Test line')
    legend = axes.legend()
    session.update_status()
    assert session.labels[1].text() == f'{data + 1}/{total + 2}'
    line.remove()
    legend.remove()
    session.update_status()
    assert session.labels[1].text() == f'{data}/{total}'
    session.updates = 123456789
    session.frames = 123456789
    session.update_status()
    assert [label.parentWidget().width() for label in session.labels] == widths


# --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('p_view', ['2D', '3D'])
@pytest.mark.parametrize('p_class', ['Point', 'Crosshair', 'Centroid'])
def test_point_repeated_plot_initialization(qt_plot, p_view, p_class):
    """
    Preserve existing artist references on repeated initialization and clean up on removal.
    """

    from mlpro.bf.math.geometry import Point, Crosshair
    from mlpro.oa.streams.tasks.clusteranalyzers.clusters.properties.centroid import Centroid

    figure = qt_plot._figure
    axes = figure.add_subplot(1, 2, 2, projection='3d' if p_view == '3D' else None)
    settings = PlotSettings(p_view=p_view, p_axes=axes, p_force_fg=False)
    cls = {'Point': Point, 'Crosshair': Crosshair, 'Centroid': Centroid}[p_class]
    point = cls(p_name='point', p_visualize=True)
    point.value = [0.1, 0.2, 0.3] if p_view == '3D' else [0.1, 0.2]
    baseline = set(axes.get_children())

    try:
        point.init_plot(p_figure=figure, p_plot_settings=settings)
        point.update_plot()
        artist_count = len(axes.get_children())
        for index in range(3):
            previous = point._plot_pos
            point.init_plot(p_figure=figure, p_plot_settings=settings)
            assert point._plot_pos is previous

            coords = [0.2 + index, 0.3 + index, 0.4 + index]
            point.value = coords if p_view == '3D' else coords[:2]
            point.marker = 'x'
            point.color = 'green'
            point.update_plot()

            assert point._plot_pos is previous
            assert len(axes.get_children()) == artist_count
            actual = previous.get_data_3d() if p_view == '3D' else previous.get_data()
            assert tuple(float(axis[0]) for axis in actual) == pytest.approx(point.value)
            assert previous.get_marker() == 'x'
            if p_class == 'Point':
                assert previous.get_color() == 'green'

        point.remove_plot(p_refresh=False)
        assert set(axes.lines).issubset(baseline)
        assert set(axes.collections).issubset(baseline)
        assert set(axes.texts).issubset(baseline)
    finally:
        point.remove_plot(p_refresh=False)
