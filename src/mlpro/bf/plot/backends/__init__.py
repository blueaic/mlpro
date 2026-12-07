"""
Adapt native Matplotlib windows to MLPro plotting.

Backend adapters handle window geometry and foreground behavior. The Qt adapter also supports
live settings and interactive stream workflow controls.
"""

from .basics import *
from .tkagg import *
from .qtagg import *
