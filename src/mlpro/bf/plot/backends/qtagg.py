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
# --                                - Add visual markers, contextual help and resolution feedback
# --                                - Add figure recording, status metrics and documentation link
# --                                - Use a dedicated toolbar, pixel heights and rolling FPS
# -- 2026-12-10  0.7.0     DA       Unify toolbar, expand mode settings and show five plot metrics
# -- 2026-12-14  0.7.1     DA       Remove refresh ratio from the status bar
# --                                - Encapsulate native figure sessions
# --                                - Reset visualization metrics on demand
# -- 2026-12-15  0.8.0     DA       Refine source formatting and logical code sections
# --                                - Bind the Qt session directly to the figure
# --                                - Remove IPS and explain waiting FPS pacing
# --                                - Accept integer maximum FPS values
# --                                - Clarify the visible history tooltip
# -- 2026-12-15  0.8.1     DA       Add artist counts and fixed-width status metrics
# --------------------------------------------------------------------------------------------------

"""
Ver. 0.8.1 (2026-12-15)

This module provides an integration for Matplotlib backend 'qtagg'.
"""


# Python imports
from collections import deque
from collections.abc import Callable
from importlib.resources import as_file, files
from pathlib import Path
from subprocess import PIPE, STDOUT, run
from tempfile import NamedTemporaryFile
from time import monotonic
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
def _marker_icon(p_marker: str, p_color) -> 'QtGui.QIcon':
    """
    Render the native Matplotlib marker path as a Qt combo box icon.
    """

    # 1 Normalize the native marker path for the preview
    from matplotlib.markers import MarkerStyle
    from matplotlib.path import Path

    marker = MarkerStyle(p_marker)
    native = marker.get_path().transformed(marker.get_transform())
    rect = native.get_extents()
    scale = 14 / (max(rect.width, rect.height) or 1)
    center_x = (rect.x0 + rect.x1) / 2
    center_y = (rect.y0 + rect.y1) / 2


    # 2 Build the Qt path from native marker segments
    path = QtGui.QPainterPath()
    commands = {
        Path.MOVETO: path.moveTo, Path.LINETO: path.lineTo,
        Path.CURVE3: path.quadTo, Path.CURVE4: path.cubicTo,
    }
    for vertices, code in native.iter_segments():
        if code == Path.CLOSEPOLY:
            path.closeSubpath()
        else:
            points = [
                QtCore.QPointF(10 + (x - center_x) * scale, 10 - (y - center_y) * scale)
                for x, y in zip(vertices[::2], vertices[1::2])
            ]
            commands[code](*points)


    # 3 Render the preview into a transparent icon
    pixmap = QtGui.QPixmap(20, 20)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    painter.setPen(QtGui.QPen(p_color, 1.5))
    if marker.is_filled():
        painter.setBrush(p_color)
    painter.drawPath(path)
    painter.end()
    return QtGui.QIcon(pixmap)


# --------------------------------------------------------------------------------------------------
def _color_icon(p_rgba: tuple) -> 'QtGui.QIcon':
    """
    Show a named or custom RGBA color as a native Qt swatch.
    """

    # 1 Border the swatch so white and transparent choices remain identifiable.
    pixmap = QtGui.QPixmap(20, 20)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setPen(QtGui.QColor('#808080'))
    painter.setBrush(QtGui.QColor.fromRgbF(*p_rgba))
    painter.drawRect(2, 4, 15, 11)
    painter.end()
    return QtGui.QIcon(pixmap)





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class PlotBackendqtagg(PlotBackend):
    """
    Integrates the Matplotlib backend 'qtagg' into MLPro.
    """

    C_NAME = 'qtagg'
    C_EDITABLE_SETTINGS = True

# --------------------------------------------------------------------------------------------------
    @staticmethod
    def _get_session(p_figure: Figure):
        """
        Return the private Qt session associated with the figure.
        """

        return getattr(p_figure, '_mlpro_qt_session', None)


# --------------------------------------------------------------------------------------------------
    def draw_figure(self, p_figure: Figure, p_idle: bool = False) -> None:
        """
        Render the figure immediately or schedule a native idle draw.
        """

        # 1 Resolve the session and render the figure
        session = self._get_session(p_figure=p_figure)
        super().draw_figure(p_figure=p_figure, p_idle=p_idle and session is None)


        # 2 Account for the completed refresh
        if session is not None:
            session.complete_refresh()


# --------------------------------------------------------------------------------------------------
    def reset_metrics(self, p_figure: Figure, p_reset_instances: bool = True) -> None:
        """
        Reset the figure's visualization metrics.

        Parameters
        ----------
        p_figure : Figure
            Figure whose metrics are reset.
        p_reset_instances : bool, optional
            Whether to also reset the processed instance counter.
        """

        session = self._get_session(p_figure=p_figure)
        if session is not None:
            session.reset_metrics(p_reset_instances=p_reset_instances)


# --------------------------------------------------------------------------------------------------
    def count_update(self, p_figure: Figure) -> None:
        """
        Account for one admitted plot update.
        """

        session = self._get_session(p_figure=p_figure)
        if session is not None:
            session.updates += 1


# --------------------------------------------------------------------------------------------------
    def tracks_instances(self, p_figure: Figure) -> bool:
        """
        Return whether instance metrics are available for the figure.
        """

        return self._get_session(p_figure=p_figure) is not None


# --------------------------------------------------------------------------------------------------
    def count_instances(self, p_figure: Figure, p_count: int) -> None:
        """
        Account for the given number of input instances.
        """

        session = self._get_session(p_figure=p_figure)
        if session is not None:
            session.instances += p_count


# --------------------------------------------------------------------------------------------------
    def set_instance_metric(self, p_figure: Figure, p_enabled: bool) -> None:
        """
        Enable or disable the instance metric for the figure.
        """

        session = self._get_session(p_figure=p_figure)
        if session is not None:
            session.set_instance_metric(p_enabled=p_enabled)


# --------------------------------------------------------------------------------------------------
    def apply_figure_settings(self, p_figure: Figure, p_resize: bool = False) -> bool:
        """
        Apply native figure settings and report whether they were handled.
        """

        session = self._get_session(p_figure=p_figure)
        if session is None:
            return False
        session.apply_settings(p_resize=p_resize)
        return True


# --------------------------------------------------------------------------------------------------
    def is_recording(self, p_figure: Figure) -> bool:
        """
        Return whether a recording is active for the figure.
        """

        session = self._get_session(p_figure=p_figure)
        return session is not None and session.writer is not None


# --------------------------------------------------------------------------------------------------
    def stop_recording(self, p_figure: Figure, p_flush: bool = False) -> None:
        """
        Finish a figure recording, optionally flushing pending plot changes.
        """

        session = self._get_session(p_figure=p_figure)
        if session is not None:
            if p_flush and session.writer is not None:
                p_figure._mlpro_host._draw_pending_plot(p_service_events=False)
            session.stop()


# --------------------------------------------------------------------------------------------------
    def set_refresh_active(self, p_figure: Figure, p_active: bool) -> None:
        """
        Notify the backend of the active refresh state.
        """

        session = self._get_session(p_figure=p_figure)
        if session is not None:
            session.set_refresh_active(p_active=p_active)


# --------------------------------------------------------------------------------------------------
    def on_gui_thread(self) -> bool:
        """
        Return whether the calling thread can use Qt's event loop.
        """

        # 1 Use Qt's main-thread identity even before window creation.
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

        # 1 Resolve the native window
        window = getattr(p_figure.canvas.manager, 'window', None)
        if window is None:
            return


        # 2 Change the window flag without losing visibility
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
        Add workflow actions to the dedicated MLPro toolbar.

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

        # 1 Skip interactive controls for toolbar-free figures
        toolbar = p_figure.canvas._mlpro_toolbar
        if not isinstance(toolbar, QtWidgets.QToolBar) or not toolbar.isVisible():
            return None


        # 2 Connect the stream actions
        controls = _StreamControls(p_toolbar=toolbar)
        p_figure._mlpro_stream_controls = controls
        controls.settings = p_settings
        controls.toggle.triggered.connect(lambda: p_pause() if controls.running else p_play())
        controls.step.triggered.connect(p_step)
        controls.end.triggered.connect(p_end)


        # 3 Configure the editable step-size selector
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
        controls.selector_action = toolbar.insertWidget(controls.separators[1], selector)


        # 4 Fit the toolbar to its controls
        toolbar.setFixedWidth(toolbar.sizeHint().width())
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

        # 1 Remove only actions contributed by the stream toolbar.
        controls = p_figure._mlpro_stream_controls
        del p_figure._mlpro_stream_controls
        for action in (controls.toggle, controls.step, controls.end):
            action.triggered.disconnect()
        controls.selector.activated.disconnect()
        controls.selector.lineEdit().editingFinished.disconnect()
        toolbar = p_figure.canvas._mlpro_toolbar
        for action in (
            *controls.separators,
            controls.toggle,
            controls.step,
            controls.selector_action,
            controls.end,
        ):
            toolbar.removeAction(action)
            action.deleteLater()
        toolbar.setFixedWidth(toolbar.sizeHint().width())


# --------------------------------------------------------------------------------------------------
    def add_settings_menu(self, p_figure: Figure, p_plots: dict) -> None:
        """
        Attach a fixed MLPro toolbar beside the native navigation toolbar.
        """

        # 1 Resolve the native figure window
        canvas = p_figure.canvas
        window = getattr(canvas.manager, 'window', None)
        if not isinstance(window, QtWidgets.QMainWindow):
            return


        # 2 Create the figure session and toolbar
        session = _QtFigureSession(p_figure=p_figure)
        p_figure._mlpro_qt_session = session
        toolbar = QtWidgets.QToolBar('MLPro', window)
        toolbar.setObjectName('mlpro-toolbar')
        toolbar.setMovable(False)
        toolbar.setFloatable(False)
        toolbar.setAllowedAreas(QtCore.Qt.ToolBarArea.TopToolBarArea)
        toolbar.setIconSize(QtCore.QSize(24, 24))
        spacer_bar = QtWidgets.QToolBar(window)
        spacer_bar.setMovable(False)
        spacer_bar.setFloatable(False)
        spacer_bar.setObjectName('mlpro-toolbar-spacer')
        spacer_bar.setStyleSheet(
            'QToolBar#mlpro-toolbar-spacer { padding: 0; border: 0; spacing: 0; }'
        )
        spacer = QtWidgets.QWidget(spacer_bar)
        spacer.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Preferred
        )
        spacer_bar.addWidget(spacer)
        spacer_bar.addWidget(toolbar)
        window.addToolBar(QtCore.Qt.ToolBarArea.TopToolBarArea, spacer_bar)
        canvas._mlpro_toolbar_spacer = spacer_bar
        canvas._mlpro_toolbar = toolbar
        tooltip_attribute = QtCore.Qt.WidgetAttribute.WA_AlwaysShowToolTips
        canvas._mlpro_tooltip_attribute = window.testAttribute(tooltip_attribute)
        window.setAttribute(tooltip_attribute)
        toolbar.addAction(session.record_action)
        toolbar.addSeparator()


        # 3 Create the plot settings button
        button = QtWidgets.QToolButton(toolbar)
        menu_icon = QtGui.QPixmap(26, 26)
        menu_icon.fill(QtCore.Qt.GlobalColor.transparent)
        with QtGui.QPainter(menu_icon) as painter:
            pen = QtGui.QPen(QtCore.Qt.GlobalColor.black, 1.5)
            pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
            for y in (6, 13, 20):
                painter.drawLine(QtCore.QLineF(3, y + 0.5, 23, y + 0.5))
        button.setIcon(QtGui.QIcon.fromTheme('preferences-system-symbolic', QtGui.QIcon(menu_icon)))
        button.setIconSize(QtCore.QSize(26, 26))
        button.setObjectName('mlpro-plot-settings-button')
        button.setToolTip('Plot settings')
        toolbar.addWidget(button)
        toolbar.addSeparator()


        # 4 Add the documentation link
        with as_file(files(__package__).joinpath('icon_transparent.png')) as icon_path:
            pixmap = QtGui.QPixmap(str(icon_path))
            icon = QtGui.QIcon(pixmap)
        documentation = QtGui.QAction(icon, 'MLPro documentation', toolbar)
        documentation.setObjectName('mlpro-documentation-action')
        documentation.setToolTip(
            'MLPro – The integrative middleware framework for standardized machine learning '
            'in Python'
        )
        documentation.triggered.connect(
            lambda: QtGui.QDesktopServices.openUrl(QtCore.QUrl('https://mlpro.readthedocs.io/'))
        )
        logo = QtWidgets.QToolButton(toolbar)
        logo.setDefaultAction(documentation)
        logo.setObjectName('mlpro-logo-button')
        logo.setFixedHeight(button.sizeHint().height())
        logo_height = button.iconSize().height()
        logo.setIconSize(QtCore.QSize(
            round(logo_height * pixmap.width() / pixmap.height()), logo_height
        ))
        logo.setAutoRaise(button.autoRaise())
        logo_action = toolbar.addWidget(logo)
        logo_action.setObjectName('mlpro-documentation-action')
        logo_action.setIcon(icon)
        logo_action.setToolTip(documentation.toolTip())
        logo_action.triggered.connect(documentation.trigger)
        toolbar.setFixedWidth(toolbar.sizeHint().width())


        # 5 Track settings targets and connect the editor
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
        session.settings_button = button
        button.clicked.connect(open_settings)


# --------------------------------------------------------------------------------------------------
    def remove_settings_menu(self, p_figure: Figure) -> None:
        """
        Remove the session's settings button and editor after its last binding ends.
        """

        # 1 Release native controls owned by this plot session.
        canvas = p_figure.canvas
        session = self._get_session(p_figure=p_figure)
        if session is not None:
            session.close()
            del p_figure._mlpro_qt_session


        # 2 Detach toolbar and canvas integration
        toolbar = getattr(canvas, '_mlpro_toolbar', None)
        if toolbar is not None:
            window = toolbar.window()
            window.setAttribute(
                QtCore.Qt.WidgetAttribute.WA_AlwaysShowToolTips, canvas._mlpro_tooltip_attribute
            )
            del canvas._mlpro_tooltip_attribute
            canvas.mpl_disconnect(canvas._mlpro_settings_click)
            del canvas._mlpro_toolbar
            spacer_bar = canvas._mlpro_toolbar_spacer
            window.removeToolBar(spacer_bar)
            spacer_bar.deleteLater()
            del canvas._mlpro_toolbar_spacer


        # 3 Close the settings editor
        dialog = getattr(canvas, '_mlpro_settings_dialog', None)
        if dialog is not None:
            dialog.close()


# --------------------------------------------------------------------------------------------------
    def close_settings(self, p_figure: Figure, p_plot) -> None:
        """
        Leave the shared editor open for surviving settings targets.
        """

        # 1 Binding reconciliation refreshes the editor after the plot is removed.


# --------------------------------------------------------------------------------------------------
    def _show_settings(self, p_plot) -> None:
        """
        Open the modeless editor and select the supplied live settings target.
        """

        # 1 Reuse an existing editor when available
        figure = p_plot._figure
        if p_plot not in getattr(figure, '_mlpro_plots', ()):
            return
        canvas = figure.canvas
        dialog = getattr(canvas, '_mlpro_settings_dialog', None)
        if dialog is not None:
            canvas._mlpro_refresh_targets(p_plot.get_plot_settings(), True)
            dialog.raise_()
            return


        # 2 Build a new modeless editor
        dialog = QtWidgets.QDialog(canvas.manager.window)
        dialog.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.setAttribute(QtCore.Qt.WidgetAttribute.WA_AlwaysShowToolTips)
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
        status.setObjectName('mlpro-settings-status')
        root.addWidget(status)
        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.StandardButton.Close)
        buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Close).setToolTip(
            'Close this editor. Valid changes are already applied.'
        )
        buttons.rejected.connect(dialog.close)
        root.addWidget(buttons)
        current_plots = {}
        signature = None


        # 3 Define target rendering and reconciliation
        def render():
            plot = current_plots.get(targets.currentData())
            if plot is not None:
                status.clear()
                dialog._mlpro_plot = ref(plot)
                self._settings_form(p_plot=plot, p_scroll=scroll, p_status=status)

        def refresh(p_selected=None, p_force=False):
            nonlocal signature
            plots = {}
            for plot, (settings, axes) in getattr(figure, '_mlpro_plots', {}).items():
                plots.setdefault(settings, plot)
            if not plots:
                return
            state = tuple(
                (
                    settings, plot, settings.axes, settings.axes.get_title(),
                    figure._mlpro_axes[settings.axes],
                )
                for settings, plot in plots.items()
            )
            state += (
                figure._mlpro_settings,
                getattr(figure, '_mlpro_stream_controls', None),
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


        # 4 Connect the editor lifecycle and show it
        draw_connection = canvas.mpl_connect(
            'draw_event', lambda event: refresh() if not event.canvas.is_saving() else None
        )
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

        Marker previews use native Matplotlib paths. Color choices preserve the exact saved RGBA
        value even when there is no corresponding named swatch.
        """

        # 1 Resolve the selected plot and prepare its form
        figure = p_plot._figure
        settings = p_plot.get_plot_settings()
        axes = settings.axes
        controls = getattr(figure, '_mlpro_stream_controls', None)
        panel = QtWidgets.QWidget()
        column = QtWidgets.QVBoxLayout(panel)
        layout = None


        # 2 Define reusable form and field handlers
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
            if p_name.endswith('_image') or p_name in (
                'view_3d_image_planes', 'show_background', 'show_foreground',
            ):
                canvas_state = getattr(figure, '_mlpro_canvas_images', None)
                plane_state = getattr(axes, '_mlpro_image_planes', None)
                caches = [state for state in (
                    canvas_state[0] if canvas_state else None,
                    plane_state[1] if plane_state else None,
                ) if state is not None]
                if any(image is None for cache in caches for _, image in cache.values()):
                    p_status.setText('An image could not be loaded. Check the local path.')


        # 3 Define contextual option tooltips
        tooltips = {
            'dark_mode': (
                'Use a dark canvas and higher-contrast default colors. Explicit colors are '
                'retained.'
            ),
            'show_axes': 'Show axis lines, labels and ticks independently of the grids.',
            'show_grids': 'Show grid lines without changing axis decorations.',
            'show_legend': 'Show the legend. Hidden legends retain their entries.',
            'force_fg': 'Keep the figure above other windows while monitoring the stream.',
            'show_statusbar': 'Show instances, updates, artist counts, frames and rolling FPS.',
            'video_format': 'MP4 uses FFmpeg. GIF uses Pillow.',
            'aspect_ratio': 'Set canvas framing. Individual follows the window dimensions.',
            'video_enabled': 'Enable the Record button while keeping recording settings editable.',
            'video_height': 'Use drawable pixels or choose a standard size for fixed framing.',
            'video_fps': 'Playback frames per second. GIF uses native delay rounding.',
            'video_crf': 'H.264 compression quality. Lower values retain more detail.',

            'max_fps': (
                'Limit automatic redraws to the specified frames per second by waiting when '
                'necessary. Enter a whole number. No requested frames are skipped. Zero disables pacing.'
            ),
            'step_rate': 'Draw every N plot updates. Maximum FPS paces the requested draws.',
            'plot_horizon': (
                'Show the latest N retained observations. Zero or a negative integer shows '
                'all retained data. The internal data history is preserved.'
            ),
            'step_size': (
                'Advance this many complete packets per step. One packet can hold several '
                'observations.'
            ),
            'wait_at_end': 'Keep the plot open for inspection after natural exhaustion.',
            'view_3d_projection': (
                'Perspective foreshortens distant objects. Orthographic preserves parallel '
                'lines.'
            ),
            'view_3d_focal_length': (
                'Adjust the perspective field of view. Larger values narrow the field. '
                'Orthographic ignores it.'
            ),
            'view_3d_box_aspect': (
                'Enter positive x, y and z display proportions separated by commas. '
                'Blank uses the native aspect. Use equal ratios for a cubic box.'
            ),
            'view_3d_depthshade': (
                'Use camera depth to shade points independently of temporal fading. '
                'Native restores the artist baseline. Stream observations start unshaded.'
            ),
            'view_3d_depthshade_minalpha': (
                'Set the opacity floor from 0 to 1 while shading is enabled. Blank restores it.'
            ),
            'view_3d_auto_rotate': 'Advance the camera angles on every automatic draw.',
            'show_background': (
                'Show the selected file behind the plot. The layer starts hidden and appears in '
                'exports.'
            ),
            'show_foreground': (
                'Show the selected file above the plot. The layer starts hidden and appears in '
                'exports.'
            ),
            'background_alpha': (
                'Multiply the image alpha. Zero hides the layer. One retains its original '
                'opacity.'
            ),
            'foreground_alpha': (
                'Multiply the watermark alpha. Lower it to keep underlying plot details '
                'readable.'
            ),
            'background_fit': (
                'Cover fills and may crop. Contain preserves the whole image. Stretch fills '
                'without preserving proportions. Original uses one source pixel per canvas pixel.'
            ),
            'background_interpolation': (
                'Nearest preserves crisp pixels. Bilinear smooths the image when resized and is '
                'the default.'
            ),
            'foreground_size': 'Set watermark width as a fraction of canvas width, above 0 to 1.',
            'foreground_position': (
                'Anchor the watermark when the canvas resizes. The default is bottom right.'
            ),
            'foreground_margin': (
                'Inset anchored edges by a fraction of canvas width, 0 to below 0.5.'
            ),
            'enabled': 'Show the image at this plane position when it is inside the axes limits.',
            'orientation': 'Choose XY, XZ or YZ. The remaining axis controls the plane position.',
            'position': (
                'Set the normal-axis coordinate in data units. The plane hides outside the '
                'current limits.'
            ),
            'alpha': 'Multiply image alpha. Lower opacity to view points behind the plane.',
            'fit': 'Stretch to fill the plane or contain it at its original aspect ratio.',
            'resolution': (
                'Cells along the longest raster edge. Default is 100. More cells preserve '
                'detail and can substantially slow redraws. Start low and increase as needed.'
            ),
            'temporal_fading': (
                'Fade observations by relative age within retained history. The newest keeps '
                'its full marker opacity and the oldest uses the configured multiplier. '
                'Use this to see movement, evolving clusters or concept drift.'
            ),
            'fading_min_alpha': (
                'Multiply the oldest retained observation opacity by this factor. Default is '
                '0.1. Zero hides the oldest point and one keeps all ages equally opaque.'
            ),
            'fading_curve': (
                'Linear changes opacity evenly with age and is the default. Exponential '
                'emphasizes recent observations by fading them more quickly as they age.'
            ),
            'marker_shape': 'Choose a marker symbol. Default preserves the semantic marker.',
            'marker_size': 'Set marker size in typographic points. Blank restores the native size.',
            'marker_alpha': (
                'Set point opacity before age fading and depth shading. Blank restores native '
                'opacity.'
            ),
            'marker_edge_color': 'Choose the marker edge color. Default uses the semantic color.',
            'marker_edge_width': 'Set edge width in points. Blank restores the native width.',
            'marker_fill_color': 'Choose a filled symbol color. Default uses the semantic color.',
        }


        # 4 Build reusable field widgets
        def row(p_name, p_label, p_field):
            label = QtWidgets.QLabel(p_label, panel)
            label.setObjectName(p_name + '_label')
            label.setWordWrap(True)
            label.setBuddy(p_field)
            key = p_name.split('_', maxsplit=2)[-1] if p_name.startswith('plane_') else p_name
            if key == 'image' or key.endswith('_image'):
                tooltip = 'Choose a local static image. Visibility is controlled separately.'
            elif key.startswith('view_3d_auto_rotate_'):
                angle = key.rsplit('_', 1)[-1]
                tooltip = f'Advance {angle} in degrees per automatic draw.'
            else:
                tooltip = tooltips[key]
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
                for choice in p_choices:
                    if len(choice) == 3:
                        label, value, icon = choice
                        widget.addItem(icon, label, value)
                    else:
                        label, value = choice
                        widget.addItem(label, value)
                widget.setCurrentIndex(widget.findData(p_value))
                widget.currentIndexChanged.connect(lambda *_: p_write(widget.currentData()))
            else:
                widget = QtWidgets.QLineEdit(panel)
                if p_value is not None:
                    text = (
                        ', '.join(map(str, p_value)) if isinstance(p_value, tuple) else str(p_value)
                    )
                    widget.setText(text)

                def accept():
                    nonlocal p_value
                    resolution = p_name.endswith('_resolution')
                    try:
                        value = p_parse(widget.text().strip())
                    except ValueError:
                        if resolution:
                            widget.setText(str(p_value))
                            p_status.setText(
                                'Enter a whole number. The previous resolution was kept.'
                            )
                        else:
                            p_status.setText(f'Invalid value for {p_label}')
                        return
                    if resolution:
                        lower, upper = settings._plane_resolution_bounds
                        corrected = max(lower, min(upper, value))
                        p_value = corrected
                        widget.setText(str(corrected))
                        p_write(corrected)
                        if corrected != value:
                            p_status.setText(f'Resolution adjusted from {value} to {corrected}.')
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
            text.setObjectName(p_name + '_path')
            text.setToolTip('Local image path. Clearing it preserves the visibility setting.')

            def accept_path():
                if text.isModified():
                    text.setModified(False)
                    p_write(text.text().strip() or None)

            text.editingFinished.connect(accept_path)
            line.addWidget(text)
            browse = QtWidgets.QPushButton('Browse…', container)
            browse.setObjectName(p_name + '_browse')
            browse.setToolTip('Choose or reload a local image file without changing visibility.')
            clear = QtWidgets.QPushButton('Clear', container)
            clear.setObjectName(p_name + '_clear')
            clear.setToolTip('Remove the image reference without changing visibility.')
            line.addWidget(browse)
            line.addWidget(clear)

            def browse_path():
                selected, _ = QtWidgets.QFileDialog.getOpenFileName(
                    panel, 'Select image', text.text()
                )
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


        # 5 Create appearance controls for the selected binding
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
            option('show_statusbar', 'Show status bar')
            option('aspect_ratio', 'Aspect Ratio', choices(settings._video_choices['aspect_ratio']))


        # 6 Configure refresh pacing
        layout = group(column, 'Refresh pacing', True)
        if owns_figure:
            option('max_fps', 'Maximum FPS (≥0)', p_parse=int)
        option('step_rate', 'Draw step (≥1)', p_parse=int)
        option('plot_horizon', 'Visible history', p_parse=int)
        if controls is not None and controls.settings is settings:
            option('step_size', 'Packets per step (≥1)', p_parse=int)
            if not controls.exhausted:
                option('wait_at_end', 'Wait at natural exhaustion')


        # 7 Create point style and temporal fading controls
        points = group(column, '2D/3D Data Points')
        from matplotlib.colors import CSS4_COLORS, to_rgba
        from matplotlib.markers import MarkerStyle

        layout = group(points, 'Marker Style', p_nested=True)
        ink = panel.palette().color(QtGui.QPalette.ColorRole.Text)
        symbols = [('Default', None)] + [
            (name.replace('_', ' ').capitalize(), symbol, _marker_icon(symbol, ink))
            for symbol, name in MarkerStyle.markers.items()
            if isinstance(symbol, str) and symbol not in ('', ' ', 'None', 'none')
        ]
        colors = [('Default', None)]
        for name in sorted(CSS4_COLORS):
            rgba = to_rgba(name)
            colors.append((name, rgba, _color_icon(p_rgba=rgba)))
        for key, label, standard, make_icon in (
            ('marker_shape', 'Shape', symbols, lambda value: _marker_icon(value, ink)),
            ('marker_edge_color', 'Edge color', colors, _color_icon),
            ('marker_fill_color', 'Fill color', colors, _color_icon),
        ):
            value = getattr(settings, key)
            entries = standard
            if all(value != item[1] for item in standard):
                entries = [*standard, (f'Current ({value})', value, make_icon(value))]
            option(key, label, entries)
        for name, label in (
            ('size', 'Marker size (>0)'),
            ('alpha', 'Marker opacity (0–1)'),
            ('edge_width', 'Edge width (≥0)'),
        ):
            option(
                f'marker_{name}', label, p_parse=lambda value: float(value) if value else None
            )
        layout = group(points, 'Temporal Fading', p_nested=True)
        option('temporal_fading', 'Fade older visible observations')
        option('fading_min_alpha', 'Oldest opacity factor (0–1)', p_parse=float)
        option('fading_curve', 'Age curve', choices(('linear', 'exponential')))


        # 8 Configure camera and depth shading
        if owns_axes:
            layout = group(column, '3D Camera and Depth Shading')
            option('view_3d_projection', 'Camera projection',
                   [('Perspective', 'persp'), ('Orthographic', 'ortho')])
            option('view_3d_focal_length', 'Focal length (>0)', p_parse=float)
            option('view_3d_box_aspect', 'Box aspect (>0 each)',
                   p_parse=lambda value: tuple(map(float, value.split(','))) if value else None)
            option('view_3d_depthshade', 'Native depth shading',
                   [('Native', None), ('On', True), ('Off', False)])
            option('view_3d_depthshade_minalpha', 'Minimum opacity (0–1)',
                   p_parse=lambda value: float(value) if value else None)
            option('view_3d_auto_rotate', 'Auto-rotate camera on refresh')
            for name in ('azim', 'elev', 'roll'):
                option(f'view_3d_auto_rotate_{name}', f'{name.title()} increment',
                       p_parse=float)


        # 9 Configure three-dimensional image planes
        if owns_axes:
            planes = group(column, '3D Plane Images')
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
                    ('position', 'Normal position', None, float),
                    ('alpha', 'Plane opacity (0–1)', None, float),
                    ('fit', 'In-plane fit', ('stretch', 'contain'), str),
                    ('resolution', 'Resolution (1-1000)', None, int),
                ):
                    field(f'plane_{slot}_{key}', label, plane[key],
                          lambda value, k=key, write=set_plane: write(value, p_key=k),
                          choices(values) if values else None, parse)


        # 10 Configure canvas image layers
        for layer in ('background', 'foreground') if owns_figure else ():
            layout = group(column, f'{layer.title()} Image')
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
                option('foreground_size', 'Width (0 < value ≤ 1)', p_parse=float)
                option('foreground_position', 'Canvas anchor',
                       choices(settings._foreground_positions))
                option('foreground_margin', 'Edge margin (0 ≤ value < 0.5)', p_parse=float)


        # 11 Configure video recording
        if owns_figure:
            layout = group(column, 'Video Recording')
            option('video_enabled', 'Enable recording')
            for name, label in (
                ('video_format', 'Format'),
                ('video_height', 'Resolution'),
                ('video_fps', 'Playback FPS'),
                ('video_crf', 'Compression quality'),
            ):
                entries = choices(settings._video_choices[name])
                if name == 'video_height':
                    entries = [('Individual', 0)]
                if name == 'video_crf':
                    entries = list(zip(('Maximum', 'High', 'Standard', 'Compact'),
                                       settings._video_choices[name]))
                option(name, label, entries)
            dimensions = QtWidgets.QLineEdit(panel)
            dimensions.setReadOnly(True)
            dimensions.setObjectName('video_capture_size')
            layout.addRow('Capturing resolution', dimensions)


        # 12 Publish the form and synchronize recording controls
        column.addStretch()
        p_scroll.setWidget(panel)
        if owns_figure:
            self._get_session(p_figure=figure).refresh_recording_form()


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
class _QtFigureSession:
    """
    Own recording and visualization statistics for one native Qt figure.

    Parameters
    ----------
    p_figure : Figure
        Hosted Matplotlib figure.
    """

# --------------------------------------------------------------------------------------------------
    def __init__(self, p_figure: Figure) -> None:
        # 1 Create the native status bar and metric labels
        self.figure = p_figure
        self.canvas = p_figure.canvas
        self.window = self.canvas.manager.window
        self.statusbar = QtWidgets.QStatusBar(self.window)
        self.window.setStatusBar(self.statusbar)
        metrics = (
            ('Updates', 'Admitted Plottable update calls, including delegated calls.', 10),
            ('Artists', 'Number of Matplotlib artists in the current axes (Data / Total).\n'
                        'Data: Lines, collections, patches, images, texts and custom artists; '
                        'excludes axis decorations and the legend.\n'
                        'Total: All direct axes children, including axis elements, titles and legends.\n'
                        'A continuously increasing count may indicate obsolete plot objects '
                        'that were not removed.', 15),
            ('Frames', 'Completed on-screen refreshes, including independent redraws.', 10),
            ('FPS', 'Rolling frames per second over up to 25 completed refresh intervals.', 6),
        )
        self.labels = tuple(self._create_metric(*metric) for metric in metrics)
        for index, label in enumerate(self.labels):
            if index:
                separator = QtWidgets.QFrame(self.statusbar)
                separator.setFrameShape(QtWidgets.QFrame.Shape.VLine)
                separator.setFrameShadow(QtWidgets.QFrame.Shadow.Sunken)
                self.statusbar.addWidget(separator)
            self.statusbar.addWidget(label.parentWidget())


        # 2 Create the recording action
        self.record_action = QtGui.QAction('Record', self.window)
        self.record_action.setObjectName('mlpro-record-action')
        self.record_action.setCheckable(True)
        self.record_action.triggered.connect(self.toggle_recording)
        self._update_record_action()


        # 3 Initialize refresh statistics and session state
        self._refresh_time = None
        self._refresh_intervals = deque(maxlen=25)
        self._refresh_active = True
        self._settings_locked_by_play = False
        self._refresh_fps = 0.0
        self.updates = 0
        self.frames = 0
        self.instances = 0
        self._instance_widgets = ()
        self._window_size = self.window.size()
        self._applying_ratio = False
        self.writer = None
        self._capturing = False


        # 4 Attach native canvas callbacks
        self._close_id = self.canvas.mpl_connect('close_event', self._close_window)
        self._resize_id = self.canvas.mpl_connect(
            'resize_event', self._canvas_resized
        )


# --------------------------------------------------------------------------------------------------
    def apply_settings(self, p_resize: bool) -> None:
        """
        Apply host status and video preferences.

        Parameters
        ----------
        p_resize : bool
            Whether to apply a fixed aspect ratio to the drawable canvas.
        """

        # 1 Apply status bar visibility
        settings = self.figure._mlpro_settings
        self.window.layout().activate()
        height = self.canvas.height()
        if self.statusbar.isHidden() == settings.show_statusbar:
            bar_height = self.statusbar.sizeHint().height()
            self.statusbar.setVisible(settings.show_statusbar)
            if self.writer is not None:
                height_delta = bar_height if settings.show_statusbar else -bar_height
                self.window.setFixedHeight(self.window.height() + height_delta)


        # 2 Apply fixed framing without changing canvas height
        if p_resize and self.writer is None and settings.aspect_ratio != 'Individual':
            width_ratio, height_ratio = map(int, settings.aspect_ratio.split(':'))
            width = max(1, round(height * width_ratio / height_ratio))
            extra_width = self.window.width() - self.canvas.width()
            self._applying_ratio = True
            try:
                self.window.resize(width + extra_width, self.window.height())
            finally:
                self._applying_ratio = False


        # 3 Synchronize recording controls
        self._window_size = self.window.size()
        self.record_action.setEnabled(settings.video_enabled or self.writer is not None)
        self.refresh_recording_form()


# --------------------------------------------------------------------------------------------------
    def _canvas_resized(self, p_event) -> None:
        """
        Refresh recording dimensions and release a fixed ratio after a manual resize.
        """

        resized = self.window.size() != self._window_size
        self._window_size = self.window.size()
        settings = self.figure._mlpro_settings
        if (
            resized and settings is not None and settings.aspect_ratio != 'Individual'
            and not self._applying_ratio and self.writer is None
        ):
            width, height = map(int, settings.aspect_ratio.split(':'))
            if abs(self.canvas.width() - self.canvas.height() * width / height) > 1:
                settings._set_option(p_name='aspect_ratio', p_value='Individual')
                settings._set_option(p_name='video_height', p_value=0)
                settings._save_option(p_name='aspect_ratio')
                settings._save_option(p_name='video_height')
        self.refresh_recording_form()


# --------------------------------------------------------------------------------------------------
    def _create_metric(self, p_name: str, p_tooltip: str, p_digits: int):
        """
        Create a metric with a fixed-width value field and independent name label.
        """

        widget = QtWidgets.QWidget(self.statusbar)
        layout = QtWidgets.QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        name = QtWidgets.QLabel(p_name + ':', widget)
        value = QtWidgets.QLabel(widget)
        value.setAlignment(QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter)
        font_metrics = value.fontMetrics()
        digit_width = max(font_metrics.horizontalAdvance(str(digit)) for digit in range(10))
        # Reserve a common field width while keeping each value next to its name.
        field_width = max(
            name.fontMetrics().horizontalAdvance('Instances:') + 4 + 10 * digit_width,
            name.fontMetrics().horizontalAdvance('Artists:') + 4 + 14 * digit_width
            + font_metrics.horizontalAdvance('/'),
            name.sizeHint().width() + 4 + (
                (p_digits - 1) * digit_width + font_metrics.horizontalAdvance('/')
                if p_name == 'Artists' else p_digits * digit_width
            ),
        )
        for element in (widget, name, value):
            element.setToolTip(p_tooltip)
        layout.addWidget(name)
        layout.addWidget(value, 1)
        widget.setFixedWidth(field_width)
        return value


# --------------------------------------------------------------------------------------------------
    def set_instance_metric(self, p_enabled: bool) -> None:
        """
        Activate the optional instance label for a figure with a stream input boundary.
        """

        if p_enabled and not self._instance_widgets:
            label = self._create_metric(
                'Instances', 'Ordinary stream instances processed at this figure’s input boundary.', 10
            )
            separator = QtWidgets.QFrame(self.statusbar)
            separator.setFrameShape(QtWidgets.QFrame.Shape.VLine)
            separator.setFrameShadow(QtWidgets.QFrame.Shadow.Sunken)
            self.statusbar.insertWidget(0, label.parentWidget())
            self.statusbar.insertWidget(1, separator)
            self._instance_widgets = label, separator
        elif not p_enabled and self._instance_widgets:
            for widget in (self._instance_widgets[0].parentWidget(), self._instance_widgets[1]):
                self.statusbar.removeWidget(widget)
                widget.deleteLater()
            self._instance_widgets = ()


# --------------------------------------------------------------------------------------------------
    def reset_metrics(self, p_reset_instances: bool = True) -> None:
        """
        Reset the visualization counters and rolling frame rate.

        Parameters
        ----------
        p_reset_instances : bool, optional
            Whether to also reset the processed instance counter.
        """

        # 1 Reset counters and rolling frame statistics
        self.updates = 0
        self.frames = 0
        if p_reset_instances:
            self.instances = 0
        self._refresh_time = None
        self._refresh_intervals.clear()
        self._refresh_fps = 0.0


        # 2 Publish the reset metrics when visible
        if self.figure._mlpro_settings.show_statusbar:
            self.update_status()


# --------------------------------------------------------------------------------------------------
    def update_status(self) -> None:
        """
        Show the figure's current metrics without affecting the plot canvas.
        """

        # 1 Publish the current metric snapshot.
        if self._instance_widgets:
            self._instance_widgets[0].setText(str(self.instances))
        axes = self.figure._mlpro_settings.axes
        if axes is not None and axes in self.figure.axes:
            children = axes.get_children()
            # Exclude built-in decorations by counting only plot-specific artist groups.
            data = sum(len(group) for group in (
                axes.lines, axes.collections, axes.patches, axes.images, axes.texts, axes.artists
            ))
            artists = f'{data}/{len(children)}'
        else:
            artists = '0/0'

        fps = self._refresh_fps
        for label, text in zip(self.labels, (
            str(self.updates), artists, str(self.frames), f'{fps:.1f}',
        )):
            label.setText(text)


# --------------------------------------------------------------------------------------------------
    def _frame_size(self, p_height: int | None = None) -> tuple[int, int]:
        """
        Resolve encoder dimensions for the recording, preview or a resolution choice.

        Parameters
        ----------
        p_height : int or None, optional
            Candidate output height in pixels. None uses the selected recording height.

        Returns
        -------
        tuple[int, int]
            Output width and height in encoder pixels.
        """

        # 1 Resolve the fixed preset for the selected aspect ratio.
        settings = self.figure._mlpro_settings
        height = settings.video_height if p_height is None else p_height
        ratio = settings.aspect_ratio
        if height == 0 or ratio == 'Individual':
            width, height = self.canvas.get_width_height(physical=True)
            alignment = 2 if settings.video_format == 'MP4' else 1
            return width // alignment * alignment, height // alignment * alignment
        if ratio == '16:9':
            widths = (854, 1280, 1920, 2560, 3840, 7680)
            return widths[settings._video_choices['video_height'].index(height) - 1], height
        if ratio == '4:3':
            return height * 4 // 3, height
        return height, height


# --------------------------------------------------------------------------------------------------
    def refresh_recording_form(self) -> None:
        """
        Refresh resolved output dimensions and active recording locks in the live editor.
        """

        # 1 Skip absent or axes-only forms
        dialog = getattr(self.canvas, '_mlpro_settings_dialog', None)
        if dialog is None:
            return
        scroll = dialog.findChild(QtWidgets.QScrollArea)
        form = scroll.widget() if scroll is not None else None
        if form is None or form.findChild(QtWidgets.QComboBox, 'video_height') is None:
            return


        # 2 Reconcile the available recording resolutions
        settings = self.figure._mlpro_settings
        if settings is None:
            return
        ratio = form.findChild(QtWidgets.QComboBox, 'aspect_ratio')
        resolution = form.findChild(QtWidgets.QComboBox, 'video_height')
        with QtCore.QSignalBlocker(ratio), QtCore.QSignalBlocker(resolution):
            ratio.setCurrentIndex(ratio.findData(settings.aspect_ratio))
            if resolution.property('aspect_ratio') != settings.aspect_ratio:
                resolution.setProperty('aspect_ratio', settings.aspect_ratio)
                resolution.clear()
                resolution.addItem('Individual', 0)
                if settings.aspect_ratio != 'Individual':
                    names = ('480p', 'HD', '1080p / Full HD', '1440p / QHD', '4K UHD', '8K UHD')
                    for height, name in zip(settings._video_choices['video_height'][1:], names):
                        if settings.aspect_ratio != '16:9':
                            name = f'{height}p'
                        width, height = self._frame_size(p_height=height)
                        resolution.addItem(f'{width} × {height} ({name})', height)
            resolution.setCurrentIndex(max(0, resolution.findData(settings.video_height)))


        # 3 Update dimensions and format-specific controls
        width, height = self._frame_size()
        form.findChild(QtWidgets.QLineEdit, 'video_capture_size').setText(f'{width} × {height} px')
        visible = settings.video_format == 'MP4'
        form.findChild(QtWidgets.QComboBox, 'video_crf').setVisible(visible)
        form.findChild(QtWidgets.QLabel, 'video_crf_label').setVisible(visible)


# --------------------------------------------------------------------------------------------------
    def _update_record_action(self, p_active: bool = False) -> None:
        """
        Set the action icon, label and checked state.

        Parameters
        ----------
        p_active : bool
            Whether a writer is active.
        """

        # 1 Draw a red recording dot or stop square on the native toolbar action.
        icon = QtGui.QPixmap(20, 20)
        icon.fill(QtCore.Qt.GlobalColor.transparent)
        painter = QtGui.QPainter(icon)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(QtGui.QColor('#c62828'))
        if p_active:
            painter.drawRect(4, 4, 12, 12)
        else:
            painter.drawEllipse(3, 3, 14, 14)
        painter.end()
        self.record_action.setIcon(QtGui.QIcon(icon))
        self.record_action.setChecked(p_active)
        self.record_action.setText('Stop' if p_active else 'Record')
        self.record_action.setToolTip(
            'Stop and save the recording' if p_active else 'Record this figure to a video file'
        )


# --------------------------------------------------------------------------------------------------
    def toggle_recording(self) -> None:
        """
        Start recording after file selection, or finish the active recording.
        """

        # 1 Finish an existing recording before starting another
        if self.writer is not None:
            self.figure._mlpro_host._draw_pending_plot(p_service_events=False)
            self.stop()
            return


        # 2 Select the recording output file
        self._update_record_action()
        settings = self.figure._mlpro_settings
        if not settings.video_enabled:
            return
        extension = settings.video_format.lower()
        selected, _ = QtWidgets.QFileDialog.getSaveFileName(
            self.window, 'Record figure', '', f'{settings.video_format} (*.{extension})'
        )
        if not selected:
            return
        target = Path(selected)
        if target.suffix.lower() != f'.{extension}':
            target = target.with_name(f'{target.name}.{extension}')


        # 3 Preflight the writer and stage the output
        from matplotlib.animation import FFMpegWriter, PillowWriter

        temporary = None
        try:
            width, height = self._frame_size()
            if min(width, height) <= 0:
                raise ValueError('The canvas is too small at the selected recording DPI.')
            if extension == 'mp4':
                if not FFMpegWriter.isAvailable():
                    raise RuntimeError('FFmpeg is unavailable.')
                encoder = run(
                    [FFMpegWriter.bin_path(), '-hide_banner', '-h', 'encoder=libx264'],
                    stdout=PIPE, stderr=STDOUT, text=True, timeout=5, check=True,
                )
                if 'Encoder libx264 ' not in encoder.stdout:
                    raise RuntimeError('FFmpeg has no libx264 H.264 encoder.')
                writer = FFMpegWriter(
                    fps=settings.video_fps, codec='h264', bitrate=-1,
                    extra_args=['-c:v', 'libx264', '-crf', str(settings.video_crf),
                                '-preset', 'slow', '-pix_fmt', 'yuv420p'],
                )
            else:
                if not PillowWriter.isAvailable():
                    raise RuntimeError('Pillow is unavailable.')
                writer = PillowWriter(fps=settings.video_fps)
            with NamedTemporaryFile(dir=target.parent, suffix=target.suffix, delete=False) as file:
                temporary = Path(file.name)
            dpi = height / self.figure.get_figheight()
            if extension == 'mp4':
                # The native writer converts aligned pixels to inches and truncates on return.
                dpi = max(1, round(dpi))
                while width / dpi * dpi < width or height / dpi * dpi < height:
                    dpi += 1
            self._export_geometry = ((width + 0.125) / dpi, (height + 0.125) / dpi)
            def setup_writer():
                writer.setup(fig=self.figure, outfile=temporary, dpi=dpi)
                if writer.frame_size != (width, height):
                    try:
                        writer.finish()
                    finally:
                        raise ValueError('The writer could not use the selected output dimensions.')

            self._export(p_operation=setup_writer)
        except Exception as error:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
            self._show_recording_error(p_error=error)
            return


        # 4 Freeze geometry and recording choices
        self.writer = writer
        self._temporary = temporary
        self._target = target
        self._captured = 0
        self._window_limits = self.window.minimumSize(), self.window.maximumSize()
        self._canvas_limits = self.canvas.minimumSize(), self.canvas.maximumSize()
        self.canvas.setFixedSize(self.canvas.size())
        self.window.setFixedSize(self.window.size())
        self._sync_settings_lock()
        self._update_record_action(p_active=True)
        self.refresh_recording_form()


# --------------------------------------------------------------------------------------------------
    def _export(self, p_operation: Callable) -> None:
        """
        Run the native writer operation on the same figure without resizing its Qt canvas.

        Parameters
        ----------
        p_operation : Callable
            Native setup or frame submission operation.
        """

        # 1 Import the non-window rendering backend
        from matplotlib import rc_context
        from matplotlib.backends.backend_agg import FigureCanvasAgg


        # 2 Preserve the live figure and switch to the export canvas
        figure = self.figure
        original_size = figure.get_size_inches()
        was_stale = figure.stale
        self._capturing = True
        FigureCanvasAgg(figure)
        try:
            figure.set_size_inches(*self._export_geometry, forward=False)
            with rc_context({'savefig.bbox': None}):
                p_operation()
        finally:
            figure.set_size_inches(*original_size, forward=False)
            figure.set_canvas(self.canvas)
            figure.stale = was_stale
            self._capturing = False


# --------------------------------------------------------------------------------------------------
    def complete_refresh(self) -> None:
        """
        Count and optionally capture one completed on-screen refresh.
        """

        # 1 Ignore writer and export rendering
        if self._capturing or self.canvas.is_saving():
            return


        # 2 Count the refresh and capture a frame when recording
        self.frames += 1
        if self.writer is not None and self._refresh_active:
            try:
                self._export(p_operation=self.writer.grab_frame)
                self._captured += 1
            except Exception as error:
                self.stop(p_error=error)


        # 3 Update the rolling frame rate
        if self._refresh_active:
            completed = monotonic()
            if self._refresh_time is not None:
                self._refresh_intervals.append(completed - self._refresh_time)
                duration = sum(self._refresh_intervals)
                if duration > 0:
                    self._refresh_fps = len(self._refresh_intervals) / duration
            self._refresh_time = completed


        # 4 Publish the metrics when visible
        if self.figure._mlpro_settings.show_statusbar:
            self.update_status()


# --------------------------------------------------------------------------------------------------
    def set_refresh_active(self, p_active: bool) -> None:
        """
        Freeze sampling while paused and start a fresh measurement window on resume.

        Parameters
        ----------
        p_active : bool
            Whether the workflow is currently admitting work.
        """

        # 1 Reset the sampling window when refresh activity changes
        if p_active != self._refresh_active:
            self._refresh_active = p_active
            self._refresh_time = None
            self._refresh_intervals.clear()


        # 2 Synchronize the settings lock with playback
        if p_active != self._settings_locked_by_play:
            self._settings_locked_by_play = p_active
            self._sync_settings_lock()


# --------------------------------------------------------------------------------------------------
    def _sync_settings_lock(self) -> None:
        """Keep settings unavailable during stream processing or recording."""

        enabled = not self._settings_locked_by_play and self.writer is None
        self.settings_button.setEnabled(enabled)
        dialog = getattr(self.canvas, '_mlpro_settings_dialog', None)
        if dialog is not None:
            dialog.setEnabled(enabled)


# --------------------------------------------------------------------------------------------------
    def stop(self, p_error: Exception | None = None) -> None:
        """
        Finish a recording and restore normal geometry even on writer failure.

        Parameters
        ----------
        p_error : Exception or None
            Failure from frame capture, if any.
        """

        # 1 Detach the writer and restore the live geometry
        writer = self.writer
        if writer is None:
            return
        self.writer = None
        self._sync_settings_lock()
        self.canvas.setMinimumSize(self._canvas_limits[0])
        self.canvas.setMaximumSize(self._canvas_limits[1])
        self.window.setMinimumSize(self._window_limits[0])
        self.window.setMaximumSize(self._window_limits[1])
        self._update_record_action()
        self.refresh_recording_form()


        # 2 Finalize and publish complete recordings only
        try:
            writer.finish()
            if p_error is None and self._captured:
                self._temporary.replace(self._target)
        except Exception as error:
            if self._captured and p_error is None:
                p_error = error
        finally:
            self._temporary.unlink(missing_ok=True)
        if p_error is not None:
            self._show_recording_error(p_error=p_error)


# --------------------------------------------------------------------------------------------------
    def _show_recording_error(self, p_error: Exception) -> None:
        """
        Show a writer or file error without stopping stream processing.

        Parameters
        ----------
        p_error : Exception
            Recording failure.
        """

        # 1 Use a non-blocking native notification.
        message = QtWidgets.QMessageBox(self.window)
        message.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
        message.setIcon(QtWidgets.QMessageBox.Icon.Warning)
        message.setWindowTitle('Video recording')
        message.setText(str(p_error))
        message.open()


# --------------------------------------------------------------------------------------------------
    def _close_window(self, p_event) -> None:
        """
        Finalize any pending frame before the native canvas closes.

        Parameters
        ----------
        p_event : CloseEvent
            Native Matplotlib close event.
        """

        # 1 Finalize pending recording without reentering the GUI loop
        host = getattr(self.figure, '_mlpro_host', None)
        if host is not None and self.writer is not None:
            host._draw_pending_plot(p_service_events=False)
            self.stop()


        # 2 End the associated stream session
        controls = getattr(self.figure, '_mlpro_stream_controls', None)
        if controls is not None and host is not None:
            host.end()


# --------------------------------------------------------------------------------------------------
    def close(self) -> None:
        """
        Release this figure's session when its final plot binding is removed.
        """

        # 1 Finish recording and detach all session-specific callbacks and controls.
        self.stop()
        self.canvas.mpl_disconnect(self._close_id)
        self.canvas.mpl_disconnect(self._resize_id)
        self.window.setStatusBar(None)
        self.record_action.deleteLater()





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
        Native MLPro toolbar to extend.
    """

# --------------------------------------------------------------------------------------------------
    def __init__(self, p_toolbar: QtWidgets.QToolBar) -> None:
        # 1 Initialize the event loop and native icon factory
        self._loop = QtCore.QEventLoop()
        self.exhausted = False
        self.running = False
        style = p_toolbar.style()
        icon = style.StandardPixmap
        def palette_icon(p_shape):
            pixmap = style.standardIcon(p_shape).pixmap(24, 24)
            with QtGui.QPainter(pixmap) as painter:
                painter.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_SourceIn)
                painter.fillRect(pixmap.rect(), p_toolbar.palette().buttonText().color())
            return QtGui.QIcon(pixmap)


        # 2 Create and insert the native media actions
        record = next(action for action in p_toolbar.actions()
                      if action.objectName() == 'mlpro-record-action')
        self.toggle = QtGui.QAction(palette_icon(icon.SP_MediaPlay), 'Play', p_toolbar)
        self._play_icon = self.toggle.icon()
        self._pause_icon = palette_icon(icon.SP_MediaPause)
        self.toggle.setObjectName('mlpro-play-pause')
        self.step = QtGui.QAction(palette_icon(icon.SP_MediaSkipForward), 'Step Forward', p_toolbar)
        self.step.setObjectName('mlpro-step-forward')
        self.step.setToolTip('Step Forward by the selected number of packets')
        self.end = QtGui.QAction(palette_icon(icon.SP_MediaStop), 'End', p_toolbar)
        separators = []
        for action in (self.toggle, self.step, self.end):
            p_toolbar.insertAction(record, action)
            separators.append(p_toolbar.insertSeparator(record))
        self.separators = tuple(separators)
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

        # 1 Keep End available during natural exhaustion inspection.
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

        # 1 Keep the original processing stack suspended.
        self._loop.exec()


# --------------------------------------------------------------------------------------------------
    def wake(self) -> None:
        """
        Return control to the suspended workflow caller.
        """

        # 1 Quit the active wait after the caller has changed its state.
        self._loop.quit()
