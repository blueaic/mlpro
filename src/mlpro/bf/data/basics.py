# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : mlpro.bf.data
# -- Module  : basics.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-14  1.0.0     DA       Creation of DataPoint and DataSet
# --------------------------------------------------------------------------------------------------

"""
Ver. 1.0.0 (2026-12-14)

This module provides elementary data structures for machine learning.
"""


# Python imports
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any



# Public API
__all__ = ['DataPoint', 'DataSet']





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
@dataclass
class DataPoint:
    """
    Represent a point in the feature space with an optional associated point in the label space.

    Parameters
    ----------
    feature_values : Any
        Point in the feature space, represented by an arbitrary data object.
    label_values : Any, optional
        Associated point in the label space, represented by an arbitrary data object.
        Defaults to None.
    """

    feature_values: Any
    label_values: Any = None





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
@dataclass
class DataSet:
    """
    Represent a collection of data points by separate feature and label iterables.

    Parameters
    ----------
    feature_values : Iterable
        Iterable yielding one point in the feature space at a time.
    label_values : Iterable or None, optional
        Iterable yielding corresponding points in the label space. If supplied, it must
        have the same cardinality and iteration order as feature_values. Defaults to None.

    Notes
    -----
    One-shot iterators are consumed during iteration and cannot be replayed automatically.
    """

    feature_values: Iterable
    label_values: Iterable | None = None


# --------------------------------------------------------------------------------------------------
    def __iter__(self) -> Iterator[DataPoint]:
        """
        Iterate over the data points without materializing the underlying data.

        Returns
        -------
        Iterator[DataPoint]
            Iterator yielding individual data points on demand.

        Raises
        ------
        ValueError
            If the supplied feature and label iterables differ in length.
        """

        # 1. Yield unlabeled data points.
        if self.label_values is None:
            for features in self.feature_values:
                yield DataPoint(feature_values=features)


        else:
            # 2. Yield paired data points and detect mismatched cardinalities.
            for features, labels in zip(self.feature_values, self.label_values, strict=True):
                yield DataPoint(feature_values=features, label_values=labels)
