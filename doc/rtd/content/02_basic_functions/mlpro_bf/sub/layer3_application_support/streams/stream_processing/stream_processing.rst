.. _target_bf_streams_processing_01:

Data Stream Processing Architecture
===================================

Processing one stream instance at a time becomes much more useful when processing steps can be reused, combined, parallelized, and kept synchronized as data enters and leaves the active state. MLPro addresses this with three levels: **StreamTask**, **StreamWorkflow**, and **StreamScenario**.

``Stream -> StreamScenario -> StreamWorkflow -> StreamTask(s)``

Stream tasks and instance flow
------------------------------

Visible 2D and 3D observation age follows the append order within the visible history after
packet admission, removals and retention. One native scatter artist displays the visible
observations. The newest visible observation uses full marker opacity when fading is enabled,
and native 3D depth shading is independent of age fading. See :ref:`DataPlotting`
for optional age fading and marker styles.

A **StreamTask** is the basic DSP processing unit. It receives an ``InstDict`` whose entries combine an instance id, an instance type, and the corresponding Instance object:

``instance_id -> ('+' | '-', Instance)``

``'+'`` denotes ``InstTypeNew`` and marks an instance that has become available. ``'-'`` denotes ``InstTypeDel`` and marks an instance that has become obsolete.

This distinction is more than bookkeeping. Stateful tasks can remove exactly the same instance that a predecessor removed. A fixed-size window, for example, emits the oldest instance as deleted when a new one enters. Downstream statistics, plots, or online algorithms can then update their state consistently instead of accumulating data that is no longer active.

A custom task usually only needs to specialize ``_run()``:

.. code-block:: python

    from mlpro.bf.streams import InstDict, InstTypeNew, StreamTask

    class MyTask(StreamTask):

        def _run(self, p_instances: InstDict):
            for inst_id, (inst_type, instance) in p_instances.items():
                if inst_type == InstTypeNew:
                    values = instance.feature_values
                    # process or modify the instance here

``StreamTask.run()`` handles integration with the shared workflow state. If ``p_duplicate_data=True`` is configured, the incoming instances are copied before processing; otherwise a task works on the objects forwarded by its predecessors.

**Event configuration.** ``StreamTask`` inherits ``EventManager`` through ``Task`` and accepts an optional ``p_event_config``. A concrete stream task can therefore define implementation-specific events using an ``EventConfig`` child class. The task should call ``_get_event_mode()`` before constructing an ``Event`` object. This is especially useful for stream events that may occur once per instance, because disabled events can then be skipped without object-creation overhead.

**Shared processing state.** After a task has run, its resulting instance dictionary is stored in the workflow's **StreamShared** object under the task id. A dependent task retrieves the instance sets of its predecessor tasks from this shared object. This gives every task a well-defined input while still allowing the workflow to coordinate parallel branches.

**Control instances.** :class:`~mlpro.bf.streams.basics.InstanceControl` subclasses carry in-band
messages. Send each control in its own singleton packet, for example
``workflow.run(p_instances={message.id: (InstTypeNew, message)})``.
Controls are immutable messages. :meth:`~mlpro.bf.streams.basics.InstanceControl.copy` returns the
same object. The scheduled task wrapper inspects the first entry and passes a control to
:meth:`~mlpro.bf.streams.basics.StreamTask._process_ctrl_instance`. The default hook does nothing.
The task publishes the original instance before completion, and it continues through the same
successor routes, including joins. Controls bypass ordinary processing, adaptation, view selection
and data plotting. :class:`~mlpro.bf.streams.basics.InstanceEOS` redraws pending data on
initialized figures without passing the message to a data plot. This contract works with or
without visualization. Do not mix controls with observations.

Stream workflows
----------------

Use the master or individual plot settings to configure eligible 2D and 3D observation fading.
The effect uses retained display data and leaves workflow packet execution synchronous.
See :ref:`DataPlotting` for ownership and live controls.

A **StreamWorkflow** combines StreamTasks through predecessor relations. It is built on MLPro-BF-MT's Workflow abstraction, so the dependency graph also determines which branches may be processed independently.

For example:

``t1 -> t2a --+``

``  \-> t2b --+-> t3``

can be configured with task objects rather than by manually moving data between functions:

.. code-block:: python

    from mlpro.bf.streams import StreamWorkflow

    workflow = StreamWorkflow(p_name='DSP Workflow')

    workflow.add_task(p_task=t1)
    workflow.add_task(p_task=t2a, p_pred_tasks=[t1])
    workflow.add_task(p_task=t2b, p_pred_tasks=[t1])
    workflow.add_task(p_task=t3, p_pred_tasks=[t2a, t2b])

When an external instance dictionary starts a new workflow cycle, the workflow resets its shared instance state and executes the tasks according to these dependencies. Tasks therefore focus on their processing function while the workflow handles routing, synchronization, and shared results.

**Range of asynchronicity.** StreamTask and StreamWorkflow inherit MLPro's multitasking concepts. Their ``p_range_max`` setting controls the permitted execution range, from synchronous execution to thread- or process-based execution where supported. DSP pipelines can therefore retain the same logical task graph while adapting execution to the application environment.

**Interactive execution.** A visual workflow running synchronously on the GUI thread with a
usable MLPro toolbar on the Qt master opens paused. Select ``p_range_max=Range.C_RANGE_NONE`` when constructing
the workflow for this mode. Arrange the master, task and helper windows before selecting
the **Play/Pause** toolbar action or **Step Forward**. One step admits one complete call to
:meth:`~mlpro.bf.streams.basics.StreamWorkflow.run` and counts it after the successors finish.
A batch counts as one packet even when tasks add or remove instances. The selector offers 1,
10, 100 and 1000 and accepts a positive integer. An edit changes the budget for the next Step
request and is restored on restart. The native Play/Pause action displays the action available
in the current state. Step Forward is available while paused. Pause applies before the next
dispatch. End wakes a paused workflow, finishes any admitted packet and terminates the scenario at
its regular boundary.

The same GUI-thread commands are available through
:meth:`~mlpro.bf.streams.basics.StreamWorkflow.play`,
:meth:`~mlpro.bf.streams.basics.StreamWorkflow.pause`,
:meth:`~mlpro.bf.streams.basics.StreamWorkflow.step` and
:meth:`~mlpro.bf.streams.basics.StreamWorkflow.end`. Use them from GUI callbacks once the controls
are active. ``p_show_controls``, ``p_start_paused`` and ``p_wait_at_end`` default to true,
and ``p_step_size`` defaults to one. Headless runs, asynchronous workflows and workflows with
hidden or unavailable controls do not wait for interactive admission. Active visualization
can still pace automatic draws through the generic ``Plottable`` FPS limit.

Stream scenarios
----------------

A **StreamScenario** is the orchestration layer that combines one Stream and one StreamWorkflow. Custom scenarios implement ``_setup()`` and return both objects:

.. code-block:: python

    from mlpro.bf import Mode
    from mlpro.bf.streams import StreamScenario, StreamWorkflow
    from mlpro.bf.streams.streams import StreamProviderMLPro

    class MyScenario(StreamScenario):

        def _setup(self, p_mode, p_visualize, p_logging):
            provider = StreamProviderMLPro(p_logging=p_logging)
            stream = provider.get_stream_list()[0]

            workflow = StreamWorkflow(
                p_name='My Workflow',
                p_visualize=p_visualize,
                p_logging=p_logging
            )

            return stream, workflow

During execution the scenario repeatedly performs the same cycle:

``get next Instance -> mark as new -> run StreamWorkflow -> update visualization -> next cycle``

At natural exhaustion the scenario delivers one :class:`~mlpro.bf.streams.basics.InstanceEOS`
per iterator reset, including an empty stream. Early End and cycle limits emit no EOS. EOS carries
its meaning in its type and is delivered without an ordinary admission or step. Initialized
task and master figures draw any pending changes and service events, even when controls or
final waiting are disabled. The workflow also checks event-driven helpers outside the
packet graph. This redraw bypasses the step rate and refresh ceiling and preserves the
automatic draw timestamp and camera position. Clean figures need no redraw.
Active recordings, including those on independent task and helper figures, are finalized after
the last eligible draw and before optional inspection. Early End finishes admitted work before
finalizing its recordings.

With the Qt status bar enabled, a workflow figure counts ordinary new entries admitted at workflow input. A task with its own figure counts entries at its resolved task input.
Tasks sharing the workflow figure do not count their downstream deliveries again. Obsolete
entries and control packets, including end of stream, do not increase the count.
Updates counts every admitted Plottable update call, including delegated calls, even when the
step rate or pending-change check skips a draw. Comparing Updates with Instances shows plotting activity
for the processed input volume. Instances is shown only on stream figures. Status values are
published at completed refreshes. A refresh during processing shows the latest credited input. Frames counts completed on-screen
refreshes, including independent redraws.
The status bar also shows the rolling refresh rate over up to 25 intervals.
Pause freezes the rate. Play or a new Step starts a fresh measurement window, and
synchronous recording contributes to the measured intervals. Pause suspends recording frame
submission, and Step captures only eligible refreshes produced by the admitted work.

With ``p_wait_at_end=True`` and eligible Qt controls, the plots stay open after the final
redraw for inspection, native navigation, live settings and Save. Press **End** to return
from the scenario.
End returns from the scenario with the final figure still available for inspection.

**Visualization and helpers.** StreamTask and StreamWorkflow provide default 2D, 3D, and nD visualization for numeric feature data. The current stream subsystem also provides **StreamHelper** and **StreamTaskHelper** as extension points for additional task-related visualization or event-driven helper functionality without putting that logic into the processing task itself.

The complete executable architecture example is available in :ref:`Howto BF-STREAMS-102 <Howto BF STREAMS 102>`.


**Cross Reference**
    + :ref:`Howto BF-STREAMS-102: Tasks, Workflows and Stream Scenarios <Howto BF STREAMS 102>`
    + :ref:`BF-MT - Multitasking <target_bf_mt>`
    + :ref:`API Reference: Streams <target_ap_bf_streams>`
