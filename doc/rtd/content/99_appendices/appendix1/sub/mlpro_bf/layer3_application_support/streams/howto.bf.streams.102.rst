.. _Howto BF STREAMS 102:

Howto BF-STREAMS-102: Tasks, Workflows and Stream Scenarios
===========================================================

This howto demonstrates the complete DSP architecture: implementing a custom StreamTask, arranging several tasks in a dependency graph, combining the workflow with a Stream, and executing both through a StreamScenario.

Arrange the Qt plot windows while the workflow is paused. Select the native **Play/Pause** action to run the stream,
then **End** to stop. If the stream exhausts first, use **End** to leave final inspection.

Accepted Qt plot edits and the selected step size are restored when the example restarts.

**Executable code**

.. literalinclude:: ../../../../../../../../../test/howtos/bf/streams/howto_bf_streams_102_tasks_workflows_and_stream_scenarios.py
   :language: python


**Results**

.. image::
    images/streams_102.png
    :width: 600 px


**Cross Reference**
    - :ref:`Stream Processing <target_bf_streams_processing>`
    - :ref:`Data Stream Processing Architecture <target_bf_streams_processing_01>`
    - :ref:`API Reference: Streams <target_ap_bf_streams>`
