Usage
---------

Convert lists to ASCII tables
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code:: py

    from table2ascii import table2ascii

    output = table2ascii(
        header=["#", "G", "H", "R", "S"],
        body=[["1", "30", "40", "35", "30"], ["2", "30", "40", "35", "30"]],
        footer=["SUM", "130", "140", "135", "130"],
    )

    print(output)

    """
    ╔═════════════════════════════╗
    ║  #     G     H     R     S  ║
    ╟─────────────────────────────╢
    ║  1    30    40    35    30  ║
    ║  2    30    40    35    30  ║
    ╟─────────────────────────────╢
    ║ SUM   130   140   135   130 ║
    ╚═════════════════════════════╝
    """

Set first or last column headings
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code:: py

    from table2ascii import table2ascii

    output = table2ascii(
        body=[["Assignment", "30", "40", "35", "30"], ["Bonus", "10", "20", "5", "10"]],
        first_col_heading=True,
    )

    print(output)

    """
    ╔════════════╦═══════════════════╗
    ║ Assignment ║ 30   40   35   30 ║
    ║    Bonus   ║ 10   20    5   10 ║
    ╚════════════╩═══════════════════╝
    """

Set column widths and alignments
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code:: py

    from table2ascii import table2ascii, Alignment

    output = table2ascii(
        header=["Product", "Category", "Price", "Rating"],
        body=[
            ["Milk", "Dairy", "$2.99", "6.283"],
            ["Cheese", "Dairy", "$10.99", "8.2"],
            ["Apples", "Produce", "$0.99", "10.00"],
        ],
        column_widths=[12, 12, 12, 12],
        alignments=[Alignment.LEFT, Alignment.CENTER, Alignment.RIGHT, Alignment.DECIMAL],
    )

    print(output)

    """
    ╔═══════════════════════════════════════════════════╗
    ║ Product       Category         Price     Rating   ║
    ╟───────────────────────────────────────────────────╢
    ║ Milk           Dairy           $2.99      6.283   ║
    ║ Cheese         Dairy          $10.99      8.2     ║
    ║ Apples        Produce          $0.99     10.00    ║
    ╚═══════════════════════════════════════════════════╝
    """

Use a preset style
~~~~~~~~~~~~~~~~~~

.. code:: py

    from table2ascii import table2ascii, Alignment, PresetStyle

    output = table2ascii(
        header=["First", "Second", "Third", "Fourth"],
        body=[["10", "30", "40", "35"], ["20", "10", "20", "5"]],
        column_widths=[10, 10, 10, 10],
        style=PresetStyle.ascii_box
    )

    print(output)

    """
    +----------+----------+----------+----------+
    |  First   |  Second  |  Third   |  Fourth  |
    +----------+----------+----------+----------+
    |    10    |    30    |    40    |    35    |
    +----------+----------+----------+----------+
    |    20    |    10    |    20    |    5     |
    +----------+----------+----------+----------+
    """

    output = table2ascii(
        header=["First", "Second", "Third", "Fourth"],
        body=[["10", "30", "40", "35"], ["20", "10", "20", "5"]],
        style=PresetStyle.plain,
        cell_padding=0,
        alignments=Alignment.LEFT,
    )

    print(output)

    """
    First Second Third Fourth
    10    30     40    35
    20    10     20    5
    """

Define a custom style
~~~~~~~~~~~~~~~~~~~~~

Check :ref:`TableStyle` for more info.

.. code:: py

    from table2ascii import table2ascii, TableStyle

    my_style = TableStyle.from_string("*-..*||:+-+:+     *''*")

    output = table2ascii(
        header=["First", "Second", "Third"],
        body=[["10", "30", "40"], ["20", "10", "20"], ["30", "20", "30"]],
        style=my_style,
    )

    print(output)

    """
    *-------.--------.-------*
    | First : Second : Third |
    +-------:--------:-------+
    |  10   :   30   :  40   |
    |  20   :   10   :  20   |
    |  30   :   20   :  30   |
    *-------'--------'-------*
    """

Merge adjacent cells
~~~~~~~~~~~~~~~~~~~~

Check :ref:`Merge` for more info.

.. code:: py

    from table2ascii import table2ascii, Merge, PresetStyle

    output = table2ascii(
        header=["#", "G", "Merge", Merge.LEFT, "S"],
        body=[
            [1, 5, 6, 200, Merge.LEFT],
            [2, "E", "Long cell", Merge.LEFT, Merge.LEFT],
            ["Bonus", Merge.LEFT, Merge.LEFT, "F", "G"],
        ],
        footer=["SUM", "100", "200", Merge.LEFT, "300"],
        style=PresetStyle.double_thin_box,
        first_col_heading=True,
    )

    print(output)

    """
    ╔═════╦═════╤═══════╤═════╗
    ║  #  ║  G  │ Merge │  S  ║
    ╠═════╬═════╪═══╤═══╧═════╣
    ║  1  ║  5  │ 6 │   200   ║
    ╟─────╫─────┼───┴─────────╢
    ║  2  ║  E  │  Long cell  ║
    ╟─────╨─────┴───┬───┬─────╢
    ║     Bonus     │ F │  G  ║
    ╠═════╦═════╤═══╧═══╪═════╣
    ║ SUM ║ 100 │  200  │ 300 ║
    ╚═════╩═════╧═══════╧═════╝
    """

Use :attr:`~table2ascii.Merge.UP` to continue a cell into the following row:

.. code:: py

    from table2ascii import table2ascii, Merge, PresetStyle

    output = table2ascii(
        header=["Category", "Product", "Price"],
        body=[
            ["Dairy", "Milk", "$2.99"],
            [Merge.UP, "Cheese", "$4.99"],
            ["Produce", "Apples", "$1.99"],
        ],
        style=PresetStyle.ascii_box,
    )

    print(output)

    """
    +----------+---------+-------+
    | Category | Product | Price |
    +----------+---------+-------+
    |  Dairy   |  Milk   | $2.99 |
    |          +---------+-------+
    |          | Cheese  | $4.99 |
    +----------+---------+-------+
    | Produce  | Apples  | $1.99 |
    +----------+---------+-------+
    """

Combine :attr:`~table2ascii.Merge.LEFT` and :attr:`~table2ascii.Merge.UP` to create a rectangular merged cell.
The row below must continue the entire width of the cell above. Start with
:attr:`~table2ascii.Merge.UP`, then use either :attr:`~table2ascii.Merge.LEFT` or :attr:`~table2ascii.Merge.UP` for the remaining
columns. Invalid merges raise :class:`~table2ascii.InvalidMergeError` with zero-based
row and column indices; the row index includes the header and footer when present.
Wrapped text can flow across row separators:

.. code:: py

    from table2ascii import table2ascii, Merge, PresetStyle

    output = table2ascii(
        header=["Name", "Price", "Category", "Stock"],
        body=[
            ["Milk", "$2.99", "This rectangle intentionally left blank", Merge.LEFT],
            [Merge.UP, "$2.50", Merge.UP, Merge.LEFT],
        ],
        footer=["Description", "Milk is a nutritious beverage", Merge.LEFT, Merge.LEFT],
        style=PresetStyle.ascii_box,
    )

    print(output)

    """
    +-------------+-------+----------+-------+
    |    Name     | Price | Category | Stock |
    +-------------+-------+----------+-------+
    |    Milk     | $2.99 |  This rectangle  |
    |             +-------+  intentionally   |
    |             | $2.50 |    left blank    |
    +-------------+-------+------------------+
    | Description |   Milk is a nutritious   |
    |             |         beverage         |
    +-------------+--------------------------+
    """
