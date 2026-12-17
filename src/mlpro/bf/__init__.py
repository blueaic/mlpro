"""
Provide the common foundations of MLPro.

Basic Functions supplies logging, data management, plotting and computation. Its shared models
support mathematical operations, streams, systems, control and machine learning.
"""

from .various import Log, TStampType
from .ops import Mode
from .exceptions import ParamError, Error, ImplementationError
from .plot import PlotSettings



# Public API
__all__ = [
    'Log',
    'TStampType',
    'Mode',
    'PlotSettings',
    'ParamError',
    'Error',
    'ImplementationError',
]
