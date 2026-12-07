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
# -- 2026-12-07  0.4.0     BA       Add Qt workflow controls and a live plot settings editor
# --------------------------------------------------------------------------------------------------

"""
Ver. 0.4.0 (2026-12-07)

This module provides an integration for Matplotlib backend 'qtagg'.

"""

# Python imports
from collections.abc import Callable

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
# --------------------------------------------------------------------------------------------------
class PlotBackendqtagg(PlotBackend):
    """
    Integrates the Matplotlib backend 'qtagg' into MLPro.
    """

    C_NAME = 'qtagg'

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
        window = p_figure.canvas.manager.window
        window.setWindowFlag(QtCore.Qt.WindowType.WindowStaysOnTopHint, p_enabled)
        window.show()

# --------------------------------------------------------------------------------------------------
    def add_stream_controls(
        self,
        p_figure: Figure,
        p_settings,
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
        p_play, p_pause, p_step, p_end : callable
            Callbacks that change execution at workflow packet boundaries.

        Returns
        -------
        _StreamControls or None
            Event-loop handle, or None when the toolbar is unavailable.
        """

        # 1. Leave toolbar-free figures independent of the interactive gate.
        toolbar = p_figure.canvas.toolbar
        if not isinstance(toolbar, QtWidgets.QToolBar) or not toolbar.isVisible():
            return None

        controls = _StreamControls()
        p_figure._mlpro_stream_controls = controls
        toolbar.addSeparator()
        for label, callback in (('Play', p_play), ('Pause', p_pause), ('Step Forward', p_step)):
            toolbar.addAction(label).triggered.connect(callback)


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
        selector.activated.connect(
            lambda _index: p_settings._set_option(
                p_name='step_size', p_value=int(selector.currentText())
            )
        )
        selector.lineEdit().editingFinished.connect(
            lambda: p_settings._set_option(p_name='step_size', p_value=int(selector.currentText()))
        )
        controls.selector = selector
        controls.settings = p_settings
        toolbar.addWidget(selector)
        toolbar.addAction('End').triggered.connect(p_end)
        return controls

# --------------------------------------------------------------------------------------------------
    def add_settings_menu(self, p_figure: Figure, p_plots: dict) -> None:
        """
        Offer live settings for each distinct configuration bound to the canvas.

        Parameters
        ----------
        p_figure : Figure
            Figure receiving the context menu.
        p_plots : dict
            Live mapping of attached plots.
        """

        # 1. Resolve the appropriate plot when the menu is opened.
        canvas = p_figure.canvas

        def open_menu(p_position):
            menu = QtWidgets.QMenu(canvas)
            owners = {}
            for plot in p_plots:
                owners.setdefault(plot.get_plot_settings(), plot)
            for settings, plot in owners.items():
                label = 'Plot settings'
                if len(owners) > 1:
                    label += f' · {settings.axes.get_title() or type(plot).__name__}'
                action = menu.addAction(label)
                action.triggered.connect(
                    lambda _checked=False, p_plot=plot: self._show_settings(p_plot=p_plot)
                )
            if owners:
                menu.exec(canvas.mapToGlobal(p_position))

        canvas.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
        canvas.customContextMenuRequested.connect(open_menu)

# --------------------------------------------------------------------------------------------------
    def _show_settings(self, p_plot) -> None:
        """
        Open a modeless editor for the assigned plot configuration.

        Parameters
        ----------
        p_plot : Plottable
            Plot whose settings are edited.
        """

        # 1. Keep editors modeless so the native navigation remains available.
        figure = p_plot._figure
        settings = p_plot.get_plot_settings()
        dialog = QtWidgets.QDialog(figure.canvas.manager.window)
        dialog.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.setWindowTitle('Plot settings')
        layout = QtWidgets.QFormLayout(dialog)
        status = QtWidgets.QLabel(dialog)
        controls = getattr(figure, '_mlpro_stream_controls', None)

        def apply(p_name, p_value):
            try:
                p_plot._edit_plot_option(p_name=p_name, p_value=p_value)
            except ParamError as exception:
                status.setText(str(exception))
            else:
                status.clear()
                if p_name == 'step_size':
                    controls.selector.setCurrentText(str(settings.step_size))

        def checkbox(p_name, p_label):
            field = QtWidgets.QCheckBox(dialog)
            field.setChecked(getattr(settings, p_name))
            field.toggled.connect(lambda p_checked: apply(p_name, p_checked))
            field.setObjectName(p_name)
            layout.addRow(p_label, field)

        def numeric(p_name, p_label, p_parse):
            field = QtWidgets.QLineEdit(dialog)
            value = getattr(settings, p_name)
            if value is not None:
                field.setText(
                    ', '.join(map(str, value)) if isinstance(value, tuple) else str(value)
                )

            def accept():
                try:
                    value = p_parse(field.text().strip())
                except ValueError:
                    status.setText(f'Invalid value for {p_label}')
                else:
                    apply(p_name, value)

            field.editingFinished.connect(accept)
            field.setObjectName(p_name)
            layout.addRow(p_label, field)

        def choice(p_name, p_label, p_pairs):
            field = QtWidgets.QComboBox(dialog)
            for text, value in p_pairs:
                field.addItem(text, value)
            field.setCurrentIndex(field.findData(getattr(settings, p_name)))
            field.currentIndexChanged.connect(lambda _index: apply(p_name, field.currentData()))
            field.setObjectName(p_name)
            layout.addRow(p_label, field)


        # 2. Expose settings according to their figure, axes and workflow ownership.
        checkbox('dark_mode', 'Dark mode')
        checkbox('grid', 'Grid')
        if figure._mlpro_settings is settings:
            numeric('max_fps', 'Maximum FPS (0 = unlimited)', float)
            checkbox('force_fg', 'Keep window on top')
        numeric('step_rate', 'Draw every N updates', int)

        axes = settings.axes
        if settings.view == settings.C_VIEW_ND:
            numeric('plot_horizon', 'Visible history (0 = all)', int)
        if axes.name == '3d' and figure._mlpro_axes[axes].get_plot_settings() is settings:
            choice(
                'view_3d_projection',
                'Projection',
                [('Perspective', 'persp'), ('Orthographic', 'ortho')],
            )
            numeric('view_3d_focal_length', 'Perspective focal length', float)
            numeric(
                'view_3d_box_aspect',
                'Box aspect (x, y, z)',
                lambda p_text: tuple(map(float, p_text.split(','))) if p_text else None,
            )
            if any(hasattr(artist, 'set_depthshade') for artist in axes.collections):
                choice(
                    'view_3d_depthshade',
                    'Depth shading',
                    [('Native', None), ('On', True), ('Off', False)],
                )
            checkbox('view_3d_auto_rotate', 'Auto-rotate')
            for name in ('azim', 'elev', 'roll'):
                numeric(f'view_3d_auto_rotate_{name}', f'{name.title()} increment (°)', float)

        if controls is not None and controls.settings is settings:
            numeric('step_size', 'Step size', int)
            if not controls.exhausted:
                checkbox('wait_at_end', 'Wait at natural exhaustion')

        layout.addRow(status)
        dialog.show()

# --------------------------------------------------------------------------------------------------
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
    Run a local Qt event loop while the synchronous caller waits.
    """

# --------------------------------------------------------------------------------------------------
    def __init__(self) -> None:
        # 1. Reuse Qt's event loop for admission and final inspection.
        self._loop = QtCore.QEventLoop()
        self.exhausted = False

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
