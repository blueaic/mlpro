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
ceiling. The first live binding does so for an external figure. Each axes owner controls its
decorations, grid, camera and other axes-wide properties. When that owner detaches, the first
surviving binding takes over. Explicit axes and other plots' artists stay in place.

Synchronous updates
-------------------

An update changes the relevant Matplotlib artists during the processing call.
``p_step_rate`` and pending changes determine when a plot can request a draw. The figure
host's ``p_max_fps`` then sets the minimum interval between automatic draw starts. The
first eligible draw proceeds immediately. At the default 25 FPS, the interval is 40 ms.
A draw that takes 60 ms already covers that interval. Set the limit to zero to disable it.
When the step rate, dirty check or refresh ceiling suppresses a draw, Qt still processes events.
An eligible interactive workflow also services its master canvas after a packet if the canvas
received no event service during dispatch. A skipped draw preserves pending changes.
Available data, drawing cost and the update step rate determine the observed frequency. The
ceiling introduces no timer or delay. An actual draw occurs before event service.

Appearance and 3D camera
------------------------

``p_dark_mode`` defaults to false. The theme is local to the figure and its axes. MLPro adapts
system colors and built-in instance marker defaults while keeping explicit data colors.
``p_show_axes`` and ``p_show_grids`` both default to true. Hide axes to suppress coordinate
lines, ticks and labels in 2D, 3D and ND. Grid visibility is independent and plotted data stays
in place. Showing the axes restores their previous decorations. Use ``p_axes`` to supply a
Matplotlib axes handle.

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
settings, including plots that share them. Edit the theme, axes, grids and foreground behavior.
``p_force_fg=True`` keeps a Qt window on top by default. Set it to false in the initial settings
or turn off **Keep window on top** in the dialog. Adjust the step rate and refresh ceiling.
For 3D plots, edit projection, focal length, box aspect, applicable depth shading and rotation.
For ND plots, set the visible history over retained observations. The master also offers step
size and the final-wait preference before exhaustion.

The geometry JSON at ``~/mlpro-plot-settings/<script>.json`` stores accepted Qt settings edits
and toolbar step-size changes. A task or workflow's type and supplied name identify its record
within the script. Unnamed or duplicate owners use initialization order, so stable unique names
keep their settings associated with the same plots after a reorder. Shared settings have one
record owned by the workflow or the first task to initialize them. Independent and copied
settings have separate records. Valid saved fields override initial values. Missing and invalid
fields keep their initial values, including when opening an existing geometry-only file.

View construction, data retention, initial camera angles, toolbar visibility and paused startup
are configured at initialization. The execution state is not persisted. TkAgg continues to
restore window geometry.

Eligible synchronous Qt stream workflows open paused by default. Arrange the windows, then
use the native **Play/Pause** action on the master toolbar. Its icon and tooltip change with
the available action. **Step Forward** is enabled while paused. **End** remains available
during final inspection. Native navigation and Save remain available. See
:ref:`stream workflow and scenario execution <target_bf_streams_processing_01>` for packet
boundaries and end-of-stream behavior, and :ref:`the interactive example <howto-interactive-stream>`
for a complete runnable workflow.

- :ref:`BF plotting API <target_api_bf_plot>`
- :ref:`BF stream API <target_ap_bf_streams>`
