.. _target_api_bf_plot:

BF-PLOT - Plotting and Visualization
====================================

See :ref:`DataPlotting` for backend selection, figure ownership, independent axes and grids,
camera controls, live toolbar settings, canvas layers, 3D image planes, and data marker styles.
Settings persistence follows figure, axes and data plot ownership. Canvas images are opt-in.
3D image-plane resolution defaults to 100 cells on the longest raster edge and accepts 1–1000. Base 3D stream observations use one native scatter for both fading states. The host's ``p_max_fps`` sets the minimum
interval between automatic draw starts after the step-rate and pending-change checks. An
eligible draw waits for the remaining interval rather than being dropped. The limit is a
non-negative integer (default 25; zero disables pacing). The visible history of 2D, 3D
and ND stream plots is controlled by ``p_plot_horizon``, independently of retained data
limited by ``p_data_horizon``.

.. image:: images/MLPro-BF-Plot_class_diagram.drawio.png
   :scale: 50%
   
.. automodule:: mlpro.bf.plot.basics
   :members:
   :undoc-members:
   :private-members:
   :show-inheritance:

.. automodule:: mlpro.bf.plot.backends.basics
   :members:
   :undoc-members:
   :private-members:
   :show-inheritance:

.. automodule:: mlpro.bf.plot.backends.qtagg
   :members:
   :undoc-members:
   :private-members:
   :show-inheritance:
   
.. automodule:: mlpro.bf.plot.backends.tkagg
   :members:
   :undoc-members:
   :private-members:
   :show-inheritance:

.. automodule:: mlpro.bf.plot.dataplotting
   :members:
   :undoc-members:
   :private-members:
   :show-inheritance:   