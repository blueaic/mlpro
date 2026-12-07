.. _DataPlotting:

Plotting and visualization
==========================

:class:`~mlpro.bf.plot.basics.Plottable` provides synchronous Matplotlib plotting for tasks,
workflows and other MLPro objects. Use 2D and 3D views for feature-space plots and an ND view
for feature values over time.

Backends and figure ownership
-----------------------------

MLPro normally selects QtAgg when a Qt binding is available. PySide6 is the reference binding.
TkAgg is available for plotting and window geometry, and can be selected explicitly with
``MPLBACKEND=TkAgg``. The live settings dialog and interactive stream toolbar require QtAgg.

Set ``p_visualize=True`` when constructing the objects that should have plots. Assign
:class:`~mlpro.bf.plot.basics.PlotSettings` before initialization with
:meth:`~mlpro.bf.plot.basics.Plottable.set_plot_settings`. A workflow creates its master figure
and supplies default settings to its tasks. An explicit task configuration takes precedence.
An embedded plot shares inherited settings with its host. A standalone task copies inherited
settings so it can be edited independently. The figure host controls the background and refresh
ceiling. The first binding does so for an external figure. Each axes owner controls the grid,
camera and other axes-wide properties.

Synchronous updates
-------------------

An update changes the relevant Matplotlib artists during the processing call.
``p_step_rate`` controls how often a dirty plot can ask for a draw. ``p_max_fps=25.0`` limits
automatic draws per figure after that check. Set it to zero to disable the ceiling.
A skipped draw keeps pending changes and processes GUI events. There is no delay or timer to
enforce the ceiling. Available data, drawing cost and the update step rate determine the
observed frequency. An actual automatic refresh draws the figure and then flushes its GUI events.

Appearance and 3D camera
------------------------

``p_dark_mode`` defaults to false and ``p_grid`` defaults to true. The theme is local to the
figure and its axes. MLPro adapts system colors and built-in instance marker defaults while
keeping explicit data colors.

Select perspective (``p_3d_projection='persp'``) or orthographic (``'ortho'``) projection.
The default perspective focal length is ``p_3d_focal_length=0.3``.
``p_3d_box_aspect`` accepts three positive ratios. ``p_3d_depthshade`` applies to artists
with native depth shading. Leaving either option unset preserves the applicable native behavior.
The initial camera angles are azimuth −60°, elevation 30° and roll 0°. Set them with
``p_3d_init_azim``, ``p_3d_init_elev`` and ``p_3d_init_roll``.

The corresponding ``p_3d_auto_rotate_azim``, ``p_3d_auto_rotate_elev`` and
``p_3d_auto_rotate_roll`` settings increment the current native view once per automatic draw.
The default increments are zero. Toggle rotation with ``p_3d_auto_rotate`` without losing the
configured angles per draw. Use native navigation to change the view while the workflow is
paused or waiting at the end of the stream.

Live settings and stream workflow controls
-------------------------------------------

Right-click a Qt plot and select **Plot settings**. Changes apply immediately to the assigned
settings, including plots that share them. Turn the theme, grid and foreground behavior on or
off. Adjust the update step rate and figure refresh ceiling. For 3D plots, adjust projection,
perspective focal length, box aspect, applicable depth shading and rotation. For ND plots,
set the display horizon over retained observations. The master plot also offers step size and
the final-wait preference before exhaustion.

View construction, initial camera angles, data retention and startup controls are configured
before initialization. Window geometry is saved between sessions. Live settings changes last
for the current session.

Eligible synchronous Qt stream workflows open paused by default. Arrange the windows, then
use **Play**, **Pause**, **Step Forward** or **End** on the master toolbar. See
:ref:`stream workflow and scenario execution <target_bf_streams_processing_01>` for packet
boundaries and end-of-stream behavior, and :ref:`the interactive example <howto-interactive-stream>`
for a complete runnable workflow.

- :ref:`BF plotting API <target_api_bf_plot>`
- :ref:`BF stream API <target_ap_bf_streams>`
