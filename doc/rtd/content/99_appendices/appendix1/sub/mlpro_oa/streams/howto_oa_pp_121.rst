.. _Howto_OA_PP_121:

Howto OA-PP-121: Complex preprocessing with parallel tasks
==========================================================

This example demonstrates a larger hybrid preprocessing workflow with several cooperating tasks and parallel execution.

Accepted Qt plot edits and the selected step size are restored when the example restarts.

**Executable code**

.. literalinclude:: ../../../../../../../../test/howtos/oa/streams/hybrid/howto_oa_streams_pp_121_complex_preprocessing.py
   :language: python


**Results**

Arrange the Qt workflow and task windows while paused. Select the native **Play/Pause** action or **Step Forward**
in the master toolbar to begin. Select **End** to stop before exhaustion or to leave the final
inspection wait.

.. image::
    images/howto_oa_pp_121.gif
    :width: 700px


**Cross reference**

- :ref:`Adaptive Preprocessing <target_oa_stream_preprocessing>`
- :ref:`OA-Streams Overview <target_oa_stream_overview>`
- :ref:`API reference: MLPro-OA-Streams <target_api_oa_streams>`
