## -------------------------------------------------------------------------------------------------
## -- Project : MLPro - The integrative middleware framework for standardized machine learning
## -- Package : mlpro.bf.data
## -- Module  : basics.py
## -------------------------------------------------------------------------------------------------
## -- History :
## -- yyyy-mm-dd  Ver.      Auth.    Description
## -- 2026-12-14  1.0.0     DA       Creation of DataPoint and DataSet
## -------------------------------------------------------------------------------------------------

"""
Ver. 1.0.0 (2026-12-14)

This module provides elementary data structures for machine learning.
"""


from dataclasses import dataclass
from collections.abc import Iterable, Iterator
from typing import Any



# Export list for public API
__all__ = [ 'DataPoint',
            'DataSet' ]




## -------------------------------------------------------------------------------------------------
## -------------------------------------------------------------------------------------------------
@dataclass
class DataPoint:
    """
    A point in the feature space with an optional associated point in the label space.
    Both points may have arbitrary data representations.
    """

    feature_values : Any
    label_values   : Any = None




## -------------------------------------------------------------------------------------------------
## -------------------------------------------------------------------------------------------------
@dataclass
class DataSet:
    """
    A collection of data points represented by separate iterables of feature and label values.

    Each iterable must yield one point at a time. If labels are supplied, both iterables
    must have equal cardinality and their points must correspond by iteration order.
    One-shot iterators are consumed during iteration and cannot be replayed automatically.
    """

    feature_values : Iterable
    label_values   : Iterable | None = None


## -------------------------------------------------------------------------------------------------
    def __iter__(self) -> Iterator[DataPoint]:
        """
        Yield data points lazily without materializing the underlying data.
        Raise ValueError if the supplied feature and label iterables differ in length.
        """

        if self.label_values is None:
            for features in self.feature_values:
                yield DataPoint(feature_values=features)

        else:
            for features, labels in zip(self.feature_values, self.label_values, strict=True):
                yield DataPoint(feature_values=features, label_values=labels)
