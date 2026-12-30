from enum import Enum


class Merge(Enum):
    """Enum for merging table cells

    Using :attr:`Merge.LEFT` in a table cell will merge the cell it is used in
    with the cell to its left. Use :attr:`Merge.UP` to continue the cell
    above into the next row. To continue a cell spanning several columns,
    use :attr:`Merge.UP` in its first column and either :attr:`Merge.UP`
    or :attr:`Merge.LEFT` in the remaining columns. Text flows from top
    to bottom, including across visible row separators. Using :attr:`Merge.UP`
    in the first row or changing the width of the cell above raises
    :class:`~table2ascii.InvalidMergeError`.

    In the case that the contents of the merged cell are longer than the
    combined widths of the unmerged cells in the rows above and below,
    the merged cell will be wrapped onto multiple lines. The ``column_widths``
    option can be used to control the widths of the unmerged cells.

    Example::

        from table2ascii import Merge, PresetStyle, table2ascii

        table2ascii(
            header=["Name", "Price", "Category", "Stock"],
            body=[["Milk", "$2.99", "N/A", Merge.LEFT]],
            footer=["Description", "Milk is a nutritious beverage", Merge.LEFT, Merge.LEFT],
            style=PresetStyle.double_box,
        )

        \"\"\"
        ╔═════════════╦═══════╦══════════╦═══════╗
        ║    Name     ║ Price ║ Category ║ Stock ║
        ╠═════════════╬═══════╬══════════╩═══════╣
        ║    Milk     ║ $2.99 ║       N/A        ║
        ╠═════════════╬═══════╩══════════════════╣
        ║ Description ║   Milk is a nutritious   ║
        ║             ║         beverage         ║
        ╚═════════════╩══════════════════════════╝
        \"\"\"

    .. versionadded:: 1.0.0

    .. versionadded:: 1.3.0
        :attr:`Merge.UP` was added.
    """

    LEFT = 0
    UP = 1

    def __str__(self) -> str:
        return ""
