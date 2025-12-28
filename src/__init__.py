"""
PySpark and GraphFrames demonstration package.

This package provides utilities for:
- Generating synthetic graph datasets
- Loading and manipulating GraphFrames
- Visualizing graph analytics results
"""

__version__ = "1.0.0"
__author__ = "GraphFrames Demo"

from . import data_generator
from . import graph_utils
from . import visualization

__all__ = ["data_generator", "graph_utils", "visualization"]
