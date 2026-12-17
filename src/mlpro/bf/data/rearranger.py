# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : mlpro.bf.data
# -- Module  : rearranger.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-17  0.0.0     DA       Creation of the rearrangement parameter API
# --------------------------------------------------------------------------------------------------

"""
Ver. 0.0.0 (2026-12-17)

This module provides a common parameter interface for rearranging feature and label dimensions.
"""


# MLPro imports
from mlpro.bf.math import Dimension



# Public API
__all__ = [ 'RearrangerAPI' ]



# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class RearrangerAPI:
    """
    Defines the configuration of a feature and label dimension rearrangement.

    Parameters
    ----------
    p_features_new : list[tuple[str, list[Dimension]]] | None, optional
        Ordered groups of dimensions for the resulting feature space. Each group consists of
        a source identifier ('F' for features or 'L' for labels) and a list of dimensions.
        Defaults to None, representing an empty mapping.
    p_labels_new : list[tuple[str, list[Dimension]]] | None, optional
        Ordered groups of dimensions for the resulting label space, using the same syntax.
        Defaults to None, representing an empty mapping.

    Notes
    -----
    Consumers define the meaning of an empty mapping and implement the actual rearrangement.
    """

# --------------------------------------------------------------------------------------------------
    def __init__( self,
                  p_features_new : list[tuple[str, list[Dimension]]] | None = None,
                  p_labels_new : list[tuple[str, list[Dimension]]] | None = None ) -> None:

        # 1 Retain the requested dimension mappings
        self._features_new = [] if p_features_new is None else p_features_new
        self._labels_new   = [] if p_labels_new is None else p_labels_new
