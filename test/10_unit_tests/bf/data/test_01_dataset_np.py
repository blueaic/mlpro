# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Module  : test_01_dataset_np.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-17  0.0.0     DA       Creation and dimension metadata tests
# --------------------------------------------------------------------------------------------------

"""
Ver. 0.0.0 (2026-12-17)

Unit tests for NumPy-based data sets.
"""


# 3rd party imports
import numpy as np
import pytest

# MLPro imports
from mlpro.bf.data import DataSet, DataSetNP
from mlpro.bf.math import Set



# Public API
__all__ = []



# --------------------------------------------------------------------------------------------------
def test_dataset_np_labeled():

    # 1 Create a labeled data set without copying the arrays
    features = np.array([[1.0, 2.0], [3.0, 4.0]])
    labels   = np.array([0, 1], dtype=np.int32)
    fset     = Set()
    lset     = Set()
    data     = DataSetNP( feature_values = features,
                          label_values = labels,
                          p_feature_set = fset,
                          p_label_set = lset )


    # 2 Verify storage identity and inherited access
    assert isinstance(data, DataSet)
    assert data.feature_values is features
    assert data.label_values is labels
    assert data.feature_set is fset
    assert data.label_set is lset
    np.testing.assert_array_equal(data[0].feature_values, features[0])
    assert data[0].label_values == labels[0]
    assert [point.label_values for point in data] == [0, 1]


# --------------------------------------------------------------------------------------------------
def test_dataset_np_unlabeled():

    data = DataSetNP(feature_values=np.zeros((2, 3)), p_feature_set=Set())
    assert data.label_values is None
    assert data.label_set is None
    assert all(point.label_values is None for point in data)


# --------------------------------------------------------------------------------------------------
def test_dataset_np_mismatched_labels():

    data = DataSetNP(np.zeros((2, 3)), np.zeros(1), p_feature_set=Set())
    with pytest.raises(ValueError):
        list(data)


# --------------------------------------------------------------------------------------------------
def test_dataset_np_empty():

    data = DataSetNP(np.empty((0, 3)), np.empty((0, 1)), p_feature_set=Set())
    assert list(data) == []
