.. _howto-interactive-stream:

Howto BF-STREAMS-103: Interactive stream plotting
=================================================

Run the example with Matplotlib and PySide6. The workflow shows a rotating 3D trajectory and
a separate feature-history window. Both are visible before the first packet is dispatched.

1. Arrange the windows. Select 10 in the master toolbar and click **Step Forward** to admit
   ten complete packets.
2. Right-click the master and open **Plot settings**. Select orthographic projection, turn off
   **Show axes** and leave **Show grids** enabled. Change the history window's visible history
   independently. Under **Refresh pacing**, adjust the master plot's **Maximum FPS** and
   **Draw step** to control demonstration speed, or reduce its **Visible history** to display
   fewer 3D observations.
3. Use the native **Play/Pause** action to run or hold the next packet. Drag within the 3D view
   to change the camera. Auto-rotation continues from that view on subsequent automatic redraws.
4. Let the source finish, or select **End** to finish early. At natural exhaustion, windows
   with pending changes redraw immediately. With final inspection enabled, use the native
   **Save** action before selecting **End**.
5. Restart the example. The named windows restore their geometry, camera projection, axes and
   grid settings, history and step size. The workflow begins paused as before.

Workflow and plots
------------------

.. code-block:: text

   source ── packet ──► workflow admission ──► 3D master ──► history task
                              ▲                                 │
                              │                                 ▼
                      Qt master toolbar                 separate ND figure
                              │                                 │
                              └──── geometry and settings ──────┘
                                           JSON

The Qt toolbar changes admission on the original graphical user interface thread. An end-of-stream
control travels through the same graph without consuming a step. The final redraw also occurs
when the final-wait setting is off. Each window has independent settings in the same file.
See :ref:`DataPlotting` and
:ref:`target_bf_streams_processing_01` for configuration and execution details.

.. literalinclude:: ../../../../../../../../../test/howtos/bf/streams/howto_bf_streams_103_interactive_plotting.py
   :language: python

.. figure:: images/interactive_stream_settings.png
   :alt: The Qt master and history plots with the master plot settings open.

   After a step, the master is paused with the live editor open. Orthographic projection and
   grids are enabled while the coordinate decorations are hidden.

.. figure:: images/interactive_stream_final.png
   :alt: The 3D trajectory and its feature history at natural exhaustion.

   After restart, the master restores the grid-only orthographic view and the saved step size.
   The history window restores its own display horizon. At natural exhaustion, End remains
   available while the figures can be inspected and saved.
