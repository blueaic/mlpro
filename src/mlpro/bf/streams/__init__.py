"""
Process data streams with task graphs and executable scenarios.

Instances carry observations or singleton control messages through predecessor and successor
relationships. Scenarios connect a source with a workflow and signal natural exhaustion.
Synchronous Qt workflows can be controlled packet by packet.
"""

from .basics import *
