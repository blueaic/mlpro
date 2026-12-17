# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Module  : test_01_dataset_np.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-17  0.0.0     DA       Creation and data set constructor tests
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
    data     = DataSetNP( p_feature_set = fset,
                          p_feature_values = features,
                          p_label_set = lset,
                          p_label_values = labels )


    # 2 Verify storage identity and inherited access
    assert isinstance(data, DataSet)
    assert data.p_feature_values is features
    assert data.p_label_values is labels
    assert data.p_feature_set is fset
    assert data.p_label_set is lset
    np.testing.assert_array_equal(data[0].feature_values, features[0])
    assert data[0].label_values == labels[0]
    assert [point.label_values for point in data] == [0, 1]


# --------------------------------------------------------------------------------------------------
def test_dataset_np_unlabeled():

    data = DataSetNP(p_feature_set=Set(), p_feature_values=np.zeros((2, 3)))
    assert data.p_label_values is None
    assert data.p_label_set is None
    assert all(point.label_values is None for point in data)


# --------------------------------------------------------------------------------------------------
def test_dataset_np_mismatched_labels():

    data = DataSetNP(Set(), np.zeros((2, 3)), None, np.zeros(1))
    with pytest.raises(ValueError):
        list(data)


# --------------------------------------------------------------------------------------------------
def test_dataset_np_empty():

    data = DataSetNP(Set(), np.empty((0, 3)), None, np.empty((0, 1)))
    assert list(data) == []


# --------------------------------------------------------------------------------------------------
def test_dataset_constructor_order():

    # 1 Verify the shared positional constructor contract
    fset = Set()
    lset = Set()
    features = [[1, 2]]
    labels = [0]
    data = DataSet(fset, features, lset, labels)
    assert data.p_feature_set is fset
    assert data.p_feature_values is features
    assert data.p_label_set is lset
    assert data.p_label_values is labels
    assert data[0].feature_values is features[0]

    data_np = DataSetNP(fset, np.array(features), lset, np.array(labels))
    assert data_np.p_feature_set is fset
    assert data_np.p_label_set is lset
    np.testing.assert_array_equal(data_np.p_feature_values, features)
    np.testing.assert_array_equal(data_np.p_label_values, labels)
