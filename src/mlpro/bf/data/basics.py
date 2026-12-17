# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Package : mlpro.bf.data
# -- Module  : basics.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-14  1.0.0     DA       Creation of DataPoint and DataSet
# --                                - Support indexed access to data points
# --                                - Make DataPoint a regular base class
# -- 2026-12-15  1.1.0     DA/SNY   Add abstract data export interface with explicit file target
# -- 2026-12-17  1.2.0     DA       Add NumPy-based data set
# --------------------------------------------------------------------------------------------------

"""
Ver. 1.2.0 (2026-12-17)

This module provides elementary data structures and a data export interface for machine learning.
"""


# Python imports
from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from os import PathLike
from typing import Any, IO

# 3rd party imports
import numpy as np



# Public API
__all__ = ['DataPoint', 'DataSet', 'DataSetNP', 'DataExporter']



# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class DataPoint:
    """
    Represent a point in the feature space with an optional associated point in the label space.

    Parameters
    ----------
    p_feature_values : Any
        Point in the feature space, represented by an arbitrary data object.
    p_label_values : Any, optional
        Associated point in the label space, represented by an arbitrary data object.
        Defaults to None.
    """

# --------------------------------------------------------------------------------------------------
    def __init__(self, p_feature_values: Any, p_label_values: Any = None) -> None:

        # 1. Store the feature and optional label values.
        self.feature_values = p_feature_values
        self.label_values   = p_label_values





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
    Indexed access requires indexable feature and label containers with matching indices.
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
                yield DataPoint(p_feature_values=features)


        else:
            # 2. Yield paired data points and detect mismatched cardinalities.
            for features, labels in zip(self.feature_values, self.label_values, strict=True):
                yield DataPoint(p_feature_values=features, p_label_values=labels)


# --------------------------------------------------------------------------------------------------
    def __getitem__(self, p_index: int) -> DataPoint:
        """
        Retrieve an individual data point by index.

        Parameters
        ----------
        p_index : int
            Index of the data point in the underlying containers.

        Returns
        -------
        DataPoint
            Data point at the requested index, with optional label values.

        Raises
        ------
        TypeError
            If an underlying container does not support indexed access.
        IndexError
            If the index is outside the bounds of an underlying sequence.
        KeyError
            If an underlying mapping does not contain the requested index.
        """

        # 1. Retrieve the corresponding feature and optional label values.
        return DataPoint(
            p_feature_values=self.feature_values[p_index],
            p_label_values=None if self.label_values is None else self.label_values[p_index]
        )





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
@dataclass
class DataSetNP (DataSet):
    """
    Represent a data set using separate NumPy arrays for features and optional labels.

    Parameters
    ----------
    feature_values : np.ndarray
        Feature array whose first axis indexes the data points.
    label_values : np.ndarray | None, optional
        Label array with the same first-axis length as feature_values. Defaults to None.

    Notes
    -----
    The supplied arrays are retained without copying. Feature and label arrays may have
    different dtypes and trailing shapes. Iteration and indexed access are inherited
    from DataSet.
    """

    feature_values : np.ndarray
    label_values   : np.ndarray | None = None





# --------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------
class DataExporter (ABC):
    """
    Define an abstract interface for exporting data.

    Concrete implementations define additional export parameters, data selection,
    and supported file formats without prescribing a storage technology.
    """

# --------------------------------------------------------------------------------------------------
    @abstractmethod
    def export_file( self,
                     p_target : str | PathLike | IO,
                     *p_args,
                     **p_kwargs ) -> None:
        """
        Export data to an external destination.

        Parameters
        ----------
        p_target : str | PathLike | IO
            Destination path or writable file-like object. Implementations must not
            close file-like objects supplied by the caller.
        *p_args
            Implementation-specific positional arguments.
        **p_kwargs
            Implementation-specific keyword arguments.
        """

        pass


# --------------------------------------------------------------------------------------------------
    @abstractmethod
    def export_data(self, *p_args, **p_kwargs) -> DataSet:
        """
        Export data as a data set.

        Parameters
        ----------
        *p_args
            Implementation-specific positional arguments.
        **p_kwargs
            Implementation-specific keyword arguments.

        Returns
        -------
        DataSet
            Exported feature values and optional associated label values.
        """

        pass
