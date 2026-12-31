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
``MPLBACKEND=TkAgg``. The live settings dialog, status bar and recording require QtAgg. The fixed MLPro toolbar
sits to the right of Matplotlib's navigation toolbar. Its controls appear in the order
Control, Record, Menu and Logo. Stream controls appear when a workflow supports them.

Set ``p_visualize=True`` when constructing the objects that should have plots. Assign
:class:`~mlpro.bf.plot.basics.PlotSettings` before initialization with
:meth:`~mlpro.bf.plot.basics.Plottable.set_plot_settings`. A workflow creates its master figure
and supplies default settings to its tasks. An explicit task configuration takes precedence.
An embedded plot shares inherited settings with its host. A standalone task copies inherited
settings so it can be edited independently. The figure host controls image layers, recording,
status and the refresh ceiling. The first live binding does so for an external figure. Each Qt
figure has one recording session, including plots that share its axes. Each axes owner controls its
decorations, grid, camera and other axes-wide properties. When that owner detaches, the first
surviving binding takes over. Explicit axes and other plots' artists stay in place.

Synchronous updates
-------------------

An update changes the relevant Matplotlib artists during the processing call.
``p_step_rate`` and pending changes determine when a plot can request a draw. The figure
host's ``p_max_fps`` then sets the minimum interval between automatic draw starts. The
first eligible draw proceeds immediately. The limit accepts non-negative integers only.
At the default 25 FPS, the interval is 40 ms.
A draw that takes 60 ms already covers that interval. Set the limit to zero to disable it.
When an eligible draw would start too early, plotting waits for the remaining interval instead
of dropping the frame. Only the step rate and pending-change checks skip automatic draws.
An eligible interactive workflow also services its master canvas after a packet if the canvas
received no event service during dispatch. A skipped draw preserves pending changes.
Available data, drawing cost and the update step rate determine the observed frequency.
Together, the step rate and FPS limit control demonstration speed and visual resolution.
For example, with one refresh request per processing cycle, a draw step of four and a limit
of 25 FPS permit up to 100 cycles per second, subject to processing and rendering costs.
With visualization disabled, no plotting delay is introduced. An actual draw occurs before
event service. While recording,
each completed refresh contributes one frame, including a final pending draw and a successful
live settings redraw. Event servicing, suppressed refreshes and export renders add no frames.
Playback speed comes from the recording settings. Recording can slow interactive updates because
high-resolution frames are rendered and submitted synchronously.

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
For native scatter with a known restorable baseline, set ``p_3d_depthshade_minalpha`` to
a value from 0 to 1. Its default is ``None``, which retains that baseline. This floor has an
effect only while native shading is active. Base 3D stream observations use native scatter and start unshaded. External scatter
with an unknown baseline keeps the existing shading switch and has no minimum-opacity control.

The initial camera angles are azimuth −60°, elevation 30° and roll 0°. Set them with
``p_3d_init_azim``, ``p_3d_init_elev`` and ``p_3d_init_roll``.

The corresponding ``p_3d_auto_rotate_azim``, ``p_3d_auto_rotate_elev`` and
``p_3d_auto_rotate_roll`` settings increment the current native view once per automatic draw.
The default increments are zero. Toggle rotation with ``p_3d_auto_rotate`` without losing the
configured angles per draw. Use native navigation to change the view while the workflow is
paused or waiting at the end of the stream.

Canvas images and 3D planes
---------------------------

The figure host controls both canvas image layers. The canvas fits them on resize and includes
them in normal exports, including exports at different DPI. Browse for a local file or clear the
path in the editor. Geometry JSON stores the paths and options. A missing or unreadable file
leaves the ordinary plot visible. Reselect a file to reload it. Both layers start hidden.
Browse, Clear and path edits leave the corresponding visibility switch unchanged. Enable
**Show background image** or **Show foreground image** after selecting a file.

Background defaults are ``p_background_image=None``, ``p_show_background=False``,
``p_background_alpha=1.0``, ``p_background_fit='cover'`` and
``p_background_interpolation='bilinear'``. Centered fitting supports ``cover`` (fill and crop),
``contain`` (show the complete image), ``stretch``, and ``original`` (one source pixel per
renderer pixel). Interpolation also supports ``nearest``. An active background shows through
the axes patches and 3D pane fills, which recover their original state when it is hidden.

Foreground defaults are ``p_foreground_image=None``, ``p_show_foreground=False``,
``p_foreground_alpha=0.8``, ``p_foreground_size=0.15``,
``p_foreground_position='bottom-right'`` and ``p_foreground_margin=0.02``. Size and margin
are fractions of canvas width. Combine top, middle or bottom with left, center or right.
Both layers multiply source alpha by layer opacity. The canvas clips overflow.

.. code-block:: python

   from mlpro.bf.plot import PlotSettings

   settings = PlotSettings(
       p_view='2D', p_background_image='canvas.png', p_background_fit='contain',
       p_show_background=True, p_foreground_image='watermark.png',
       p_show_foreground=True, p_foreground_position='top-right',
   )

Each 3D axes owner can configure six ordered plane records. An omitted plane configuration
initializes six disabled slots. Each slot defaults to ``image=None``, ``orientation='xy'``,
``position=0.0``, ``alpha=1.0``, ``fit='stretch'`` and ``resolution=100``. Set
``enabled=True`` to display an assigned image. Orientations are XY, XZ and YZ. Position is a
data coordinate normal to the plane. ``contain`` centers the image in the current data extents
and retains its aspect ratio. Resolution sets the longest raster edge in cells (1–1000). A larger resolution
creates more surface cells and can increase drawing time and memory use, especially for square
images. Choose the lowest resolution that preserves the necessary image detail. The Qt
**Resolution (1-1000)** field adjusts out-of-range integers to the nearest bound and explains
the correction. Invalid text leaves the previous value in place. The Python API rejects
values outside the range.

.. code-block:: python

   planes = [
       {'enabled': True, 'image': 'cross-section.png', 'orientation': 'xy', 'position': 0.5},
       {}, {}, {}, {}, {},
   ]
   settings = PlotSettings(p_view='3D', p_3d_image_planes=planes)

Planes follow the camera, preserve plot limits and hide when their normal position is outside
the current limits. Matplotlib sorts the translucent surfaces using its native painter order.
Intersecting surfaces may appear in an unexpected order as the camera moves.

Stream data markers
-------------------

For existing data markers, ``p_marker_shape``, ``p_marker_size``, ``p_marker_alpha``,
``p_marker_edge_color``, ``p_marker_edge_width`` and ``p_marker_fill_color`` default to
``None``, which uses the native semantic style. Size and edge width are in points. Fill applies
to filled markers. The markerless ND stream feature lines and geometric plots retain their
existing styles. Under **Marker Style**, use Shape, Edge color and Fill color to choose a native
marker preview or named color swatch. **Default** restores semantic styling. An existing valid
custom color remains available as **Current**.

With ``p_temporal_fading=True``, the newest displayed 2D or 3D stream observation has full marker
opacity and the oldest uses the minimum opacity factor (default 0.1). The default exponential curve
and optional linear curve interpolate over visible append order after removal and retention.
A single observation has full marker opacity. The same native scatter stays in place when
fading is toggled, so the open settings groups and scroll position stay in place. Native
depth shading can be enabled independently in **3D Camera and Depth Shading**. Camera depth
and observation age describe different effects and can be used together. Age fading helps
show movement, evolving clusters and concept drift within the retained history.

.. code-block:: python

   settings = PlotSettings(
       p_view='3D', p_temporal_fading=True, p_fading_curve='exponential',
       p_fading_min_alpha=0.2, p_marker_shape='o', p_marker_alpha=0.9,
   )

Live settings and stream workflow controls
-------------------------------------------

Select **Plot settings** on the MLPro toolbar, including in windows without workflow controls.
Select the MLPro logo beside it to open the documentation. If the figure has independent
settings, use the target selector to switch among configurations. The initial target follows the last axes you interacted
with, or the figure host. Changes apply immediately to all plots sharing the selected settings.
Appearance and Refresh pacing start expanded. 3D Camera and Depth Shading,
3D Plane Images, Video Recording and **2D/3D Data Points** start collapsed when applicable.
The shared data points group contains collapsed **Marker Style** and **Temporal Fading** sections,
in that order. Configure any eligible view before its first observation or after another view
becomes active. The editor saves those settings and applies them when the relevant view is used.
Native depth shading remains in **3D Camera and Depth Shading**.
**Background Image**, **Foreground Image** and **Video Recording** appear last, in that order.
All three start collapsed. Hover over a label, field,
group toggle or toolbar action for defaults, units, special values and practical guidance.
Numerical ranges appear beside their labels.
``p_force_fg=True`` keeps a Qt window on top by default. Set it to false in the initial settings
or turn off **Keep window on top** in the dialog. Adjust **Draw step** and **Maximum FPS**.
For 3D plots, edit projection, focal length, box aspect, applicable depth shading and rotation.
For 2D, 3D and ND stream plots, set **Visible history** to show the latest retained observations.
A non-positive value shows all retained data. Changing the visible history does not discard
buffered data or change 2D/3D axes limits; increasing it reveals older retained observations.
Temporal fading in 2D and 3D is calculated over the visible observations. The initial visible
history is set with ``p_plot_horizon`` (default 500), and retained history with
``p_data_horizon`` (default 1000). A non-positive data horizon disables the retention limit.
The master also offers **Packets per step** for manual Step Forward actions and the final-wait
preference before exhaustion.

The **Show status bar** switch controls the native metrics below the canvas.
**Instances** appears on stream figures and counts ordinary new entries admitted at the
figure's input boundary. **Updates** counts every admitted ``Plottable.update_plot`` call,
including delegated calls, before refresh suppression. Comparing Updates with Instances shows
plot-call activity for a given input volume. **Artists** shows the current axes' data / total artist\ncounts. Data includes lines, collections, patches, images, texts and custom artists; total also\nincludes axis decorations, titles and legends. An increasing count may indicate obsolete artists\nthat have not been removed. **Frames** counts completed on-screen refreshes.
The displayed values are snapshots taken at completed refreshes. Credit earned after a
refresh appears on the next one.
**FPS** is the number of measured intervals divided by their elapsed time over the most recent
25 completed refresh intervals. The first completion establishes the baseline. Synchronous
recording time contributes to the interval. Pause freezes the value, and resuming starts a new
window. Step measures only its admitted work. Hiding the bar preserves counts and sampling.
Set ``p_show_statusbar=False`` to start with the bar hidden. Image and video exports contain the
figure and its layers without the toolbar, status bar or window frame.

Set **Aspect Ratio** in **Appearance**. **Individual** follows the window dimensions.
Selecting 4:3, 16:9 or 1:1 adjusts drawable width while preserving height. A proportional resize
keeps the fixed ratio, and a non-proportional resize switches to Individual. A change of aspect
ratio resets Resolution to Individual. Saved window geometry is restored as stored.

Open **Video Recording** to configure capture. **Enable recording** defaults to off and
must be selected before the Record button becomes available. The other fields remain editable.

- **Format** selects MP4 or animated GIF. MP4 requires an FFmpeg executable with the libx264 H.264
  encoder. GIF uses Pillow.
- **Resolution** defaults to **Individual**, which uses drawable canvas pixels with encoder
  alignment as needed. For a fixed aspect ratio, six additional sizes appear from 480p to 8K.
  Standard resolutions stay independent of window size. **Capturing resolution** shows the
  effective width and height in pixels for the current format and settings.
- Older preferences that lack an Appearance ratio start with Individual framing and resolution.
  Saved window geometry, format, playback rate, and compression remain available. Recording
  stays disabled until enabled explicitly.

- **Playback FPS** offers 15, 25, 30 and 60, with 25 as the default. MP4 uses the exact selected
  constant rate. GIF uses native delays quantized to 10 ms and can merge identical consecutive
  frames. GIF playback can also depend on the viewer.
- **Compression quality** applies to MP4 only. Maximum, High, Standard and Compact use CRF 12, 18,
  23 and 28 respectively. High is the default. Files use the slow encoding preset and yuv420p.

Select **Record** and choose a file in the save dialog. The window locks the frame geometry and
the settings editor until **Stop**. Pause also suspends frame submission. Step captures
only eligible refreshes produced by the admitted work.
Exhaustion saves the file after the final eligible draw and before optional inspection.
End and window closure finish recording at the plot's safe boundary. Saved preferences are
restored with recording inactive. GIF buffers frames in memory and uses a limited palette.
For long or high-resolution recordings, MP4 avoids the GIF frame buffer.

.. code-block:: python

   settings = PlotSettings(
       p_view='3D', p_video_format='MP4', p_aspect_ratio='16:9', p_video_enabled=True,
       p_video_height=1080, p_video_fps=30, p_video_crf=18,
   )

.. figure:: images/qt-plot-settings.png
   :alt: A Qt stream plot with recording controls, status metrics and video settings.

   A 3D stream plot and its figure-level video settings.

.. figure:: images/qt-plot-settings-dark.png
   :alt: Dark Qt plot illustrating the native MLPro toolbar and settings.

   The same toolbar, editor and status bar in a dark Qt palette. The screenshots illustrate
   an earlier editor layout; the current controls and metrics are described above.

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
