# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Module  : test_01_dataset_np.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-17  0.0.0     DA       Creation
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



# Public API
__all__ = []



# --------------------------------------------------------------------------------------------------
def test_dataset_np_labeled():

    # 1 Create a labeled data set without copying the arrays
    features = np.array([[1.0, 2.0], [3.0, 4.0]])
    labels   = np.array([0, 1], dtype=np.int32)
    data     = DataSetNP(feature_values=features, label_values=labels)


    # 2 Verify storage identity and inherited access
    assert isinstance(data, DataSet)
    assert data.feature_values is features
    assert data.label_values is labels
    np.testing.assert_array_equal(data[0].feature_values, features[0])
    assert data[0].label_values == labels[0]
    assert [point.label_values for point in data] == [0, 1]


# --------------------------------------------------------------------------------------------------
def test_dataset_np_unlabeled():

    data = DataSetNP(feature_values=np.zeros((2, 3)))
    assert data.label_values is None
    assert all(point.label_values is None for point in data)


# --------------------------------------------------------------------------------------------------
def test_dataset_np_mismatched_labels():

    data = DataSetNP(feature_values=np.zeros((2, 3)), label_values=np.zeros(1))
    with pytest.raises(ValueError):
        list(data)


# --------------------------------------------------------------------------------------------------
def test_dataset_np_empty():

    data = DataSetNP(feature_values=np.empty((0, 3)), label_values=np.empty((0, 1)))
    assert list(data) == []
