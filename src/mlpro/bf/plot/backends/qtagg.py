# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : mlpro.bf.plot.backends
# -- Module  : qtagg.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2024-12-30  0.1.0     DA       Initial implementation
# -- 2025-01-03  0.2.0     DA       Refactoring
# -- 2025-04-05  0.3.0     DA       Aligment with Qt6/PySide 6.9.0
# -- 2026-12-07  0.4.0     DA       Add Qt workflow controls and a live plot settings editor
# -- 2026-12-08  0.5.0     DA       Synchronize native stream actions and editors
# -- 2026-12-09  0.6.0     DA       Add toolbar access and grouped live plot settings
# --------------------------------------------------------------------------------------------------

"""
Ver. 0.6.0 (2026-12-09)

This module provides an integration for Matplotlib backend 'qtagg'.

"""

# Python imports
from collections.abc import Callable
from weakref import WeakKeyDictionary, ref

# 3rd party imports
try:
    from matplotlib.figure import Figure
    from matplotlib.backends.qt_compat import QtCore, QtGui, QtWidgets
except:

    class Figure:
        pass


# MLPro imports
from mlpro.bf.plot.backends import PlotBackend, WindowGeometry, WSNORMAL, WSMINIMIZED, WSMAXIMIZED
from mlpro.bf.exceptions import ParamError


# Public API
__all__ = ['PlotBackendqtagg', 'PlotBackendQtAgg']



# --------------------------------------------------------------------------------------------------
def _color_text(p_text: str) -> str | tuple[float, ...]:
    """
    Read a native color name or comma-separated color components.
    """

    # 1. Preserve named colors and support persisted RGBA values.
    return tuple(map(float, p_text.split(','))) if ',' in p_text else p_text





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class PlotBackendqtagg(PlotBackend):
    """
    Integrates the Matplotlib backend 'qtagg' into MLPro.
    """

    C_NAME = 'qtagg'
    C_EDITABLE_SETTINGS = True


# --------------------------------------------------------------------------------------------------
    def on_gui_thread(self) -> bool:
        """
        Return whether the calling thread can use Qt's event loop.
        """

        # 1. Use Qt's main-thread identity even before window creation.
        return QtCore.QThread.isMainThread()


# --------------------------------------------------------------------------------------------------
    def set_foreground(self, p_figure: Figure, p_enabled: bool) -> None:
        """
        Set or clear the native always-on-top flag.

        Parameters
        ----------
        p_figure : Figure
            Figure whose window is updated.
        p_enabled : bool
            Whether to keep the window above others.
        """

        # 1. Restore visibility after Qt changes the window flag.
        window = getattr(p_figure.canvas.manager, 'window', None)
        if window is None:
            return

        flag = QtCore.Qt.WindowType.WindowStaysOnTopHint
        if bool(window.windowFlags() & flag) != p_enabled:
            window.setWindowFlag(flag, p_enabled)
            window.show()


# --------------------------------------------------------------------------------------------------
    def add_stream_controls(
        self,
        p_figure: Figure,
        p_settings,
        p_save_step_size: Callable[[int], None],
        p_play: Callable[[], None],
        p_pause: Callable[[], None],
        p_step: Callable[[], None],
        p_end: Callable[[], None],
    ) -> '_StreamControls | None':
        """
        Extend the existing Qt navigation toolbar with workflow actions.

        Parameters
        ----------
        p_figure : Figure
            Workflow master figure.
        p_settings : PlotSettings
            The assigned master settings.
        p_save_step_size : callable
            Apply and save a validated step-size edit.
        p_play, p_pause, p_step, p_end : callable
            Callbacks that change execution at workflow packet boundaries.

        Returns
        -------
        _StreamControls or None
            Event-loop handle, or None when the toolbar is unavailable.
        """

        # 1. Leave toolbar-free figures independent of the interactive gate.
        toolbar = getattr(p_figure.canvas, 'toolbar', None)
        if not isinstance(toolbar, QtWidgets.QToolBar) or not toolbar.isVisible():
            return None

        controls = _StreamControls(p_toolbar=toolbar)
        p_figure._mlpro_stream_controls = controls
        controls.settings = p_settings
        controls.toggle.triggered.connect(lambda: p_pause() if controls.running else p_play())
        controls.step.triggered.connect(p_step)
        controls.end.triggered.connect(p_end)

        # 2. Accept arbitrary positive integer step sizes as well as the presets.
        selector = QtWidgets.QComboBox(toolbar)
        selector.setObjectName('mlpro-step-size')
        selector.setToolTip('Complete workflow packets per Step Forward')
        selector.setEditable(True)
        selector.setInsertPolicy(QtWidgets.QComboBox.InsertPolicy.NoInsert)
        selector.setValidator(
            QtGui.QRegularExpressionValidator(QtCore.QRegularExpression('[1-9][0-9]*'), selector)
        )
        selector.addItems(['1', '10', '100', '1000'])
        selector.setCurrentText(str(p_settings.step_size))

        def update_step_size():
            if selector.lineEdit().hasAcceptableInput():
                try:
                    p_save_step_size(int(selector.currentText()))
                except ValueError:
                    selector.setCurrentText(str(p_settings.step_size))

        selector.activated.connect(lambda _index: update_step_size())
        selector.lineEdit().editingFinished.connect(update_step_size)
        controls.selector = selector
        controls.selector_action = toolbar.insertWidget(controls.end, selector)
        for action in getattr(p_figure.canvas, '_mlpro_settings_actions', ()):
            toolbar.removeAction(action)
            toolbar.addAction(action)
        return controls


# --------------------------------------------------------------------------------------------------
    def remove_stream_controls(self, p_figure: Figure) -> None:
        """
        Detach the workflow actions and release their callbacks.

        Parameters
        ----------
        p_figure : Figure
            Figure that hosted the workflow controls.
        """

        # 1. Remove only actions contributed by the stream toolbar.
        controls = p_figure._mlpro_stream_controls
        del p_figure._mlpro_stream_controls
        for action in (controls.toggle, controls.step, controls.end):
            action.triggered.disconnect()
        controls.selector.activated.disconnect()
        controls.selector.lineEdit().editingFinished.disconnect()
        toolbar = p_figure.canvas.toolbar
        for action in (
            controls.separator,
            controls.toggle,
            controls.step,
            controls.selector_action,
            controls.end,
        ):
            toolbar.removeAction(action)
            action.deleteLater()


# --------------------------------------------------------------------------------------------------
    def add_settings_menu(self, p_figure: Figure, p_plots: dict) -> None:
        """
        Attach one settings button to the right of the navigation toolbar.
        """

        # 1. Track the last interacted axes and keep the settings affordance rightmost.
        canvas = p_figure.canvas
        toolbar = getattr(canvas, 'toolbar', None)
        if not isinstance(toolbar, QtWidgets.QToolBar):
            return
        spacer = QtWidgets.QWidget(toolbar)
        spacer.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Preferred
        )
        button = QtWidgets.QToolButton(toolbar)
        button.setText('☰')
        button.setObjectName('mlpro-plot-settings-button')
        button.setToolTip('Plot settings')
        canvas._mlpro_settings_actions = toolbar.addWidget(spacer), toolbar.addWidget(button)
        canvas._mlpro_settings_ordinals = WeakKeyDictionary()
        canvas._mlpro_settings_next_ordinal = 1

        def remember_axes(p_event):
            if p_event.inaxes is not None:
                canvas._mlpro_last_axes = ref(p_event.inaxes)

        def open_settings():
            last_axes = getattr(canvas, '_mlpro_last_axes', lambda: None)()
            plot = next(
                (plot for plot, (_, axes) in p_plots.items() if axes is last_axes), None
            )
            if plot is None:
                plot = next(
                    (plot for plot, (settings, _) in p_plots.items()
                     if settings is p_figure._mlpro_settings),
                    None,
                )
            if plot is not None:
                self._show_settings(p_plot=plot)

        canvas._mlpro_settings_click = canvas.mpl_connect('button_press_event', remember_axes)
        button.clicked.connect(open_settings)


# --------------------------------------------------------------------------------------------------
    def remove_settings_menu(self, p_figure: Figure) -> None:
        """
        Remove the session's settings button and editor after its last binding ends.
        """

        # 1. Release native controls owned by this plot session.
        canvas = p_figure.canvas
        actions = getattr(canvas, '_mlpro_settings_actions', ())
        for action in actions:
            canvas.toolbar.removeAction(action)
            action.deleteLater()
        if actions:
            canvas.mpl_disconnect(canvas._mlpro_settings_click)
            del canvas._mlpro_settings_actions
        dialog = getattr(canvas, '_mlpro_settings_dialog', None)
        if dialog is not None:
            dialog.close()


# --------------------------------------------------------------------------------------------------
    def close_settings(self, p_figure: Figure, p_plot) -> None:
        """
        Leave the shared editor open for surviving settings targets.
        """

        # 1. Binding reconciliation refreshes the editor after the plot is removed.


# --------------------------------------------------------------------------------------------------
    def _show_settings(self, p_plot) -> None:
        """
        Open the modeless editor and select the supplied live settings target.
        """

        # 1. Reuse the editor so one figure has one current target.
        figure = p_plot._figure
        if p_plot not in getattr(figure, '_mlpro_plots', ()):
            return
        canvas = figure.canvas
        dialog = getattr(canvas, '_mlpro_settings_dialog', None)
        if dialog is not None:
            canvas._mlpro_refresh_targets(p_plot.get_plot_settings(), True)
            dialog.raise_()
            return
        dialog = QtWidgets.QDialog(canvas.manager.window)
        dialog.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.setWindowTitle('Plot settings')
        dialog.setObjectName('mlpro-plot-settings')
        dialog.resize(510, 590)
        canvas._mlpro_settings_dialog = dialog
        root = QtWidgets.QVBoxLayout(dialog)
        targets = QtWidgets.QComboBox(dialog)
        targets.setObjectName('mlpro-settings-target')
        targets.setToolTip('Select which live plot configuration to edit.')
        root.addWidget(targets)
        scroll = QtWidgets.QScrollArea(dialog)
        scroll.setWidgetResizable(True)
        root.addWidget(scroll)
        status = QtWidgets.QLabel(dialog)
        status.setWordWrap(True)
        root.addWidget(status)
        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.StandardButton.Close)
        buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Close).setToolTip(
            'Close this editor. Valid changes are already applied.'
        )
        buttons.rejected.connect(dialog.close)
        root.addWidget(buttons)
        current_plots = {}
        signature = None

        def render():
            plot = current_plots.get(targets.currentData())
            if plot is not None:
                status.clear()
                dialog._mlpro_plot = ref(plot)
                self._settings_form(p_plot=plot, p_scroll=scroll, p_status=status)

        def refresh(p_selected=None, p_force=False):
            nonlocal signature
            plots = {}
            for plot, (settings, axes) in figure._mlpro_plots.items():
                plots.setdefault(settings, plot)
            if not plots:
                return
            state = tuple(
                (
                    settings, plot, settings.axes.get_title(), figure._mlpro_axes[settings.axes],
                    any(hasattr(a, 'set_depthshade') for a in settings.axes.collections),
                    any(getattr(a, '_mlpro_native_depth_floor', None) is not None
                        for a in settings.axes.collections),
                )
                for settings, plot in plots.items()
            )
            state += (
                figure._mlpro_settings,
                getattr(figure, '_mlpro_stream_controls', None),
                tuple(plot for plot in figure._mlpro_plots if hasattr(plot, '_style_stream_markers')),
            )
            if not p_force and signature == state:
                return
            signature = state
            selected = p_selected if p_selected in plots else targets.currentData()
            if selected not in plots:
                selected = figure._mlpro_settings
            current_plots.clear()
            current_plots.update(plots)
            targets.blockSignals(True)
            targets.clear()
            for settings, plot in plots.items():
                ordinals = canvas._mlpro_settings_ordinals
                if settings not in ordinals:
                    ordinals[settings] = canvas._mlpro_settings_next_ordinal
                    canvas._mlpro_settings_next_ordinal += 1
                name = settings.axes.get_title() or type(plot).__name__
                targets.addItem(f'{name} ({ordinals[settings]})', settings)
            targets.setCurrentIndex(targets.findData(selected))
            targets.setVisible(len(plots) > 1)
            targets.blockSignals(False)
            render()

        def release(_object=None):
            canvas._mlpro_settings_dialog = None
            canvas._mlpro_refresh_targets = None

        draw_connection = canvas.mpl_connect('draw_event', lambda _event: refresh())
        dialog.destroyed.connect(lambda: canvas.mpl_disconnect(draw_connection))
        canvas._mlpro_refresh_targets = refresh
        targets.currentIndexChanged.connect(render)
        dialog.destroyed.connect(release)
        refresh(p_plot.get_plot_settings())
        dialog.show()


# --------------------------------------------------------------------------------------------------
    def _settings_form(self, p_plot, p_scroll, p_status) -> None:
        """
        Render the selected target's applicable live controls.
        """

        # 1. Create aligned forms and common field handlers.
        figure = p_plot._figure
        settings = p_plot.get_plot_settings()
        axes = settings.axes
        controls = getattr(figure, '_mlpro_stream_controls', None)
        panel = QtWidgets.QWidget()
        column = QtWidgets.QVBoxLayout(panel)
        layout = None

        def group(p_parent, p_title, p_expanded=False, p_nested=False):
            section = QtWidgets.QWidget(panel)
            box = QtWidgets.QVBoxLayout(section)
            toggle = QtWidgets.QToolButton(section)
            toggle.setText(p_title)
            toggle.setCheckable(True)
            toggle.setChecked(p_expanded)
            toggle.setToolButtonStyle(QtCore.Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            toggle.setToolTip(f'Expand or collapse {p_title.lower()} settings.')
            box.addWidget(toggle)
            contents = QtWidgets.QWidget(section)
            form = QtWidgets.QFormLayout(contents)
            form.setFieldGrowthPolicy(
                QtWidgets.QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
            )
            form.setRowWrapPolicy(QtWidgets.QFormLayout.RowWrapPolicy.WrapLongRows)
            box.addWidget(contents)

            def expand(p_open):
                contents.setVisible(p_open)
                toggle.setArrowType(
                    QtCore.Qt.ArrowType.DownArrow if p_open else QtCore.Qt.ArrowType.RightArrow
                )

            toggle.toggled.connect(expand)
            expand(p_expanded)
            if p_nested:
                p_parent.addRow(section)
            else:
                p_parent.addWidget(section)
            return form

        def apply(p_name, p_value):
            try:
                p_plot._edit_plot_option(p_name=p_name, p_value=p_value)
            except ParamError as exception:
                p_status.setText(str(exception))
                return
            p_status.clear()
            if p_name == 'step_size' and controls is not None:
                controls.selector.setCurrentText(str(settings.step_size))
            if p_name.endswith('_image') or p_name == 'view_3d_image_planes':
                canvas_state = getattr(figure, '_mlpro_canvas_images', None)
                plane_state = getattr(axes, '_mlpro_image_planes', None)
                caches = [state for state in (
                    canvas_state[0] if canvas_state else None,
                    plane_state[1] if plane_state else None,
                ) if state is not None]
                if any(image is None for cache in caches for _, image in cache.values()):
                    p_status.setText('An image could not be loaded. Check the local path.')

        def row(p_name, p_label, p_field):
            label = QtWidgets.QLabel(p_label, panel)
            label.setWordWrap(True)
            label.setBuddy(p_field)
            tooltip = p_label + '. Edits apply immediately.'
            label.setToolTip(tooltip)
            p_field.setToolTip(tooltip)
            p_field.setObjectName(p_name)
            layout.addRow(label, p_field)

        def field(p_name, p_label, p_value, p_write, p_choices=None, p_parse=str):
            if isinstance(p_value, bool):
                widget = QtWidgets.QCheckBox(panel)
                widget.setChecked(p_value)
                widget.toggled.connect(p_write)
            elif p_choices is not None:
                widget = QtWidgets.QComboBox(panel)
                for label, value in p_choices:
                    widget.addItem(label, value)
                widget.setCurrentIndex(widget.findData(p_value))
                widget.currentIndexChanged.connect(lambda *_: p_write(widget.currentData()))
            else:
                widget = QtWidgets.QLineEdit(panel)
                if p_value is not None:
                    text = ', '.join(map(str, p_value)) if isinstance(p_value, tuple) else str(p_value)
                    widget.setText(text)

                def accept():
                    try:
                        value = p_parse(widget.text().strip())
                    except ValueError:
                        p_status.setText(f'Invalid value for {p_label}')
                    else:
                        p_write(value)

                widget.editingFinished.connect(accept)
            row(p_name, p_label, widget)
            return widget

        def option(p_name, p_label, p_choices=None, p_parse=str):
            return field(p_name, p_label, getattr(settings, p_name),
                         lambda value: apply(p_name, value), p_choices, p_parse)

        def path(p_name, p_label, p_value, p_write):
            container = QtWidgets.QWidget(panel)
            line = QtWidgets.QHBoxLayout(container)
            line.setContentsMargins(0, 0, 0, 0)
            text = QtWidgets.QLineEdit(p_value or '', container)
            text.setToolTip('Local image path. An empty field removes the reference.')
            text.editingFinished.connect(lambda: p_write(text.text().strip() or None))
            line.addWidget(text)
            browse = QtWidgets.QPushButton('Browse…', container)
            browse.setToolTip('Choose or reload a local image file.')
            clear = QtWidgets.QPushButton('Clear', container)
            clear.setToolTip('Remove the image reference.')
            line.addWidget(browse)
            line.addWidget(clear)

            def browse_path():
                selected, _ = QtWidgets.QFileDialog.getOpenFileName(panel, 'Select image', text.text())
                if selected:
                    text.setText(selected)
                    p_write(selected)

            def clear_path():
                text.clear()
                p_write(None)

            browse.clicked.connect(browse_path)
            clear.clicked.connect(clear_path)
            row(p_name, p_label, container)

        def choices(p_values):
            return [(str(value), value) for value in p_values]

        # 2. Add only forms applicable to the selected binding.
        owns_axes = figure._mlpro_axes[axes].get_plot_settings() is settings
        owns_figure = figure._mlpro_settings is settings
        layout = group(column, 'Appearance', True)
        if owns_figure or owns_axes:
            option('dark_mode', 'Dark mode')
        if owns_axes:
            option('show_axes', 'Show axes decorations')
            option('show_grids', 'Show plot grids')
            option('show_legend', 'Show legend')
        if owns_figure:
            option('force_fg', 'Keep window on top')

        layout = group(column, 'Refresh and stream pacing', True)
        if owns_figure:
            option('max_fps', 'Maximum frames per second (0 = unlimited)', p_parse=float)
            if hasattr(p_plot, '_pace_instances'):
                option('max_instances_per_sec', 'Maximum instances per second (0 = unlimited)',
                       p_parse=float)
        option('step_rate', 'Draw every N updates', p_parse=int)
        if settings.view == settings.C_VIEW_ND:
            option('plot_horizon', 'Visible history (0 = all)', p_parse=int)
        if controls is not None and controls.settings is settings:
            option('step_size', 'Packets per step', p_parse=int)
            if not controls.exhausted:
                option('wait_at_end', 'Wait at natural exhaustion')

        if owns_axes and axes.name == '3d':
            layout = group(column, 'Camera and depth shading')
            option('view_3d_projection', 'Camera projection',
                   [('Perspective', 'persp'), ('Orthographic', 'ortho')])
            option('view_3d_focal_length', 'Perspective focal length', p_parse=float)
            option('view_3d_box_aspect', 'Box aspect (x, y, z; empty = native)',
                   p_parse=lambda value: tuple(map(float, value.split(','))) if value else None)
            if any(hasattr(artist, 'set_depthshade') for artist in axes.collections):
                option('view_3d_depthshade', 'Native depth shading',
                       [('Native', None), ('On', True), ('Off', False)])
            if any(getattr(artist, '_mlpro_native_depth_floor', None) is not None
                   for artist in axes.collections):
                option('view_3d_depthshade_minalpha', 'Minimum opacity (0–1; empty = native)',
                       p_parse=lambda value: float(value) if value else None)
            option('view_3d_auto_rotate', 'Auto-rotate camera on refresh')
            for name in ('azim', 'elev', 'roll'):
                option(f'view_3d_auto_rotate_{name}', f'{name.title()} increment (° per refresh)',
                       p_parse=float)

        for layer in ('background', 'foreground') if owns_figure else ():
            layout = group(column, f'{layer.title()} image')
            name = f'{layer}_image'
            path(name, 'Local image file', getattr(settings, name),
                 lambda value, key=name: apply(key, value))
            option(f'show_{layer}', f'Show {layer} image')
            option(f'{layer}_alpha', 'Layer opacity (0–1)', p_parse=float)
            if layer == 'background':
                option('background_fit', 'Canvas fit', choices(settings._image_fits))
                option('background_interpolation', 'Image interpolation',
                       choices(('nearest', 'bilinear')))
            else:
                option('foreground_size', 'Width (fraction of canvas width)', p_parse=float)
                option('foreground_position', 'Canvas anchor', choices(settings._foreground_positions))
                option('foreground_margin', 'Edge margin (fraction of canvas width)', p_parse=float)

        if owns_axes and axes.name == '3d':
            planes = group(column, '3D plane images')
            for slot, plane in enumerate(settings.view_3d_image_planes):
                layout = group(planes, f'Plane {slot + 1}', p_nested=True)

                def set_plane(p_value, p_slot=slot, p_key='image'):
                    records = [record.copy() for record in settings.view_3d_image_planes]
                    records[p_slot][p_key] = p_value
                    apply('view_3d_image_planes', records)

                path(f'plane_{slot}_image', 'Local image file', plane['image'], set_plane)
                for key, label, values, parse in (
                    ('enabled', 'Show image plane', None, str),
                    ('orientation', 'Plane orientation', ('xy', 'xz', 'yz'), str),
                    ('position', 'Normal position (data units)', None, float),
                    ('alpha', 'Plane opacity (0–1)', None, float),
                    ('fit', 'In-plane fit', ('stretch', 'contain'), str),
                    ('resolution', 'Resolution (1–256 cells on longest edge)', None, int),
                ):
                    field(f'plane_{slot}_{key}', label, plane[key],
                          lambda value, k=key, write=set_plane: write(value, p_key=k),
                          choices(values) if values else None, parse)

        eligible = any(hasattr(plot, '_style_stream_markers')
                       for plot, (bound, _) in figure._mlpro_plots.items() if bound is settings)
        if eligible and settings.view == settings.C_VIEW_3D:
            layout = group(column, 'Temporal fading')
            option('temporal_fading', 'Fade older visible 3D observations')
            option('fading_min_alpha', 'Oldest observation opacity factor (0–1)', p_parse=float)
            option('fading_curve', 'Age curve', choices(('linear', 'exponential')))
        if eligible and settings.view in (settings.C_VIEW_2D, settings.C_VIEW_3D):
            layout = group(column, 'Marker styling')
            for name, label, parse in (
                ('shape', 'Native marker shape', str),
                ('size', 'Marker size (points)', float),
                ('alpha', 'Marker opacity (0–1)', float),
                ('edge_color', 'Marker edge color', _color_text),
                ('edge_width', 'Marker edge width (points)', float),
                ('fill_color', 'Filled marker face color', _color_text),
            ):
                option(f'marker_{name}', f'{label} (empty = native)',
                       p_parse=lambda value, convert=parse: convert(value) if value else None)
        column.addStretch()
        p_scroll.setWidget(panel)


# --------------------------------------------------------------------------------------------------
    def _figure_force_foreground_default(self, p_figure: Figure):
        self.set_foreground(p_figure=p_figure, p_enabled=True)


# --------------------------------------------------------------------------------------------------
    def _figure_get_geometry_default(self, p_figure: Figure) -> WindowGeometry:

        # 1 Get size and position
        window = p_figure.canvas.manager.window
        pos = window.pos()
        size = window.size()

        # 2 Get window state
        state_qt = window.windowState()
        if state_qt & QtCore.Qt.WindowState.WindowMinimized:
            state = WSMINIMIZED
        elif state_qt & QtCore.Qt.WindowState.WindowMaximized:
            state = WSMAXIMIZED
        else:
            state = WSNORMAL

        # 3 Return dictionary compatible with type WindowGeometry
        return {
            'xpos': pos.x(),
            'ypos': pos.y(),
            'width': size.width(),
            'height': size.height(),
            'state': state,
        }


# --------------------------------------------------------------------------------------------------
    def _figure_set_geometry_default(self, p_figure: Figure, p_geometry: WindowGeometry):

        # 1 Set size and position
        window = p_figure.canvas.manager.window
        window.move(p_geometry['xpos'], p_geometry['ypos'])
        window.resize(p_geometry['width'], p_geometry['height'])

        # 2 Set window state
        state = p_geometry['state']
        if state == WSMINIMIZED:
            state_qt = QtCore.Qt.WindowState.WindowMinimized
        elif state == WSMAXIMIZED:
            state_qt = QtCore.Qt.WindowState.WindowMaximized
        else:
            state_qt = QtCore.Qt.WindowState.WindowNoState

        window.setWindowState(state_qt)





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class PlotBackendQtAgg(PlotBackendqtagg):
    pass





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class _StreamControls:
    """
    Run a local Qt event loop and present the available stream actions.

    Parameters
    ----------
    p_toolbar : QtWidgets.QToolBar
        Native Matplotlib toolbar to extend.
    """

# --------------------------------------------------------------------------------------------------
    def __init__(self, p_toolbar: QtWidgets.QToolBar) -> None:
        # 1. Reuse Qt's event loop and native media actions.
        self._loop = QtCore.QEventLoop()
        self.exhausted = False
        self.running = False
        style = p_toolbar.style()
        icon = style.StandardPixmap
        self._play_icon = style.standardIcon(icon.SP_MediaPlay)
        self._pause_icon = style.standardIcon(icon.SP_MediaPause)
        self.separator = p_toolbar.addSeparator()
        self.toggle = p_toolbar.addAction(self._play_icon, 'Play')
        self.toggle.setObjectName('mlpro-play-pause')
        self.step = p_toolbar.addAction(
            style.standardIcon(icon.SP_MediaSkipForward), 'Step Forward'
        )
        self.step.setObjectName('mlpro-step-forward')
        self.step.setToolTip('Step Forward by the selected number of packets')
        self.end = p_toolbar.addAction(style.standardIcon(icon.SP_MediaStop), 'End')
        self.end.setObjectName('mlpro-end')
        self.end.setToolTip('End the stream session')


# --------------------------------------------------------------------------------------------------
    def set_state(self, p_running: bool, p_ended: bool) -> None:
        """
        Synchronize the native actions with packet admission.

        Parameters
        ----------
        p_running : bool
            Whether continuous play or a step budget is active.
        p_ended : bool
            Whether End has been requested.
        """

        # 1. Keep End available during natural exhaustion inspection.
        self.running = p_running and not (self.exhausted or p_ended)
        action = 'Pause' if self.running else 'Play'
        self.toggle.setIcon(self._pause_icon if self.running else self._play_icon)
        self.toggle.setText(action)
        self.toggle.setToolTip(action)
        self.toggle.setEnabled(not (p_ended or self.exhausted))
        self.step.setEnabled(not (self.running or p_ended or self.exhausted))
        self.end.setEnabled(not p_ended)
        self.selector.setCurrentText(str(self.settings.step_size))


# --------------------------------------------------------------------------------------------------
    def wait(self) -> None:
        """
        Service Qt events until a workflow action changes admission.
        """

        # 1. Keep the original processing stack suspended.
        self._loop.exec()


# --------------------------------------------------------------------------------------------------
    def wake(self) -> None:
        """
        Return control to the suspended workflow caller.
        """

        # 1. Quit the active wait after the caller has changed its state.
        self._loop.quit()
