# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : mlpro.bf.plot
# -- Module  : basics.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2021-10-06  1.0.0     DA       Creation and transfer of classes DataPlotting, Plottable from
# --                                mlpro.bf.various
# -- 2021-10-25  1.0.1     SY       Improve get_plots() functionality, enable episodic plots
# -- 2021-12-10  1.0.2     SY       Add errors and exceptions, if p_printing is None.
# --                                Clean code assurance.
# -- 2022-10-24  2.0.0     DA       New class PlotSettings and extensions on class Plottable
# -- 2022-10-28  2.0.1     DA       Corrections of class documentations
# -- 2022-10-29  2.0.2     DA       Refactoring of class Plottable
# -- 2022-10-31  2.1.0     DA       Class Plottable: fixes and improvements
# -- 2022-11-07  2.2.0     DA       Class Plottable: new method get_visualization()
# -- 2022-11-09  2.2.1     DA       Classes Plottable, PlotSettings: correction
# -- 2022-11-17  2.3.0     DA       Classes Plottable, PlotSettings: extensions, corrections
# -- 2022-11-18  2.3.1     DA       Classes Plottable, PlotSettings: improvements try/except
# -- 2022-12-20  2.4.0     DA       New method Plottable.set_plot_settings()
# -- 2022-12-28  2.5.0     DA       - Corrections in method Plottable.init_plot()
# --                                - Reduction to one active plot view per task
# -- 2022-12-29  2.6.0     DA       Refactoring of plot settings
# -- 2023-01-01  2.7.0     DA       Class Plottable: introduction of update step rate
# -- 2023-01-04  2.8.0     DA       Class PlotSettings: new parameters p_horizon, p_force_fg
# -- 2023-02-02  2.8.1     MRD    Disable Tkinter backend for macos
# --                                - https://bugs.python.org/issue46573
# -- 2023-02-17  2.8.2     SY       Add p_window_type in DataPlotting
# -- 2023-02-23  2.9.0     DA       Class PlotSettings: new parameter p_view_autoselect
# -- 2023-04-10  2.9.1     MRD      Turn on Tkinter backend for macos
# -- 2023-05-01  2.9.2     DA       Turn off Tkinter backend for macos due to workflow problems
# -- 2023-12-28  2.10.0    DA       Method Plottable._init_plot_3d(): init 3D view perspective
# -- 2024-02-23  2.11.0    DA       Class Plottable: new methods
# --                                - _remove_plot_2d(), _remove_plot_3d(), _remove_plot_nd()
# --                                - __del__()
# -- 2024-02-24  2.11.1    DA       Class Plottable:
# --                                - new methods remove_plot(), _remove_plot()
# --                                - new methods refresh_plot(), _refresh_plot()
# -- 2024-05-21  2.12.0    DA       Class PlotSettings:
# --                                - parameter horizon replaced by plot_horizon with new default
# --                                  value 500
# --                                - new parameter data_horizon with default value 1000
# -- 2024-05-22  2.13.0    DA       New method PlotSettings.copy()
# -- 2024-06-04  2.13.1    DA/SK    Turned on TKAgg for Mac
# -- 2024-06-07  2.13.2    SY       Introducing new data plotting type of Episodic Sum
# -- 2024-06-24  2.14.0    DA       New auto-managed attribute Plottable._plot_first_time : bool
# -- 2024-06-25  2.15.0    DA       Class Plottable:
# --                                - removed method set_plot_detail_level()
# --                                - added methods assign_plot_detail_level(),
# --                                  get_plot_detail_level() and related property plot_detail_level
# --                                - added new constant attribute C_PLOT_DETAIL_LEVEL
# -- 2024-06-26  2.16.0    DA       - Refactoring, corrections, adjustments
# --                                - New property Plottable.color
# --                                - Class PlotSettings: removed parameter p_plot_depth
# -- 2024-07-08  2.16.1    SY       Add MinVal for undefined range in DataPlotting
# -- 2024-10-30  2.17.0    DA       - Class PlotSettings: new methods register(), unregister(),
# --                                  is_last_registered()
# --                                - Class Plottable: extensions on init_plot(), update_plot()
# --                                - Refactoring: removed par p_force from Plottable.refresh()
# -- 2024-11-10  2.18.0    DA       Bugfix in method Plottable.force_fg()
# -- 2024-12-10  3.0.0     DA     - Created new module basics.py for classes PlotSettings,
# --                                - Plottable
# --                                - Class Plottable: memory function for plot window geometries
# -- 2024-12-12  3.1.0     DA       Method Plottable._init_figure(): optimization
# -- 2024-12-29  3.2.0     DA       Import of all plot packages moved to class Plottable
# -- 2025-04-13  3.2.1     DA       Improved Qt support in method Plottable._import_plot_packages
# -- 2025-06-09  3.3.0     DA       Reduction of the number of plot refreshs
# --                                - Class PlotSettings: new attribute _refresh_required
# --                                - Class Plottable:
# --                                  - New return parameter for methods _update_plot_*()
# --                                  - Using PlotSettings._refresh_required for plot refresh on
# --                                    demand
# -- 2025-06-15  3.4.0     DA       Class PlotSettings: improved methods register(),unregister(),
# --                                is_last_registered()#
# -- 2025-09-26  3.4.1     DA       Bugfix in method Plottable._init_plot_3d(): auto scale removed
# -- 2025-10-07  3.5.0     DA       Class Plottable: code tuning
# -- 2025-10-22  3.5.1     DA       Bugfix in class Plottable
# -- 2025-10-23  3.5.2     DA       Bugfix in Plottable._init_plot_2d(): disabled auto scale
# -- 2025-10-24  3.6.0     DA       Class PlotSettings: new method create_legend(), rebuild_legend()
# -- 2026-12-07  3.7.0     DA       Add figure refresh ceilings, local themes and native camera
# --                                - settings
# -- 2026-12-08  3.8.0     DA       Persist plot settings and reconcile live bindings
# --                                - Measure draw starts and flush pending figures at exhaustion
# -- 2026-12-09  3.9.0     DA       Refactoring class Plottable
# --                                - Bind Qt recording preferences and refresh accounting
# --                                - Persist output height and migrate old recording preferences
# --                                - inactive visualization redirects all api methods to _disabled()
# --                                - checks for active visualization removed from numerous methods
# --                                - Persist canvas, plane, depth and marker settings
# -- 2026-12-10  3.10.0    DA       Persist fixed framing and count logical Qt plot updates
# --------------------------------------------------------------------------------------------------

"""
Ver. 3.10.0 (2026-12-10)

This module provides various classes related to data plotting.

"""

# Python imports
import atexit
import os
import sys
from math import isfinite
from numbers import Integral, Real
from operator import mod
from pathlib import Path
from time import monotonic
from functools import partial

# MLPro imports
from mlpro.bf.various import KWArgs
from mlpro.bf.exceptions import ImplementationError, ParamError
from mlpro.bf.plot.backends import *
from mlpro.bf.data import ConfigFile


# Public API
__all__ = ['Figure', 'PlotSettings', 'Plottable']


# Pseudo definitions until the final plot classes are imported
class Figure:
    pass





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class Axes:
    pass


g_plot_packages_imported = None
g_event_loop_started = False





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class PlotSettings(KWArgs):
    """
    Class to specify the context of a subplot.

    Parameters
    ----------
    p_view : str
        ID of the view (see constants C_VIEW_*)
    p_axes : Axes
        Optional Matplotlib Axes object as destination for plot outputs. Default is None.
    p_pos_x : int
        Optional x position of a subplot within a Matplotlib figure. Default = 1.
    p_pos_y : int
        Optional y position of a subplot within a Matplotlib figure. Default = 1.
    p_size_x : int
        Relative size factor in x direction. Default = 1.
    p_size_y : int
        Relative size factor in y direction. Default = 1.
    p_step_rate : int
        Optional step rate. Decides after how many calls of the update_plot() method the custom
        methods _update_plot() carries out an output. Default = 1.
    p_plot_horizon : int
        Optional plot horizon for ND plot. A value > 0 limits the number of data entities shown
        in the plot. Default = 500.
    p_data_horizon : int
        Optional data horizon for ND plot. A value > 0 limits the number of data entities buffered
        internally for plotting. Default = 1000.
    p_detail_level : int
        Optional plot detail level. Default = 0.
    p_force_fg : bool
        Optional boolean flag. If True, the releated window is kept in foreground. Default = True.
    p_id : int
        Optional unique id of the subplot within the figure. Default = 1.
    p_view_autoselect : bool
        If True, the final view is automatically selected during runtime. Default = True.
    p_kwargs : dict
        Further optional named parameters.

    Attributes
    ----------
    detail_level : int
        Current plot detail level.
    p_max_fps : float, optional
        Automatic draws per figure per second, measured between draw starts. Zero disables the
        ceiling. Default is 25.
    p_max_instances_per_sec : float, optional
        Maximum input instances per second in a visualized synchronous workflow. Zero disables
        pacing. Default is zero.
    p_show_legend : bool, optional
        Display the axes legend. Default is True.
    p_dark_mode : bool, optional
        Use local dark colors when True. Default is False.
    p_show_axes : bool, optional
        Display coordinate axes, tick marks and labels. Default is True.
    p_show_grids : bool, optional
        Display grids independently of the axes. Default is True.
    p_3d_auto_rotate_azim, p_3d_auto_rotate_elev, p_3d_auto_rotate_roll : float, optional
        Native camera increments in degrees per automatic draw. All default to zero.
    p_3d_init_azim, p_3d_init_elev, p_3d_init_roll : float, optional
        Initial camera angles in degrees. Defaults are -60, 30 and 0, respectively.
    p_3d_auto_rotate : bool, optional
        Apply configured camera increments. Default is True.
    p_3d_projection : {'persp', 'ortho'}, optional
        Native perspective or orthographic projection. Default is 'persp'.
    p_3d_focal_length : float, optional
        Positive perspective focal length. Default is 0.3.
    p_3d_box_aspect : tuple of float or None, optional
        Three positive box proportions. None uses the native aspect.
    p_3d_depthshade : bool or None, optional
        Override for supported native artists. None preserves their individual settings.
    p_background_image, p_foreground_image : str or Path or None, optional
        Local figure layer paths. None disables the respective layer.
    p_show_background, p_show_foreground : bool, optional
        Show configured canvas layers. Both default to False. File selection is independent.
    p_background_alpha, p_foreground_alpha : float, optional
        Layer opacity from zero to one. Defaults are 1.0 and 0.8, respectively.
    p_background_fit : {'cover', 'contain', 'stretch', 'original'}, optional
        Centered canvas fit. Defaults to 'cover'.
    p_background_interpolation : {'nearest', 'bilinear'}, optional
        Image resampling method. Defaults to 'bilinear'.
    p_foreground_size, p_foreground_margin : float, optional
        Fractions of the canvas width. Defaults are 0.15 and 0.02, respectively.
    p_foreground_position : str, optional
        Top, middle or bottom combined with left, center or right. Defaults to 'bottom-right'.
    p_3d_image_planes : sequence of dict or None, optional
        Six ordered plane settings. None initializes six disabled slots. Resolution is
        1 to 1000 cells on the longest raster edge, and defaults to 100.
    p_3d_depthshade_minalpha : float or None, optional
        Native opacity floor from zero to one where the artist's baseline can be restored.
    p_temporal_fading : bool, optional
        Fade retained 2D and 3D stream observations by visible age. Defaults to False.
    p_fading_min_alpha : float, optional
        Opacity multiplier for the oldest observation. Defaults to 0.1.
    p_fading_curve : {'linear', 'exponential'}, optional
        Normalized age weighting. Defaults to 'exponential'.
    p_marker_shape : str or None, optional
        Native named marker. None uses the data plot's semantic marker.
    p_marker_size, p_marker_edge_width : float or None, optional
        Marker size and edge width in points. None uses the native style.
    p_marker_alpha : float or None, optional
        Marker opacity from zero to one. None uses the native style.
    p_marker_edge_color, p_marker_fill_color : color or None, optional
        Native edge and fill colors. None uses the semantic color.
    p_show_statusbar : bool, optional
        Show instances, plot updates, refreshes, rolling FPS and refresh ratio in Qt. Default True.
    p_video_format, p_video_aspect_ratio : str, optional
        Native recording format and canvas aspect ratio. Defaults are 'MP4' and '16:9'.
    p_video_height, p_video_fps, p_video_crf : int, optional
        Recording height in pixels, nominal playback rate and MP4 compression quality.
        Defaults are 1080 pixels high, 25 frames per second and CRF 18.
    p_show_controls, p_start_paused, p_wait_at_end : bool, optional
        Show eligible stream controls, start paused, and wait at exhaustion. All default to True.
    p_step_size : int, optional
        Number of complete packets per Step request. Default is one.
    """

    C_VIEW_2D = '2D'
    C_VIEW_3D = '3D'
    C_VIEW_ND = 'ND'

    C_VALID_VIEWS = [C_VIEW_2D, C_VIEW_3D, C_VIEW_ND]

    _plane_resolution_bounds = (1, 1000)
    _plane_defaults = {
        'enabled': False, 'image': None, 'orientation': 'xy', 'position': 0.0,
        'alpha': 1.0, 'fit': 'stretch', 'resolution': 100,
    }
    _image_fits = ('cover', 'contain', 'stretch', 'original')
    _foreground_positions = tuple(
        f'{vertical}-{horizontal}'
        for vertical in ('top', 'middle', 'bottom')
        for horizontal in ('left', 'center', 'right')
    )

    _style_choices = {
        'background_fit': _image_fits,
        'background_interpolation': ('nearest', 'bilinear'),
        'foreground_position': _foreground_positions,
        'orientation': ('xy', 'xz', 'yz'),
        'fit': ('stretch', 'contain'),
        'fading_curve': ('linear', 'exponential'),
    }
    _optional_styles = (
        'view_3d_depthshade_minalpha', 'marker_shape', 'marker_size', 'marker_alpha',
        'marker_edge_color', 'marker_edge_width', 'marker_fill_color',
    )
    _style_options = (
        'background_image',
        'show_background',
        'background_alpha',
        'background_fit',
        'background_interpolation',
        'foreground_image',
        'show_foreground',
        'foreground_alpha',
        'foreground_size',
        'foreground_position',
        'foreground_margin',
        'view_3d_depthshade_minalpha',
        'temporal_fading',
        'fading_min_alpha',
        'fading_curve',
        'marker_shape',
        'marker_size',
        'marker_alpha',
        'marker_edge_color',
        'marker_edge_width',
        'marker_fill_color',
    )

    _video_choices = {
        'video_format': ('MP4', 'GIF'),
        'video_aspect_ratio': ('4:3', '16:9', '1:1'),
        'video_height': (480, 720, 1080, 1440, 2160, 4320),
        'video_fps': (15, 25, 30, 60),
        'video_crf': (12, 18, 23, 28),
    }

    _editable_options = (
        *_style_options,
        *_video_choices,
        'show_statusbar',
        'view_3d_image_planes',
        'dark_mode',
        'show_axes',
        'show_grids',
        'show_legend',
        'max_instances_per_sec',
        'force_fg',
        'max_fps',
        'step_rate',
        'plot_horizon',
        'view_3d_projection',
        'view_3d_focal_length',
        'view_3d_box_aspect',
        'view_3d_depthshade',
        'view_3d_auto_rotate',
        'view_3d_auto_rotate_azim',
        'view_3d_auto_rotate_elev',
        'view_3d_auto_rotate_roll',
        'step_size',
        'wait_at_end',
    )

# --------------------------------------------------------------------------------------------------
    def __init__(
        self,
        p_view: str,
        p_axes: Axes = None,
        p_pos_x: int = 1,
        p_pos_y: int = 1,
        p_size_x: int = 1,
        p_size_y: int = 1,
        p_step_rate: int = 1,
        p_plot_horizon: int = 500,
        p_data_horizon: int = 1000,
        p_detail_level: int = 0,
        p_force_fg: bool = True,
        p_id: int = 1,
        p_view_autoselect: bool = True,
        p_max_fps: float = 25.0,
        p_dark_mode: bool = False,
        p_show_axes: bool = True,
        p_show_grids: bool = True,
        p_3d_auto_rotate_azim: float = 0.0,
        p_3d_auto_rotate_elev: float = 0.0,
        p_3d_auto_rotate_roll: float = 0.0,
        p_3d_init_azim: float = -60.0,
        p_3d_init_elev: float = 30.0,
        p_3d_init_roll: float = 0.0,
        p_3d_auto_rotate: bool = True,
        p_3d_projection: str = 'persp',
        p_3d_focal_length: float = 0.3,
        p_3d_box_aspect: tuple[float, float, float] | None = None,
        p_3d_depthshade: bool | None = None,
        p_show_controls: bool = True,
        p_start_paused: bool = True,
        p_step_size: int = 1,
        p_wait_at_end: bool = True,
        p_max_instances_per_sec: float = 0.0,
        p_show_legend: bool = True,
        p_background_image: str | Path | None = None,
        p_show_background: bool = False,
        p_background_alpha: float = 1.0,
        p_background_fit: str = 'cover',
        p_background_interpolation: str = 'bilinear',
        p_foreground_image: str | Path | None = None,
        p_show_foreground: bool = False,
        p_foreground_alpha: float = 0.8,
        p_foreground_size: float = 0.15,
        p_foreground_position: str = 'bottom-right',
        p_foreground_margin: float = 0.02,
        p_3d_image_planes: list[dict] | None = None,
        p_3d_depthshade_minalpha: float | None = None,
        p_temporal_fading: bool = False,
        p_fading_min_alpha: float = 0.1,
        p_fading_curve: str = 'exponential',
        p_marker_shape: str | None = None,
        p_marker_size: float | None = None,
        p_marker_alpha: float | None = None,
        p_marker_edge_color: object = None,
        p_marker_edge_width: float | None = None,
        p_marker_fill_color: object = None,
        p_show_statusbar: bool = True,
        p_video_format: str = 'MP4',
        p_video_aspect_ratio: str = '16:9',
        p_video_height: int = 1080,
        p_video_fps: int = 25,
        p_video_crf: int = 18,
        **p_kwargs,
    ):

        if p_view not in self.C_VALID_VIEWS:
            raise ParamError('p_view must be one of the PlotSettings views: 2D, 3D or ND.')

        super().__init__(**p_kwargs)

        self.view = p_view
        self.axes = p_axes
        self.pos_x = p_pos_x
        self.pos_y = p_pos_y
        self.size_x = p_size_x
        self.size_y = p_size_y
        self.detail_level = p_detail_level
        self.id = p_id
        self.view_autoselect = p_view_autoselect

        # Validate settings through the same rules used by the live editor.
        for name, value in (
            ('show_statusbar', p_show_statusbar),
            ('video_format', p_video_format),
            ('video_aspect_ratio', p_video_aspect_ratio),
            ('video_height', p_video_height),
            ('video_fps', p_video_fps),
            ('video_crf', p_video_crf),
            ('step_rate', p_step_rate),
            ('force_fg', p_force_fg),
            ('max_fps', p_max_fps),
            ('max_instances_per_sec', p_max_instances_per_sec),
            ('show_legend', p_show_legend),
            ('dark_mode', p_dark_mode),
            ('show_axes', p_show_axes),
            ('show_grids', p_show_grids),
            ('view_3d_auto_rotate_azim', p_3d_auto_rotate_azim),
            ('view_3d_auto_rotate_elev', p_3d_auto_rotate_elev),
            ('view_3d_auto_rotate_roll', p_3d_auto_rotate_roll),
            ('view_3d_init_azim', p_3d_init_azim),
            ('view_3d_init_elev', p_3d_init_elev),
            ('view_3d_init_roll', p_3d_init_roll),
            ('view_3d_auto_rotate', p_3d_auto_rotate),
            ('view_3d_projection', p_3d_projection),
            ('view_3d_focal_length', p_3d_focal_length),
            ('view_3d_box_aspect', p_3d_box_aspect),
            ('view_3d_depthshade', p_3d_depthshade),
            ('show_controls', p_show_controls),
            ('start_paused', p_start_paused),
            ('step_size', p_step_size),
            ('wait_at_end', p_wait_at_end),
            ('background_image', p_background_image),
            ('show_background', p_show_background),
            ('background_alpha', p_background_alpha),
            ('background_fit', p_background_fit),
            ('background_interpolation', p_background_interpolation),
            ('foreground_image', p_foreground_image),
            ('show_foreground', p_show_foreground),
            ('foreground_alpha', p_foreground_alpha),
            ('foreground_size', p_foreground_size),
            ('foreground_position', p_foreground_position),
            ('foreground_margin', p_foreground_margin),
            ('view_3d_image_planes', p_3d_image_planes),
            ('view_3d_depthshade_minalpha', p_3d_depthshade_minalpha),
            ('temporal_fading', p_temporal_fading),
            ('fading_min_alpha', p_fading_min_alpha),
            ('fading_curve', p_fading_curve),
            ('marker_shape', p_marker_shape),
            ('marker_size', p_marker_size),
            ('marker_alpha', p_marker_alpha),
            ('marker_edge_color', p_marker_edge_color),
            ('marker_edge_width', p_marker_edge_width),
            ('marker_fill_color', p_marker_fill_color),
        ):
            self._set_option(p_name=name, p_value=value)
        if not isinstance(p_plot_horizon, Integral) or isinstance(p_plot_horizon, bool):
            raise ParamError('Plot horizon must be an integer')
        self._registered_obj = {}
        self._last_registered = None
        self._plot_step_counter = 0
        self._refresh_required: bool = False
        self._legend_title = None
        self._legend_kwargs = None
        self._plot_config = None

        if (p_plot_horizon > 0) and (p_data_horizon > 0):
            self.plot_horizon = min(p_plot_horizon, p_data_horizon)
            self.data_horizon = max(p_plot_horizon, p_data_horizon)
        else:
            self.plot_horizon = p_plot_horizon
            self.data_horizon = p_data_horizon


# --------------------------------------------------------------------------------------------------
    def _set_option(self, p_name: str, p_value: object) -> None:
        """
        Validate and set a plotting or interaction option.

        Parameters
        ----------
        p_name : str
            Name of the assigned setting.
        p_value : object
            Proposed value for the setting.

        Raises
        ------
        ParamError
            If the proposed value is invalid.
        """

        # 1. Apply the same value constraints at construction and during live editing.
        if p_name == 'view_3d_image_planes':
            p_value = self._normalize_planes(p_value=p_value)
        elif p_name in self._style_options:
            p_value = self._normalize_style(p_name=p_name, p_value=p_value)
        else:
            p_value = self._normalize_existing_option(p_name=p_name, p_value=p_value)
        setattr(self, p_name, p_value)


# --------------------------------------------------------------------------------------------------
    def _normalize_existing_option(self, p_name: str, p_value: object) -> object:
        """
        Validate a pre-existing plot option.
        """

        # 1. Normalize the supported types and ranges.
        if p_name in self._video_choices:
            if (
                p_value not in self._video_choices[p_name]
                or type(p_value) is not type(self._video_choices[p_name][0])
            ):
                raise ParamError(f'Invalid value for {p_name}: {p_value!r}')
            return p_value

        match p_name:
            case 'step_rate' | 'step_size' | 'plot_horizon':
                valid = isinstance(p_value, Integral) and not isinstance(p_value, bool)
                valid = valid and (p_name == 'plot_horizon' or p_value > 0)
                if valid:
                    p_value = int(p_value)
            case 'view_3d_projection':
                valid = p_value in ('persp', 'ortho')
            case 'view_3d_box_aspect':
                valid = p_value is None or (
                    isinstance(p_value, (list, tuple))
                    and len(p_value) == 3
                    and all(
                        self._is_finite_number(p_value=value) and value > 0 for value in p_value
                    )
                )
                if valid and p_value is not None:
                    p_value = tuple(float(value) for value in p_value)
            case 'view_3d_depthshade':
                valid = p_value is None or isinstance(p_value, bool)
            case (
                'dark_mode'
                | 'show_axes'
                | 'show_grids'
                | 'show_legend'
                | 'show_statusbar'
                | 'force_fg'
                | 'view_3d_auto_rotate'
                | 'show_controls'
                | ('start_paused' | 'wait_at_end')
            ):
                valid = isinstance(p_value, bool)
            case _:
                valid = self._is_finite_number(p_value=p_value)
                if valid and p_name in ('max_fps', 'max_instances_per_sec'):
                    valid = p_value >= 0
                elif valid and p_name == 'view_3d_focal_length':
                    valid = p_value > 0
                if valid:
                    p_value = float(p_value)

        if not valid:
            raise ParamError(f'Invalid value for {p_name}: {p_value!r}')

        return p_value


# --------------------------------------------------------------------------------------------------
    def _normalize_style(self, p_name: str, p_value: object) -> object:
        """
        Normalize one visual option or plane field before changing its binding.
        """

        # 1. Resolve optional native specifications and local file references.
        if p_value is None and (p_name in self._optional_styles or p_name.endswith('image')):
            return None
        if p_name.endswith('image'):
            if isinstance(p_value, (str, os.PathLike)):
                path = os.fspath(p_value)
                if isinstance(path, str) and path and '\x00' not in path and '://' not in path:
                    return path
        elif p_name in ('marker_edge_color', 'marker_fill_color'):
            from matplotlib.colors import to_rgba

            try:
                color = to_rgba(p_value)
                if all(isfinite(channel) for channel in color):
                    return color
            except (TypeError, ValueError):
                pass
        elif p_name == 'marker_shape':
            from matplotlib.markers import MarkerStyle

            if isinstance(p_value, str) and p_value in MarkerStyle.markers:
                if p_value not in ('', ' ', 'None', 'none'):
                    return p_value

        # 2. Check discrete choices and numeric boundaries.
        elif p_name in self._style_choices:
            if isinstance(p_value, str):
                value = p_value.lower() if p_name == 'orientation' else p_value
                if value in self._style_choices[p_name]:
                    return value
        elif p_name in ('enabled', 'show_background', 'show_foreground', 'temporal_fading'):
            if isinstance(p_value, bool):
                return p_value
        elif p_name == 'resolution':
            if isinstance(p_value, Integral) and not isinstance(p_value, bool):
                lower, upper = self._plane_resolution_bounds
                if lower <= p_value <= upper:
                    return int(p_value)
        elif self._is_finite_number(p_value=p_value):
            if (
                p_name == 'position'
                or (p_name.endswith('alpha') and 0 <= p_value <= 1)
                or (p_name == 'foreground_size' and 0 < p_value <= 1)
                or (p_name == 'foreground_margin' and 0 <= p_value < 0.5)
                or (p_name == 'marker_size' and p_value > 0)
                or (p_name == 'marker_edge_width' and p_value >= 0)
            ):
                return float(p_value)
        raise ParamError(f'Invalid value for {p_name}: {p_value!r}')


# --------------------------------------------------------------------------------------------------
    def _normalize_planes(self, p_value: object, p_restore: bool = False) -> list[dict]:
        """
        Validate independent plane records and recover saved fields individually.
        """

        # 1. Build new records before replacing the current settings.
        if p_value is None and not p_restore:
            return [self._plane_defaults.copy() for _ in range(6)]
        if not isinstance(p_value, (list, tuple)) or (len(p_value) != 6 and not p_restore):
            raise ParamError('Expected six image plane records')
        baseline = self.view_3d_image_planes if p_restore else [self._plane_defaults] * 6
        planes = [plane.copy() for plane in baseline]
        for plane, record in zip(planes, p_value):
            if not isinstance(record, dict):
                if p_restore:
                    continue
                raise ParamError('Expected an image plane record')
            for name, value in record.items():
                try:
                    if name not in self._plane_defaults:
                        raise ParamError(f'Unknown plane field: {name}')
                    plane[name] = self._normalize_style(p_name=name, p_value=value)
                except ParamError:
                    if not p_restore:
                        raise
        return planes


# --------------------------------------------------------------------------------------------------
    def _restore_options(self, p_config: ConfigFile, p_key: str) -> None:
        """
        Load each editable field once for this settings object.

        Parameters
        ----------
        p_config : ConfigFile
            Existing plot geometry configuration file.
        p_key : str
            Existing window configuration key.
        """

        # 1. Bind persistence to the first settings owner for the life of this object.
        if self._plot_config is not None:
            return

        self._plot_config = p_config, p_key
        try:
            saved = p_config.get(p_key=p_key).get('plot_settings', {})
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return

        # 2. Invalid or missing fields leave construction and inherited values intact.
        if not isinstance(saved, dict):
            return

        if 'video_dpi' in saved and 'video_height' not in saved:
            self.video_height = 1080

        for name in self._editable_options:
            if name in saved:
                try:
                    if name == 'view_3d_image_planes':
                        self.view_3d_image_planes = self._normalize_planes(
                            p_value=saved[name], p_restore=True
                        )
                    else:
                        value = saved[name]
                        if name == 'video_aspect_ratio' and value == 'Free':
                            value = '16:9'
                        self._set_option(p_name=name, p_value=value)
                except (ParamError, OverflowError):
                    continue


# --------------------------------------------------------------------------------------------------
    def _save_option(self, p_name: str) -> None:
        """
        Save one validated edit in the existing geometry JSON.

        Parameters
        ----------
        p_name : str
            Name of the edited field.
        """

        # 1. Preserve all unrelated geometry and settings records.
        if self._plot_config is None or p_name not in self._editable_options:
            return

        config, key = self._plot_config
        try:
            window = config.get(p_key=key)
        except (OSError, ValueError, KeyError, TypeError):
            window = {}

        if not isinstance(window, dict):
            window = {}
        record = window.get('plot_settings')
        if not isinstance(record, dict):
            record = window['plot_settings'] = {}
        record[p_name] = getattr(self, p_name)
        config.set(p_key=key, p_values=window)


# --------------------------------------------------------------------------------------------------
    @staticmethod
    def _is_finite_number(p_value: object) -> bool:
        """
        Check that a setting is a finite real number.

        Parameters
        ----------
        p_value : object
            Candidate setting value.

        Returns
        -------
        bool
            Whether the value is numeric and finite.
        """

        # 1. Reject booleans despite their integer inheritance.
        return isinstance(p_value, Real) and not isinstance(p_value, bool) and isfinite(p_value)


# --------------------------------------------------------------------------------------------------
    def register(self, p_plot_obj: type):
        """
        Registers the specified plotting object. Internally used in class Plottable.

        Parameters
        ----------
        p_plot_obj : type
            Plotting object to be registered
        """

        self._registered_obj.pop(p_plot_obj, None)
        self._registered_obj[p_plot_obj] = None
        self._last_registered = p_plot_obj


# --------------------------------------------------------------------------------------------------
    def unregister(self, p_plot_obj: type):
        """
        Unregisters the specified plotting object. Internally used in class Plottable.

        Parameters
        ----------
        p_plot_obj : type
            Plotting object to be registered
        """

        self._registered_obj.pop(p_plot_obj, None)

        if self._last_registered == p_plot_obj:
            self._last_registered = next(reversed(self._registered_obj), None)


# --------------------------------------------------------------------------------------------------
    def is_last_registered(self, p_plot_obj: type) -> bool:
        """
        Checks whether the specified plot object was the last one registered. Internally used in
        class Plottable.

        Parameters
        ----------
        p_plot_obj : type
            Plotting object to be registered

        Returns
        -------
        bool
            True, if the specified plotting object was the last one registering. False otherwise.
        """

        try:
            return p_plot_obj == self._last_registered
        except:
            return False


# --------------------------------------------------------------------------------------------------
    def create_legend(self, p_title, **p_kwargs):
        """
        Creates a legend in the plot with the specified title.

        Parameters
        ----------
        p_title : str
            Title of the legend.
        **p_kwargs
            Further named parameters for MatPlotLib legend() method.
        """

        if self.axes is not None:
            legend = self.axes.legend(title=p_title, **p_kwargs)
            legend.set_visible(self.show_legend)
            self._legend_title = p_title
            self._legend_kwargs = p_kwargs.copy()


# --------------------------------------------------------------------------------------------------
    def rebuild_legend(self):
        """
        Rebuilds the legend in the plot.
        """

        if self._legend_title is None:
            return

        legend = self.axes.get_legend()
        if legend is None:
            return

        legend.remove()  # alte Legende löschen

        handles, labels = self.axes.get_legend_handles_labels()
        if handles:
            legend = self.axes.legend(
                title=self._legend_title, handles=handles, labels=labels, **self._legend_kwargs
            )
            legend.set_visible(self.show_legend)


# --------------------------------------------------------------------------------------------------
    def copy(self):
        """
        Creates a copy of ifself. The values of following attributes are NOT taken over:
        self._registered_obj, self.plot_step_counter.
        """

        return self.__class__(
            p_view=self.view,
            p_axes=self.axes,
            p_pos_x=self.pos_x,
            p_pos_y=self.pos_y,
            p_size_x=self.size_x,
            p_size_y=self.size_y,
            p_step_rate=self.step_rate,
            p_plot_horizon=self.plot_horizon,
            p_data_horizon=self.data_horizon,
            p_detail_level=self.detail_level,
            p_force_fg=self.force_fg,
            p_id=self.id,
            p_view_autoselect=self.view_autoselect,
            p_max_fps=self.max_fps,
            p_max_instances_per_sec=self.max_instances_per_sec,
            p_show_legend=self.show_legend,
            p_show_statusbar=self.show_statusbar,
            p_video_format=self.video_format,
            p_video_aspect_ratio=self.video_aspect_ratio,
            p_video_height=self.video_height,
            p_video_fps=self.video_fps,
            p_video_crf=self.video_crf,
            p_dark_mode=self.dark_mode,
            p_show_axes=self.show_axes,
            p_show_grids=self.show_grids,
            p_3d_auto_rotate_azim=self.view_3d_auto_rotate_azim,
            p_3d_auto_rotate_elev=self.view_3d_auto_rotate_elev,
            p_3d_auto_rotate_roll=self.view_3d_auto_rotate_roll,
            p_3d_init_azim=self.view_3d_init_azim,
            p_3d_init_elev=self.view_3d_init_elev,
            p_3d_init_roll=self.view_3d_init_roll,
            p_3d_auto_rotate=self.view_3d_auto_rotate,
            p_3d_projection=self.view_3d_projection,
            p_3d_focal_length=self.view_3d_focal_length,
            p_3d_box_aspect=self.view_3d_box_aspect,
            p_3d_depthshade=self.view_3d_depthshade,
            p_show_controls=self.show_controls,
            p_start_paused=self.start_paused,
            p_step_size=self.step_size,
            p_wait_at_end=self.wait_at_end,
            p_background_image=self.background_image,
            p_show_background=self.show_background,
            p_background_alpha=self.background_alpha,
            p_background_fit=self.background_fit,
            p_background_interpolation=self.background_interpolation,
            p_foreground_image=self.foreground_image,
            p_show_foreground=self.show_foreground,
            p_foreground_alpha=self.foreground_alpha,
            p_foreground_size=self.foreground_size,
            p_foreground_position=self.foreground_position,
            p_foreground_margin=self.foreground_margin,
            p_3d_image_planes=self.view_3d_image_planes,
            p_3d_depthshade_minalpha=self.view_3d_depthshade_minalpha,
            p_temporal_fading=self.temporal_fading,
            p_fading_min_alpha=self.fading_min_alpha,
            p_fading_curve=self.fading_curve,
            p_marker_shape=self.marker_shape,
            p_marker_size=self.marker_size,
            p_marker_alpha=self.marker_alpha,
            p_marker_edge_color=self.marker_edge_color,
            p_marker_edge_width=self.marker_edge_width,
            p_marker_fill_color=self.marker_fill_color,
            **self.kwargs,
        )





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class Plottable:
    """
    Provide synchronous 2D, 3D and multidimensional visualization.

    The Qt figure host owns recording preferences and status metrics. A recording captures
    completed plot refreshes of every binding on its figure through the native movie writer.

    Parameters
    ----------
    p_visualize : bool
        Boolean switch for visualisation. Default = False.

    Attributes
    ----------
    C_PLOT_ACTIVE : bool
        Custom attribute to turn on or off the plot functionality. Must be turned on explicitely.
    C_PLOT_STANDALONE : bool = True
        Custom attribute to be set to True, if the plot needs a separate subplot or False if the
        plot can be added to an existing subplot.
    C_PLOT_VALID_VIEWS : list = [PlotSettings]
        Custom list of views that are supported/implemented (see class PlotSettings)
    C_PLOT_DEFAULT_VIEW : str = ''
        Custom attribute for the default view. See class PlotSettings for more details.
    C_PLOT_DETAIL_LEVEL : int = 0
        Custom attribute for the assigned detail level. See method assign_plot_detail_level() for
        more details.
    color : str
        Plot color. See also: https://matplotlib.org/stable/gallery/color/named_colors.html
    plot_detail_level : int
        Own plot detail level.
    """

    C_PLOT_ACTIVE: bool = False
    C_PLOT_STANDALONE: bool = True
    C_PLOT_VALID_VIEWS: list = []
    C_PLOT_DEFAULT_VIEW: str = PlotSettings.C_VIEW_ND
    C_PLOT_DETAIL_LEVEL: int = 0
    C_PLOT_CONFIG_PATH: str = 'mlpro-plot-settings'

# --------------------------------------------------------------------------------------------------
    def __init__(self, p_visualize: bool = False):

        # 1 Check visualization prerequisites
        self._visualize = p_visualize and self.C_PLOT_ACTIVE

        if self._visualize: 
            # 1.1 Import plot packages on demand
            self._visualize = self._import_plot_packages()

        if not self._visualize:
            # 1.2 Visualization finally disabled
            for name, method in vars(Plottable).items():
                if not name.startswith('_') and callable(method):
                    setattr(self, name, partial(self._disabled, p_zz_return = None))

            return


        # 2 Initialize further attributes
        self._plot_settings: PlotSettings = None
        self.plot_detail_level = self.C_PLOT_DETAIL_LEVEL
        self._plot_initialized: bool = False
        self._plot_first_time: bool = True
        self._plot_own_figure: bool = False
        self._plot_color = None
        self._figure: Figure = None
        self._plot_window = None


        # 3 Initialize MLPro's backend object
        backend = matplotlib.get_backend()

        try:
            self._plot_backend: PlotBackend = globals()['PlotBackend' + backend]()
        except KeyError:
            raise NotImplementedError(
                'Matplotlib backend "'
                + backend
                + '" is not yet supported by MLPro. Please contact the team on GitHub.'
            )


        # 4 Initialize related configuration file
        self._cfg_file = ConfigFile(
            p_fname=str(Path.home())
            + os.sep
            + self.C_PLOT_CONFIG_PATH
            + os.sep
            + Path(sys.argv[0]).stem
            + '.json'
        )
        self._cfg_key = None
        self._bound_plot = None


# --------------------------------------------------------------------------------------------------
    def _import_plot_packages(self) -> bool:

        global g_plot_packages_imported

        if g_plot_packages_imported is not None:
            return g_plot_packages_imported

        try:
            global matplotlib, tkinter, Figure, Axes, plt
            import matplotlib

            if matplotlib.get_backend(auto_select=False) == 'TkAgg':
                import tkinter
            else:
                try:
                    from matplotlib.backends.qt_compat import QtCore

                    try:
                        matplotlib.use('qtagg')
                    except:
                        matplotlib.use('QtAgg')
                except:
                    import tkinter

                    matplotlib.use('TkAgg')
                    print('Plot backend "Tk" activated.')

            from matplotlib.figure import Figure
            from matplotlib.axes import Axes
            import matplotlib.pyplot as plt

            g_plot_packages_imported = True

        except:
            print('Plotting disabled. To enable it, please install matplotlib and Qt or Tk.')
            g_plot_packages_imported = False

        return g_plot_packages_imported


# --------------------------------------------------------------------------------------------------
    def get_plot_settings(self) -> PlotSettings:
        return self._plot_settings


# --------------------------------------------------------------------------------------------------
    def set_plot_settings(self, p_plot_settings: PlotSettings):
        """
        Sets plot settings in advance (before initialization of plot).

        Parameters
        ----------
        p_plot_settings : PlotSettings
            New PlotSettings to be set. If None, the default view is plotted (see attribute
            C_PLOT_DEFAULT_VIEW).
        """

        try:
            if self._plot_initialized:
                return
        except:
            pass

        if p_plot_settings is not None:
            self._plot_settings = p_plot_settings
        elif self._plot_settings is None:
            try:
                self._plot_settings = PlotSettings(p_view=self.C_PLOT_DEFAULT_VIEW)
            except ParamError:
                # Plot functionality turned on but not implemented
                raise ImplementationError('Please check attribute C_PLOT_DEFAULT_VIEW')

        self._plot_step_counter = 0


# --------------------------------------------------------------------------------------------------
    def _disabled(self, p_zz_return, *p_args, **p_kwargs): 
        """
        Dummy method. Inactive visualization causes final redirection of all public api methods
        here. See constructor for further details.
        """

        return p_zz_return


# --------------------------------------------------------------------------------------------------
    def init_plot(
        self,
        p_figure: Figure = None,
        p_plot_settings: PlotSettings = None,
        p_window_title: str = None,
    ):
        """
        Initializes the plot functionalities of the class.

        Parameters
        ----------
        p_figure : Matplotlib.figure.Figure, optional
            Optional MatPlotLib host figure, where the plot shall be embedded. The default is None.
        p_plot_settings : PlotSettings
            Optional plot settings. If None, the default view is plotted (see attribute
            C_PLOT_DEFAULT_VIEW).

        """

        # 1 Initialization already called?
        try:
            if (p_plot_settings.detail_level > 0) and (
                p_plot_settings.detail_level < self.plot_detail_level
            ):
                return
        except:
            self.plot_detail_level = self.C_PLOT_DETAIL_LEVEL

        # Check the actual previous binding before accepting figure or axes reassignment.
        if getattr(self, '_plot_initialized', False):
            settings = p_plot_settings or self._plot_settings
            if (
                (p_figure is None or p_figure is self._figure)
                and settings is self._plot_settings
                and self._bound_plot[1] is settings.axes
            ):
                return

            previous_figure = self._figure
            own_figure = self._plot_own_figure
            if settings is not self._plot_settings and settings.axes is self._bound_plot[1]:
                # The replacement explicitly adopts the existing axes.
                previous_figure._mlpro_created_axes.discard(settings.axes)
            Plottable.remove_plot(self, p_refresh=False)
            if p_figure is None or p_figure is previous_figure:
                p_figure = previous_figure
                self._plot_own_figure = own_figure

        plt.ioff()

        # 2 Prepare internal data structures

        # 2.1 Dictionary with methods for initialization and update of a plot per view
        self._plot_methods = {
            PlotSettings.C_VIEW_2D: (
                self._init_plot_2d,
                self._update_plot_2d,
                self._remove_plot_2d,
            ),
            PlotSettings.C_VIEW_3D: (
                self._init_plot_3d,
                self._update_plot_3d,
                self._remove_plot_3d,
            ),
            PlotSettings.C_VIEW_ND: (
                self._init_plot_nd,
                self._update_plot_nd,
                self._remove_plot_nd,
            ),
        }

        # 2.2 Plot settings per view
        self.set_plot_settings(p_plot_settings=p_plot_settings)

        if p_figure is None and self._plot_settings.axes is not None:
            p_figure = self._plot_settings.axes.figure

        if p_figure is None:
            self._init_figure(p_window_title=p_window_title)
            self._plot_own_figure = True
        else:
            self._figure = p_figure
            if self._plot_own_figure:
                self._plot_window = p_figure.canvas.manager.window
                if p_window_title is not None:
                    self._plot_backend.figure_set_title(p_figure=p_figure, p_title=p_window_title)

        # 3 Call of all initialization methods of the required views
        view = self._plot_settings.view
        try:
            plot_method = self._plot_methods[view][0]
        except KeyError:
            raise ParamError('Parameter p_plot_settings: wrong view "' + str(view) + '"')

        existing_axes = set(self._figure.axes)
        plot_method(p_figure=self._figure, p_settings=self._plot_settings)

        if self._plot_settings.axes is None:
            raise ImplementationError(
                'Please set attribute "axes" in your custom _init_plot_' + view + ' method'
            )

        # 4 Bind ownership and apply appearance before the initial draw.
        self._bind_plot_settings(p_created_axes=self._plot_settings.axes not in existing_axes)

        # 5 In standalone mode: refresh figure
        if self._plot_own_figure:
            self._draw_figure(p_figure=self._figure)
            self._service_plot_events()

        # 6 Marker to ensure that initialization runs only once
        self._plot_initialized = True
        self._plot_first_time = True


# --------------------------------------------------------------------------------------------------
    def get_visualization(self) -> bool:
        return self._visualize


# --------------------------------------------------------------------------------------------------
    def set_plot_step_rate(self, p_step_rate: int):
        if p_step_rate > 0:
            self._plot_settings.step_rate = p_step_rate


# --------------------------------------------------------------------------------------------------
    def get_plot_color(self):
        return self._plot_color


# --------------------------------------------------------------------------------------------------
    def set_plot_color(self, p_color: str):
        self._plot_color = p_color


# --------------------------------------------------------------------------------------------------
    def get_plot_detail_level(self) -> int:
        try:
            return self._plot_detail_level
        except:
            self.assign_plot_detail_level(p_detail_level=self.C_PLOT_DETAIL_LEVEL)
            return self._plot_detail_level


# --------------------------------------------------------------------------------------------------
    def assign_plot_detail_level(self, p_detail_level: int):
        """
        Assigns an own plot detail level. Plots are carried out only, if the specified detail level
        is less or equal to self._plot_settings.detail_level or self._plot_settings.detail_level =
        0.

        Parameters
        ----------
        p_detail_level : int
            Integer detail level >=0 to be assigned.
        """

        self._plot_detail_level = max(0, p_detail_level)


# --------------------------------------------------------------------------------------------------
    def _init_figure(self, p_window_title: str = None):
        """
        Method to initialize a suitable standalone Matplotlib figure.
        """

        # 1 Start Matplotlib event-loop once
        global g_event_loop_started

        if not g_event_loop_started:
            plt.show(block=False)
            g_event_loop_started = True

        # 2 Create a new window with an embedded figure
        self._figure = plt.figure()
        self._plot_window = self._figure.canvas.manager.window

        # 3 Set optional window title
        if p_window_title is not None:
            self._plot_backend.figure_set_title(p_figure=self._figure, p_title=p_window_title)

        # 4 Create unique configuration key from actual window title
        if self._cfg_key is None:
            self._cfg_key = self._plot_backend.figure_get_title(p_figure=self._figure)

        # 5 Restore editable settings using the existing window key.
        if self._plot_backend.C_EDITABLE_SETTINGS:
            self._plot_settings._restore_options(p_config=self._cfg_file, p_key=self._cfg_key)

        # 6 Make window visible
        plt.pause(0.1)

        # 7 Recover size and position of the window
        self._recover_window_geometry()

        # 8 Bring window on top
        self.force_fg()


# --------------------------------------------------------------------------------------------------
    def _store_window_geometry(self) -> None:
        """
        Store the geometry of the active window if it has a managed geometry record.
        """

        # 1. The figure callback survives a host change without retaining the former host.
        callback = getattr(self._figure, '_mlpro_geometry_callback', None)
        if callback is not None:
            callback()


# --------------------------------------------------------------------------------------------------
    def _recover_window_geometry(self):

        # 1 Get window geometry from local file
        try:
            geometry = self._cfg_file.get(p_key=self._cfg_key)
        except:
            return

        # 2 Set geometry
        if not isinstance(geometry, dict):
            return
        if not all(name in geometry for name in ('xpos', 'ypos', 'width', 'height', 'state')):
            return
        self._plot_backend.figure_set_geometry(p_figure=self._figure, p_geometry=geometry)


# --------------------------------------------------------------------------------------------------
    def force_fg(self):
        """
        Internal use.
        """

        if (not self._plot_settings.force_fg) or (self._figure is None): return
        self._plot_backend.figure_force_foreground(p_figure=self._figure)


# --------------------------------------------------------------------------------------------------
    def refresh_plot(self):
        """
        Refreshes the plot.
        """

        # 1. Maintain the existing step-rate counter.
        self._plot_settings._plot_step_counter = mod(
            self._plot_settings._plot_step_counter + 1, self._plot_settings.step_rate
        )

        # 2. Check demand and the ceiling for this figure before changing its camera.
        settings = self._plot_settings
        figure = self._figure
        if settings._plot_step_counter != 0 or not settings._refresh_required:
            if self._plot_backend.on_gui_thread():
                self._service_plot_events()
            return

        ceiling = figure._mlpro_settings.max_fps
        if ceiling and figure._mlpro_last_draw is not None:
            if monotonic() < figure._mlpro_last_draw + 1 / ceiling:
                self._service_plot_events()
                return

        # 3. Advance each axes once and render in the established draw/flush order.
        for axes, owner in figure._mlpro_axes.items():
            axes_settings = owner.get_plot_settings()
            if (
                axes_settings.view_3d_depthshade is not None
                or axes_settings.view_3d_depthshade_minalpha is not None
            ):
                owner._apply_depthshade(
                    p_axes=axes, p_value=axes_settings.view_3d_depthshade,
                    p_floor=axes_settings.view_3d_depthshade_minalpha,
                )

            if axes.name == '3d' and axes_settings.view_3d_auto_rotate:
                azim = axes_settings.view_3d_auto_rotate_azim
                elev = axes_settings.view_3d_auto_rotate_elev
                roll = axes_settings.view_3d_auto_rotate_roll
                if azim or elev or roll:
                    axes.view_init(
                        azim=axes.azim + azim, elev=axes.elev + elev, roll=axes.roll + roll
                    )

        self._refresh_plot()
        for plot in figure._mlpro_plots:
            plot.get_plot_settings()._refresh_required = False
        settings._refresh_required = False


# --------------------------------------------------------------------------------------------------
    def _refresh_plot(self):
        """
        Custom method to refresh the plot. Default implementation assumes standard use of
        Matplotlib.
        """

        # 1. Respect hidden legends, including those created directly by custom plot methods.
        for axes, owner in self._figure._mlpro_axes.items():
            if not owner.get_plot_settings().show_legend:
                legend = axes.get_legend()
                if legend is not None and legend.get_visible():
                    legend.set_visible(False)

        # 2. Record the start of the automatic draw before rendering and servicing events.
        self._figure._mlpro_last_draw = monotonic()
        self._draw_figure(p_figure=self._figure)
        self._service_plot_events()


# --------------------------------------------------------------------------------------------------
    def _draw_pending_plot(self, p_service_events: bool = True) -> None:
        """
        Draw pending changes on this figure without advancing automatic refresh state.

        Parameters
        ----------
        p_service_events : bool, optional
            Service Qt callbacks after rendering. Disable while closing the window.
        """

        # 1. A live figure can have pending updates from any of its bindings.
        if getattr(self, '_bound_plot', None) is None:
            return

        figure = self._figure
        if not any(settings._refresh_required for settings, _ in figure._mlpro_plots.values()):
            return


        # 2. Clear the rendered state before servicing GUI callbacks.
        for axes, owner in figure._mlpro_axes.items():
            if not owner.get_plot_settings().show_legend:
                legend = axes.get_legend()
                if legend is not None:
                    legend.set_visible(False)
        self._draw_figure(p_figure=figure)
        for settings, _ in figure._mlpro_plots.values():
            settings._refresh_required = False
        if p_service_events:
            self._service_plot_events()


# --------------------------------------------------------------------------------------------------
    @staticmethod
    def _draw_figure(p_figure: Figure) -> None:
        """
        Render a requested on-screen refresh and account for it once.

        Parameters
        ----------
        p_figure : Figure
            Figure to render on its existing canvas.
        """

        # 1. Capture only after the native draw has completed.
        p_figure.canvas.draw()
        session = getattr(p_figure, '_mlpro_qt_session', None)
        if session is not None:
            session.complete_refresh()


# --------------------------------------------------------------------------------------------------
    def _service_plot_events(self) -> None:
        """
        Service events and record that the figure was serviced at this packet boundary.
        """

        # 1. Mark service before native callbacks can admit another packet.
        figure = self._figure
        figure._mlpro_event_services += 1
        figure.canvas.flush_events()


# --------------------------------------------------------------------------------------------------
    def _bind_plot_settings(self, p_created_axes: bool = False) -> None:
        """
        Bind figure-wide and axes-wide settings and enable available editing.

        Parameters
        ----------
        p_created_axes : bool, optional
            Whether this initialization created the axes.
        """

        # 1. Establish the figure records and remember the actual axes and settings.
        figure = self._figure
        settings = self._plot_settings
        if not hasattr(figure, '_mlpro_plots'):
            figure._mlpro_settings = None
            figure._mlpro_last_draw = None
            figure._mlpro_event_services = 0
            figure._mlpro_axes = {}
            figure._mlpro_plots = {}
            figure._mlpro_created_axes = set()
            self._plot_backend.add_settings_menu(p_figure=figure, p_plots=figure._mlpro_plots)

        if p_created_axes:
            figure._mlpro_created_axes.add(settings.axes)
        self._bound_plot = settings, settings.axes
        figure._mlpro_plots[self] = self._bound_plot
        settings.register(p_plot_obj=self)

        # 2. Install a window-owned callback that can outlive an individual plot.
        if self._plot_own_figure and not hasattr(figure, '_mlpro_geometry_callback'):
            backend, config, key = self._plot_backend, self._cfg_file, self._cfg_key

            def store_geometry():
                try:
                    geometry = backend.figure_get_geometry(p_figure=figure)
                    try:
                        record = config.get(p_key=key)
                    except (OSError, ValueError, KeyError, TypeError):
                        record = {}
                    if not isinstance(record, dict):
                        record = {}
                    record.update(geometry)
                    config.set(p_key=key, p_values=record)
                except (AttributeError, RuntimeError, TypeError, ValueError):
                    pass

            figure._mlpro_geometry_callback = store_geometry
            backend.figure_atexit(p_figure=figure, p_fct=store_geometry)

        self._update_plot_owners(p_figure=figure)


# --------------------------------------------------------------------------------------------------
    def _update_plot_owners(self, p_figure: Figure) -> None:
        """
        Reconcile axes ownership and the live figure host after a binding change.

        Parameters
        ----------
        p_figure : Figure
            Figure whose live bindings determine ownership.
        """

        # 1. The first surviving binding owns each axes.
        old_owners = p_figure._mlpro_axes
        owners = {}
        bindings = p_figure._mlpro_plots
        for plot, (_, axes) in bindings.items():
            owners.setdefault(axes, plot)
        p_figure._mlpro_axes = owners

        # 2. Prefer the actual window host, falling back to the first external binding.
        host = next((plot for plot in bindings if plot._plot_own_figure), None)
        if host is None:
            host = next(iter(bindings), None)
        settings = bindings[host][0] if host is not None else None
        p_figure._mlpro_host = host
        if settings is not p_figure._mlpro_settings:
            p_figure._mlpro_settings = settings
            if settings is not None:
                session = getattr(p_figure, '_mlpro_qt_session', None)
                if session is not None:
                    session.apply_settings(p_resize=True)
                p_figure.set_facecolor('black' if settings.dark_mode else 'white')
                if self._plot_backend.C_EDITABLE_SETTINGS:
                    self._plot_backend.set_foreground(
                        p_figure=p_figure, p_enabled=settings.force_fg
                    )

        # 3. Apply appearance when ownership moves, leaving surviving artists in place.
        for axes, plot in owners.items():
            previous = old_owners.get(axes)
            if previous is not plot:
                plot._apply_axes_settings()
                if axes.name == '3d':
                    plot._sync_image_planes()
                if previous is not None:
                    for artist_plot, (_, bound_axes) in bindings.items():
                        if bound_axes is axes:
                            artist_plot._on_plot_option_changed(p_name='dark_mode')
        for axes in old_owners.keys() - owners.keys():
            if hasattr(axes, '_mlpro_image_planes'):
                from ._images import sync_planes

                sync_planes(p_axes=axes, p_settings=None)
        self._sync_canvas_images(p_figure=p_figure)
        refresh_targets = getattr(p_figure.canvas, '_mlpro_refresh_targets', None)
        if refresh_targets is not None:
            refresh_targets()


# --------------------------------------------------------------------------------------------------
    @staticmethod
    def _sync_canvas_images(p_figure: Figure, p_changed: str | None = None) -> None:
        """
        Reconcile optional images from the currently bound figure host.
        """

        # 1. Keep plotting dependencies lazy when no image is configured.
        settings = p_figure._mlpro_settings
        if hasattr(p_figure, '_mlpro_canvas_images') or (
            settings is not None and (settings.background_image or settings.foreground_image)
        ):
            from ._images import sync_canvas

            sync_canvas(p_figure=p_figure, p_settings=settings, p_changed=p_changed)


# --------------------------------------------------------------------------------------------------
    def _sync_image_planes(self, p_retry: bool = False) -> None:
        """
        Update the current axes owner's planes and track native limit changes.
        """

        # 1. Start limit tracking only when a plane has been enabled.
        settings = self._plot_settings
        axes = settings.axes
        if not hasattr(axes, '_mlpro_image_planes') and not any(
            plane['enabled'] for plane in settings.view_3d_image_planes
        ):
            return
        from ._images import sync_planes

        if not hasattr(axes, '_mlpro_image_planes'):
            figure = self._figure

            def update_planes(_axes):
                owner = figure._mlpro_axes.get(_axes)
                if owner is not None:
                    owner._sync_image_planes()

            for event in ('xlim_changed', 'ylim_changed', 'zlim_changed'):
                axes.callbacks.connect(event, update_planes)
        sync_planes(p_axes=axes, p_settings=settings, p_retry=p_retry)



# --------------------------------------------------------------------------------------------------
    @staticmethod
    def _set_axes_visibility(p_axes: Axes, p_visible: bool) -> None:
        """
        Toggle native decorations while retaining independent grid rendering.

        Parameters
        ----------
        p_axes : Axes
            Matplotlib axes to decorate.
        p_visible : bool
            Whether to restore the prior tick, label and spine settings.
        """

        # 1. Restore the exact decoration state recorded by the preceding hide operation.
        hidden = getattr(p_axes, '_mlpro_hidden_decorations', None)
        if p_visible:
            if hidden is None:
                return
            artists, ticks = hidden
            for artist, visible in artists:
                artist.set_visible(visible)
            for axis, options in ticks:
                if axis.axes.name == '3d':
                    axis.set_ticks_position(options[0])
                    axis.set_label_position(options[1])
                else:
                    for which, original in options.items():
                        axis.set_tick_params(which=which, **original)
            del p_axes._mlpro_hidden_decorations
            return

        if hidden is not None:
            return

        # 2. Keep axis objects active so both 2D and 3D grids still draw independently.
        artists, ticks = [], []
        if p_axes.name == '3d':
            for axis in (p_axes.xaxis, p_axes.yaxis, p_axes.zaxis):
                ticks.append((axis, (axis.get_ticks_position(), axis.get_label_position())))
                axis.set_ticks_position('none')
                axis.set_label_position('none')
        else:
            decorations = list(p_axes.spines.values())
            for axis, sides in (
                (p_axes.xaxis, ('bottom', 'top')),
                (p_axes.yaxis, ('left', 'right')),
            ):
                decorations.extend((axis.label, axis.get_offset_text()))
                names = (*sides, *(f'label{side}' for side in sides))
                original = {}
                for which in ('major', 'minor'):
                    entries = axis.get_tick_params(which=which)
                    original[which] = {name: entries[name] for name in names}
                    axis.set_tick_params(which=which, **dict.fromkeys(names, False))
                ticks.append((axis, original))
            for artist in decorations:
                artists.append((artist, artist.get_visible()))
                artist.set_visible(False)

        p_axes._mlpro_hidden_decorations = artists, ticks


# --------------------------------------------------------------------------------------------------
    def _apply_axes_settings(self, p_name: str | None = None) -> None:
        """
        Apply axes properties owned by the assigned settings.

        Parameters
        ----------
        p_name : str or None, optional
            Changed option, or None to apply the initial configuration.
        """

        # 1. Style system artists locally without changing the data palette.
        settings = self._plot_settings
        axes = settings.axes
        if p_name in (None, 'dark_mode'):
            text = '#e8eaed' if settings.dark_mode else '#222222'
            axes.set_facecolor('black' if settings.dark_mode else 'white')
            axes.tick_params(colors=text)
            axes.title.set_color(text)
            for axis in (axes.xaxis, axes.yaxis):
                axis.label.set_color(text)
            for spine in axes.spines.values():
                spine.set_edgecolor(text)
            legend = axes.get_legend()
            if legend is not None:
                legend.get_frame().set_facecolor(axes.get_facecolor())
                legend.get_title().set_color(text)
                for label in legend.get_texts():
                    label.set_color(text)
            if axes.name == '3d':
                axes.zaxis.label.set_color(text)
                for axis in (axes.xaxis, axes.yaxis, axes.zaxis):
                    axis.line.set_color(text)
                    axis.set_pane_color(
                        (0.0, 0.0, 0.0, 0.0) if settings.dark_mode else (0.95, 0.95, 0.95, 0.5)
                    )

        if p_name in (None, 'show_legend'):
            legend = axes.get_legend()
            if legend is not None:
                legend.set_visible(settings.show_legend)

        if p_name in (None, 'show_axes'):
            self._set_axes_visibility(p_axes=axes, p_visible=settings.show_axes)

        if p_name in (None, 'show_grids', 'dark_mode'):
            if axes.name == '3d':
                axes.grid(visible=settings.show_grids)
            else:
                axes.grid(
                    visible=settings.show_grids,
                    **(
                        {'color': '#505256' if settings.dark_mode else '#d3d3d3'}
                        if settings.show_grids
                        else {}
                    ),
                )

        # 2. Apply only the changed native 3D option to preserve interactive navigation.
        if axes.name == '3d':
            if p_name in (None, 'view_3d_projection', 'view_3d_focal_length'):
                focal_length = (
                    settings.view_3d_focal_length
                    if settings.view_3d_projection == 'persp'
                    else None
                )
                axes.set_proj_type(proj_type=settings.view_3d_projection, focal_length=focal_length)
            if p_name == 'view_3d_box_aspect' or (
                p_name is None and settings.view_3d_box_aspect is not None
            ):
                axes.set_box_aspect(aspect=settings.view_3d_box_aspect)
            if p_name in (None, 'view_3d_depthshade', 'view_3d_depthshade_minalpha'):
                self._apply_depthshade(
                    p_axes=axes, p_value=settings.view_3d_depthshade,
                    p_floor=settings.view_3d_depthshade_minalpha,
                )
            if p_name == 'view_3d_image_planes':
                self._sync_image_planes()



# --------------------------------------------------------------------------------------------------
    @staticmethod
    def _apply_depthshade(
        p_axes: Axes, p_value: bool | None, p_floor: float | None = None
    ) -> None:
        """
        Apply a depth-shading override to artists with native support.

        Parameters
        ----------
        p_axes : Axes
            Three-dimensional axes hosting the artists.
        p_value : bool or None
            Override or None to restore each artist's setting.
        p_floor : float or None, optional
            Minimum opacity for native scatter with a known baseline.
        """

        # 1. Keep the artist's original choice when the override is first applied.
        for artist in p_axes.collections:
            if not hasattr(artist, 'set_depthshade'):
                continue
            baseline = getattr(artist, '_mlpro_native_depth_floor', None)
            if baseline is not None:
                shading = False if p_value is None else p_value
                floor = p_floor if shading and p_floor is not None else baseline
                state = shading, floor
                if getattr(artist, '_mlpro_applied_depth', None) != state:
                    artist.set_depthshade(shading, depthshade_minalpha=floor)
                    artist._mlpro_applied_depth = state
            elif p_value is None:
                if hasattr(artist, '_mlpro_depthshade'):
                    artist.set_depthshade(artist._mlpro_depthshade)
                    del artist._mlpro_depthshade
            else:
                if not hasattr(artist, '_mlpro_depthshade'):
                    artist._mlpro_depthshade = artist.get_depthshade()
                if artist.get_depthshade() != p_value:
                    artist.set_depthshade(p_value)


# --------------------------------------------------------------------------------------------------
    def _edit_plot_option(self, p_name: str, p_value: object) -> None:
        """
        Apply a validated live option to every plot sharing the assigned settings.

        Parameters
        ----------
        p_name : str
            Name of the runtime-editable option.
        p_value : object
            Proposed new value.
        """

        # 1. Update the shared configuration before touching figures.
        settings = self._plot_settings
        figures = {plot._figure for plot in settings._registered_obj}
        if p_name in settings._video_choices:
            for figure in figures:
                session = getattr(figure, '_mlpro_qt_session', None)
                if session is not None and figure._mlpro_settings is settings:
                    if session.writer is not None:
                        raise ParamError('Stop recording before changing video settings.')
        previous_planes = settings.view_3d_image_planes
        settings._set_option(p_name=p_name, p_value=p_value)
        settings._save_option(p_name=p_name)
        if p_name in (
            'max_fps',
            'max_instances_per_sec',
            'step_rate',
            'step_size',
            'wait_at_end',
            'view_3d_auto_rotate',
            'view_3d_auto_rotate_azim',
            'view_3d_auto_rotate_elev',
            'view_3d_auto_rotate_roll',
        ):
            return

        # 2. Update the affected figure, axes and data artists on the GUI thread.
        for figure in figures:
            if p_name.startswith('view_3d_') and settings.axes.name != '3d':
                continue
            if p_name == 'plot_horizon' and settings.view != PlotSettings.C_VIEW_ND:
                continue
            if p_name.startswith(('marker_', 'fading_', 'temporal_')) and (
                settings.view == PlotSettings.C_VIEW_ND
            ):
                continue

            if figure._mlpro_settings is settings:
                session = getattr(figure, '_mlpro_qt_session', None)
                if session is not None and (p_name in settings._video_choices
                                            or p_name == 'show_statusbar'):
                    session.apply_settings(p_resize=p_name in ('video_aspect_ratio',
                                                               'show_statusbar'))
                    if p_name != 'video_aspect_ratio':
                        continue
                if p_name == 'dark_mode':
                    figure.set_facecolor('black' if settings.dark_mode else 'white')
                elif 'background' in p_name or 'foreground' in p_name:
                    self._sync_canvas_images(p_figure=figure, p_changed=p_name)
                elif p_name == 'force_fg':
                    self._plot_backend.set_foreground(p_figure=figure, p_enabled=settings.force_fg)

            for owner in figure._mlpro_axes.values():
                if owner.get_plot_settings() is settings:
                    if p_name == 'view_3d_image_planes' and previous_planes == p_value:
                        owner._sync_image_planes(p_retry=True)
                    else:
                        owner._apply_axes_settings(p_name=p_name)

            for plot in figure._mlpro_plots:
                plot_settings = plot.get_plot_settings()
                if plot_settings is settings or (
                    p_name == 'dark_mode'
                    and plot_settings.axes in figure._mlpro_axes
                    and figure._mlpro_axes[plot_settings.axes].get_plot_settings() is settings
                ):
                    plot._on_plot_option_changed(p_name=p_name)

            if p_name != 'force_fg':
                if getattr(figure, '_mlpro_qt_session', None) is None:
                    figure.canvas.draw_idle()
                else:
                    self._draw_figure(p_figure=figure)


# --------------------------------------------------------------------------------------------------
    def _on_plot_option_changed(self, p_name: str) -> None:
        """
        Update retained data artists after a runtime setting changes.

        Parameters
        ----------
        p_name : str
            Name of the changed option.
        """

        # 1. Subclasses can update data they own without ingesting another packet.
        pass


# --------------------------------------------------------------------------------------------------
    def _init_plot_2d(self, p_figure: Figure, p_settings: PlotSettings):
        """
        Custom method to initialize a 2D plot. If attribute p_settings.axes is not None the
        initialization shall be done there. Otherwise a new MatPlotLib Axes object shall be
        created in the given figure and stored in p_settings.axes.

        Note: Please call this method in your custom implementation to create a default subplot.

        Parameters
        ----------
        p_figure : Matplotlib.figure.Figure
            Matplotlib figure object to host the subplot(s).
        p_settings : PlotSettings
            Object with further plot settings.
        """

        if p_settings.axes is None:
            p_settings.axes = p_figure.add_subplot(
                p_settings.pos_y, p_settings.pos_x, p_settings.id
            )

        # p_settings.axes.set_autoscale_on(True)


# --------------------------------------------------------------------------------------------------
    def _init_plot_3d(self, p_figure: Figure, p_settings: PlotSettings):
        """
        Custom method to initialize a 3D plot. If attribute p_settings.axes is not None the
        initialization shall be done there. Otherwise a new MatPlotLib Axes object shall be
        created in the given figure and stored in p_settings.axes.

        Note: Please call this method in your custom implementation to create a default subplot.

        Parameters
        ----------
        p_figure : Matplotlib.figure.Figure
            Matplotlib figure object to host the subplot(s).
        p_settings : PlotSettings
            Object with further plot settings.
        """

        if p_settings.axes is None:
            p_settings.axes = p_figure.add_subplot(
                p_settings.pos_y, p_settings.pos_x, p_settings.id, projection='3d'
            )
            p_settings.axes.view_init(
                elev=p_settings.view_3d_init_elev,
                azim=p_settings.view_3d_init_azim,
                roll=p_settings.view_3d_init_roll,
            )

        # p_settings.axes.set_autoscale_on(True)


# --------------------------------------------------------------------------------------------------
    def _init_plot_nd(self, p_figure: Figure, p_settings: PlotSettings):
        """
        Custom method to initialize a nD plot. If attribute p_settings.axes is not None the
        initialization shall be done there. Otherwise a new MatPlotLib Axes object shall be
        created in the given figure and stored in p_settings.axes.

        Note: Please call this method in your custom implementation to create a default subplot.

        Parameters
        ----------
        p_figure : Matplotlib.figure.Figure
            Matplotlib figure object to host the subplot(s).
        p_settings : PlotSettings
            Object with further plot settings.
        """

        if p_settings.axes is None:
            p_settings.axes = p_figure.add_subplot(
                p_settings.pos_y, p_settings.pos_x, p_settings.id
            )


# --------------------------------------------------------------------------------------------------
    def update_plot(self, **p_kwargs):
        """
        Updates the plot.

        Parameters
        ----------
        **p_kwargs
            Implementation-specific plot data and/or parameters.
        """

        # 1 Plot already initialized?
        try:
            if not self._plot_initialized:
                self.init_plot()
        except:
            self.init_plot()


        # 2 Check the assigned/required detail level
        if (self._plot_settings.detail_level > 0) and (
            self._plot_settings.detail_level < self.plot_detail_level
        ):
            return


        # 3. Count an admitted update before deciding whether it warrants a refresh.
        self._count_plot_update(p_counted_figure=p_kwargs.pop('_mlpro_counted_figure', None))

        # 4. Call the update method for the active view.
        view = self._plot_settings.view
        result = self._plot_methods[view][1](p_settings=self._plot_settings, **p_kwargs)
        self._plot_settings._refresh_required = (
            self._plot_settings._refresh_required or (result is None) or result
        )


        # 5. Let the last registered object refresh the figure.
        if self._plot_settings.is_last_registered(p_plot_obj=self):
            self.refresh_plot()


# --------------------------------------------------------------------------------------------------
    def _count_plot_update(self, p_counted_figure: Figure | None) -> Figure | None:
        """
        Count a logical Qt update and identify its figure for delegates.

        Parameters
        ----------
        p_counted_figure : Figure or None
            Figure already credited by the caller for this update.

        Returns
        -------
        Figure or None
            Figure credited here or the caller's figure when this plot has no Qt session.
        """

        # 1. Count independent figures and suppress delegation on the same figure.
        figure = getattr(self, '_figure', None)
        if figure is not p_counted_figure:
            session = getattr(figure, '_mlpro_qt_session', None)
            if session is not None:
                session.updates += 1
                session.update_status()
                return figure
        return p_counted_figure


# --------------------------------------------------------------------------------------------------
    def _update_plot_2d(self, p_settings: PlotSettings, **p_kwargs) -> bool:
        """
        Custom method to update the 2d plot. The related MatPlotLib Axes object is stored in
        p_settings.

        Parameters
        ----------
        p_settings : PlotSettings
            Object with further plot settings.
        **p_kwargs
            Implementation-specific data and parameters.

        Returns
        -------
        bool
            True, if changes on the plot require a refresh of the figure. False otherwise.
        """

        return False


# --------------------------------------------------------------------------------------------------
    def _update_plot_3d(self, p_settings: PlotSettings, **p_kwargs) -> bool:
        """
        Custom method to update the 3d plot. The related MatPlotLib Axes object is stored in
        p_settings.

        Parameters
        ----------
        p_settings : PlotSettings
            Object with further plot settings.
        **p_kwargs
            Implementation-specific data and parameters.

        Returns
        -------
        bool
            True, if changes on the plot require a refresh of the figure. False otherwise.
        """

        return False


# --------------------------------------------------------------------------------------------------
    def _update_plot_nd(self, p_settings: PlotSettings, **p_kwargs) -> bool:
        """
        Custom method to update the nd plot. The related MatPlotLib Axes object is stored in
        p_settings.

        Parameters
        ----------
        p_settings : PlotSettings
            Object with further plot settings.
        **p_kwargs
            Implementation-specific data and parameters.

        Returns
        -------
        bool
            True, if changes on the plot require a refresh of the figure. False otherwise.
        """

        return False


# --------------------------------------------------------------------------------------------------
    def remove_plot(self, p_refresh: bool = True):
        """
        Remove this plot's artists and release its figure and settings binding.

        Parameters
        ----------
        p_refresh : bool, optional
            Redraw surviving bindings after removal. The default is True.
        """

        # 1. Keep repeated removal harmless and save the active window's geometry.
        if getattr(self, '_bound_plot', None) is None:
            return

        self._store_window_geometry()
        figure = self._figure
        settings, axes = self._bound_plot
        self._plot_methods[settings.view][2]()

        # 2. Drop stale figure and settings references before promoting surviving owners.
        self._unbind_plot_settings()
        if p_refresh and getattr(figure, '_mlpro_plots', None):
            survivor = next(reversed(figure._mlpro_plots))
            survivor.get_plot_settings()._refresh_required = True
            survivor.refresh_plot()

        self._figure = None
        self._plot_window = None
        self._plot_own_figure = False
        self._plot_initialized = False
        self._plot_first_time = True


# --------------------------------------------------------------------------------------------------
    def _unbind_plot_settings(self, p_rebind: bool = False) -> None:
        """
        Detach the actual binding recorded at initialization.

        Parameters
        ----------
        p_rebind : bool, optional
            Keep figure callbacks and the toolbar during an in-place view change.
        """

        # 1. Close only this plot's editor and release an attached master toolbar.
        figure = self._figure
        settings, axes = self._bound_plot
        backend = self._plot_backend
        if backend.C_EDITABLE_SETTINGS:
            backend.close_settings(p_figure=figure, p_plot=self)
            controls = getattr(self, '_controls', None)
            if not p_rebind and controls is not None and controls.settings is settings:
                backend.remove_stream_controls(p_figure=figure)
                self._controls = None

        # 2. Keep explicit axes and artists that are still used by other bindings.
        settings.unregister(p_plot_obj=self)
        del figure._mlpro_plots[self]
        self._bound_plot = None
        if not any(bound_axes is axes for _, bound_axes in figure._mlpro_plots.values()):
            self._set_axes_visibility(p_axes=axes, p_visible=True)
            if axes in figure._mlpro_created_axes:
                figure._mlpro_created_axes.remove(axes)
                if axes in figure.axes and not axes.has_data():
                    axes.remove()
                    if settings.axes is axes:
                        settings.axes = None

        if p_rebind:
            return

        self._update_plot_owners(p_figure=figure)

        # 3. Remove window callbacks when no plot remains attached.
        if not figure._mlpro_plots:
            if backend.C_EDITABLE_SETTINGS:
                backend.remove_settings_menu(p_figure=figure)
            callback = getattr(figure, '_mlpro_geometry_callback', None)
            if callback is not None:
                atexit.unregister(callback)
                del figure._mlpro_geometry_callback
            del figure._mlpro_plots


# --------------------------------------------------------------------------------------------------
    def _remove_plot_2d(self):
        """
        Custom method to remove 2D plot artifacts when object is destroyed.
        """

        pass


# --------------------------------------------------------------------------------------------------
    def _remove_plot_3d(self):
        """
        Custom method to remove 3D plot artifacts when object is destroyed.
        """

        pass


# --------------------------------------------------------------------------------------------------
    def _remove_plot_nd(self):
        """
        Custom method to remove nd plot artifacts when object is destroyed.
        """

        pass

# --------------------------------------------------------------------------------------------------
    color = property(fget=get_plot_color, fset=set_plot_color)
    plot_detail_level = property(fget=get_plot_detail_level, fset=assign_plot_detail_level)
