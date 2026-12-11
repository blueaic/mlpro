# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : test.howtos.bf.streams
# -- Module  : howto_bf_streams_103_interactive_plotting.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-07  1.0.0     DA       Demonstrate interactive stream plots with Qt
# -- 2026-12-08  1.1.0     DA       Demonstrate restored settings and native workflow actions
# -- 2026-12-09  1.2.0     DA       Demonstrate figure recording and status metrics
# -- 2026-12-10  1.2.1     DA       Explain fixed framing, mode settings and the five status metrics
# --------------------------------------------------------------------------------------------------

"""
Ver. 1.2.1 (2026-12-10)

Explore a finite stream with a 3D master plot and a separate history window.

Open Plot settings on either MLPro toolbar. Choose canvas framing in Appearance, then
enable recording and choose a resolution in Video Recording. Click Record,
choose a destination, then Play or Step through the source. Stop saves that figure, and natural
exhaustion finishes both figures after their final refresh. The status bar shows processed
instances, plot updates, visible refreshes, rolling FPS and refresh ratio.
Configure marker fading and other view-specific settings before the first observation.
Restart to inspect restored preferences.
"""

# 3rd party imports
import numpy as np

# MLPro imports
from mlpro.bf.math import Element, ESpace
from mlpro.bf.mt import Range
from mlpro.bf.ops import Mode
from mlpro.bf.plot import PlotSettings
from mlpro.bf.streams import Feature, Instance, Stream, StreamScenario, StreamTask, StreamWorkflow
from mlpro.bf.various import Log


# Public API
__all__ = []



# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class SampleStream(Stream):
    """
    Yield a seeded 3D trajectory with 160 samples.
    """


# --------------------------------------------------------------------------------------------------
    def _reset(self) -> None:
        """
        Construct the feature space for the example.
        """

        # 1. Set up the three coordinates and deterministic offsets.
        self._space = ESpace()
        for name in ('X', 'Y', 'Z'):
            self._space.add_dim(
                Feature(
                    p_name_short=name, p_base_set=Feature.C_BASE_SET_R, p_logging=Log.C_LOG_NOTHING
                )
            )

        self._noise = np.random.default_rng(seed=25).normal(scale=0.07, size=(160, 3))


# --------------------------------------------------------------------------------------------------
    def _get_next(self) -> Instance:
        """
        Return the next point on the trajectory.
        """

        # 1. Use the original sample index to define the trajectory.
        index = self._next_inst_id
        angle = index * 0.12
        values = np.array([np.cos(angle), np.sin(angle), angle / 7]) + self._noise[index]
        element = Element(p_set=self._space)
        element.set_values(p_values=values)
        return Instance(p_feature_data=element)





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class PlotScenario(StreamScenario):
    """
    Show the same observations in a 3D view and a separate history window.
    """


# --------------------------------------------------------------------------------------------------
    def _setup(self, p_mode, p_visualize: bool, p_logging):
        """
        Configure the synchronous workflow and its two visible views.

        Parameters
        ----------
        p_mode
            Scenario operating mode.
        p_visualize : bool
            Whether to display the two windows.
        p_logging
            Scenario logging level.

        Returns
        -------
        tuple
            Finite source and configured workflow.
        """

        # 1. Configure the 3D master with a slight rotation on each automatic draw.
        workflow = StreamWorkflow(
            p_name='Trajectory · 3D',
            p_range_max=Range.C_RANGE_NONE,
            p_visualize=p_visualize,
            p_logging=p_logging,
        )
        workflow.set_plot_settings(
            p_plot_settings=PlotSettings(
                p_view=PlotSettings.C_VIEW_3D,
                p_view_autoselect=False,
                p_dark_mode=True,
                p_3d_auto_rotate_azim=1.5,
                p_video_fps=30,
                p_force_fg=False,
            )
        )

        # 2. Add a separate history window with independent appearance and display history.
        history = StreamTask(
            p_name='Trajectory · History', p_visualize=p_visualize, p_logging=p_logging
        )
        history.set_plot_settings(
            p_plot_settings=PlotSettings(
                p_view=PlotSettings.C_VIEW_ND,
                p_view_autoselect=False,
                p_plot_horizon=60,
                p_force_fg=False,
            )
        )
        workflow.add_task(p_task=history)
        return SampleStream(p_num_instances=160, p_logging=p_logging), workflow


# --------------------------------------------------------------------------------------------------
def build_demo(p_visualize: bool) -> PlotScenario:
    """
    Create a reset trajectory scenario.

    Parameters
    ----------
    p_visualize : bool
        Whether to use the interactive windows.

    Returns
    -------
    PlotScenario
        Ready-to-run example.
    """

    # 1. Use a short cycle limit only for headless example discovery.
    scenario = PlotScenario(
        p_mode=Mode.C_MODE_SIM,
        p_visualize=p_visualize,
        p_cycle_limit=0 if p_visualize else 3,
        p_logging=Log.C_LOG_NOTHING,
    )
    scenario.reset(p_seed=25)
    return scenario


if __name__ == '__main__':
    build_demo(p_visualize=True).run()
else:
    build_demo(p_visualize=False).run()
