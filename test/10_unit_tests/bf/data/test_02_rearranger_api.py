# --------------------------------------------------------------------------------------------------
# -- Project : MLPro - The integrative middleware framework for standardized machine learning
# -- Module  : test_02_rearranger_api.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-17  0.0.0     DA       Creation
# --------------------------------------------------------------------------------------------------

"""
Ver. 0.0.0 (2026-12-17)

Unit tests for the reusable rearrangement parameter interface.
"""


# 3rd party imports
import pytest

# MLPro imports
from mlpro.bf.data import RearrangerAPI
from mlpro.bf.exceptions import ParamError
from mlpro.bf.math import Dimension
from mlpro.bf.streams.tasks import Rearranger
from mlpro.bf.various import Log



# Public API
__all__ = []



# --------------------------------------------------------------------------------------------------
def test_rearranger_api_mapping():

    # 1 Preserve the source groups and their ordering
    features = [('F', [Dimension(p_name_short='x')])]
    labels   = [('F', [Dimension(p_name_short='y')])]
    api      = RearrangerAPI(p_features_new=features, p_labels_new=labels)

    assert api._features_new is features
    assert api._labels_new is labels


# --------------------------------------------------------------------------------------------------
def test_rearranger_api_defaults():

    # 1 Keep default mappings independent
    first  = RearrangerAPI()
    second = RearrangerAPI()

    assert first._features_new == first._labels_new == []
    assert first._features_new is not first._labels_new
    assert first._features_new is not second._features_new
    assert first._labels_new is not second._labels_new


# --------------------------------------------------------------------------------------------------
def test_stream_rearranger_api():

    # 1 Verify that the stream task retains its existing configuration contract
    features = [('F', [Dimension(p_name_short='x')])]
    task = Rearranger(p_features_new=features, p_logging=Log.C_LOG_NOTHING)

    assert isinstance(task, RearrangerAPI)
    assert task._features_new is features
    assert task._labels_new == []

    with pytest.raises(ParamError):
        Rearranger(p_logging=Log.C_LOG_NOTHING)
