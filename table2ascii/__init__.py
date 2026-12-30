"""
table2ascii - Library for converting 2D Python lists to fancy ASCII/Unicode tables
"""

from importlib import metadata

from .alignment import Alignment
from .annotations import SupportsStr
from .exceptions import (
    AlignmentCountMismatchError,
    BodyColumnCountMismatchError,
    ColumnCountMismatchError,
    ColumnWidthsCountMismatchError,
    ColumnWidthTooSmallError,
    FooterColumnCountMismatchError,
    InvalidAlignmentError,
    InvalidCellPaddingError,
    InvalidColumnWidthError,
    InvalidMergeError,
    MergeUpExceedsCellError,
    MergeUpPartialCellError,
    MergeUpWithoutRowAboveError,
    Table2AsciiError,
    TableOptionError,
    TableStyleTooLongError,
    TableStyleTooShortWarning,
)
from .merge import Merge
from .preset_style import PresetStyle
from .table_style import TableStyle
from .table_to_ascii import table2ascii

__version__ = metadata.version(__name__)

__all__ = [
    "Alignment",
    "Merge",
    "PresetStyle",
    "TableStyle",
    "table2ascii",
    "AlignmentCountMismatchError",
    "BodyColumnCountMismatchError",
    "ColumnCountMismatchError",
    "ColumnWidthsCountMismatchError",
    "ColumnWidthTooSmallError",
    "FooterColumnCountMismatchError",
    "InvalidAlignmentError",
    "InvalidCellPaddingError",
    "InvalidColumnWidthError",
    "InvalidMergeError",
    "MergeUpExceedsCellError",
    "MergeUpPartialCellError",
    "MergeUpWithoutRowAboveError",
    "Table2AsciiError",
    "TableOptionError",
    "TableStyleTooLongError",
    "TableStyleTooShortWarning",
    "SupportsStr",
]
