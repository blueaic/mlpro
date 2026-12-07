.. _howto-interactive-stream:

Howto BF-STREAMS-103: Interactive stream plotting
=================================================

Run the example with Matplotlib and PySide6. The workflow shows a rotating 3D trajectory and
a separate feature-history window. Both are visible before the first packet is dispatched.

1. Arrange the windows. Select 10 in the master toolbar and click **Step Forward** to admit
   ten complete packets.
2. Right-click a figure and open **Plot settings**. Try orthographic projection and set a new
   rotation increment on the master. Change the history window's display horizon independently.
3. Select **Play**, then **Pause** to hold the next packet. Drag in the 3D axes to change the
   camera. Auto-rotation continues from that view on subsequent automatic redraws.
4. Let the source finish, or select **End** to finish early. After natural exhaustion, the
   plots remain responsive. Use the native **Save** action before selecting **End**.

Workflow and plots
------------------

.. code-block:: text

   source ── packet ──► workflow admission ──► 3D master ──► history task
                              ▲                                 │
                              │                                 ▼
                      Qt master toolbar                 separate ND figure

The toolbar changes admission on the original GUI thread. EOS travels through the same graph as
an in-band control without consuming a step. See :ref:`DataPlotting` and
:ref:`target_bf_streams_processing_01` for configuration and execution details.

.. literalinclude:: ../../../../../../../../../test/howtos/bf/streams/howto_bf_streams_103_interactive_plotting.py
   :language: python

.. figure:: images/interactive_stream_settings.png
   :alt: The Qt master and history plots with the master plot settings open.

   The workflow is paused after a step. The master has switched to orthographic projection and
   the history figure retains its independent appearance.

.. figure:: images/interactive_stream_final.png
   :alt: The 3D trajectory and its feature history at natural exhaustion.

   At natural exhaustion, the completed trajectory and retained history are available for
   inspection and saving. The End action remains visible in the master toolbar.
