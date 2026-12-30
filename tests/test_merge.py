import pickle
from dataclasses import replace

import pytest
from wcwidth import wcswidth

from table2ascii import (
    Alignment,
    ColumnWidthTooSmallError,
    InvalidMergeError,
    Merge,
    MergeUpExceedsCellError,
    MergeUpPartialCellError,
    MergeUpWithoutRowAboveError,
    PresetStyle,
    table2ascii as t2a,
)


def test_merge_all_edges():
    text = t2a(
        header=["Header", Merge.LEFT, "A", "B"],
        body=[
            ["A", "B", "C", Merge.LEFT],
            ["D", Merge.LEFT, "E", Merge.LEFT],
            ["F", "G", "H", "I"],
            ["J", "K", "L", Merge.LEFT],
        ],
        column_widths=[4, 4, None, None],
        footer=["Footer", Merge.LEFT, "A", "B"],
        style=PresetStyle.double_thin_box,
    )
    expected = (
        "╔═════════╤═══╤═══╗\n"
        "║ Header  │ A │ B ║\n"
        "╠════╤════╪═══╧═══╣\n"
        "║ A  │ B  │   C   ║\n"
        "╟────┴────┼───────╢\n"
        "║    D    │   E   ║\n"
        "╟────┬────┼───┬───╢\n"
        "║ F  │ G  │ H │ I ║\n"
        "╟────┼────┼───┴───╢\n"
        "║ J  │ K  │   L   ║\n"
        "╠════╧════╪═══╤═══╣\n"
        "║ Footer  │ A │ B ║\n"
        "╚═════════╧═══╧═══╝"
    )
    assert text == expected


def test_merge_no_header_column():
    text = t2a(
        header=["#", "G", "Merge", Merge.LEFT, "S"],
        body=[
            [1, 5, 6, 200, Merge.LEFT],
            [2, "E", "Long cell", Merge.LEFT, Merge.LEFT],
            ["Bonus", Merge.LEFT, Merge.LEFT, "F", "G"],
        ],
        footer=["SUM", "100", "200", Merge.LEFT, "300"],
        style=PresetStyle.double_thin_box,
    )
    expected = (
        "╔═════╤═════╤═══════╤═════╗\n"
        "║  #  │  G  │ Merge │  S  ║\n"
        "╠═════╪═════╪═══╤═══╧═════╣\n"
        "║  1  │  5  │ 6 │   200   ║\n"
        "╟─────┼─────┼───┴─────────╢\n"
        "║  2  │  E  │  Long cell  ║\n"
        "╟─────┴─────┴───┬───┬─────╢\n"
        "║     Bonus     │ F │  G  ║\n"
        "╠═════╤═════╤═══╧═══╪═════╣\n"
        "║ SUM │ 100 │  200  │ 300 ║\n"
        "╚═════╧═════╧═══════╧═════╝"
    )
    assert text == expected


def test_merge_header_column():
    text = t2a(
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
    expected = (
        "╔═════╦═════╤═══════╤═════╗\n"
        "║  #  ║  G  │ Merge │  S  ║\n"
        "╠═════╬═════╪═══╤═══╧═════╣\n"
        "║  1  ║  5  │ 6 │   200   ║\n"
        "╟─────╫─────┼───┴─────────╢\n"
        "║  2  ║  E  │  Long cell  ║\n"
        "╟─────╨─────┴───┬───┬─────╢\n"
        "║     Bonus     │ F │  G  ║\n"
        "╠═════╦═════╤═══╧═══╪═════╣\n"
        "║ SUM ║ 100 │  200  │ 300 ║\n"
        "╚═════╩═════╧═══════╧═════╝"
    )
    assert text == expected


def test_merge_line_wrap():
    text = t2a(
        header=["Name", "Price", "Category", "Stock", "Sku"],
        body=[
            ["test", 443, "test", 67, "test"],
        ],
        footer=[
            "Description",
            "Long cell value that is merged and wraps to multiple lines",
            Merge.LEFT,
            Merge.LEFT,
            Merge.LEFT,
        ],
        alignments=[Alignment.LEFT] * 5,
        style=PresetStyle.double_thin_box,
    )
    expected = (
        "╔═════════════╤═══════╤══════════╤═══════╤══════╗\n"
        "║ Name        │ Price │ Category │ Stock │ Sku  ║\n"
        "╠═════════════╪═══════╪══════════╪═══════╪══════╣\n"
        "║ test        │ 443   │ test     │ 67    │ test ║\n"
        "╠═════════════╪═══════╧══════════╧═══════╧══════╣\n"
        "║ Description │ Long cell value that is merged  ║\n"
        "║             │ and wraps to multiple lines     ║\n"
        "╚═════════════╧═════════════════════════════════╝"
    )
    assert text == expected


def test_merge_line_wrap_wide_characters():
    # a merged cell containing double-width characters must be wrapped by
    # display width, not by number of characters
    text = t2a(
        header=["A", "B", "C"],
        body=[
            ["x", "y", "z"],
            ["Name", "日本語日本語日本語日本語", Merge.LEFT],
        ],
        alignments=[Alignment.LEFT] * 3,
        style=PresetStyle.ascii_box,
    )
    expected = (
        "+------+---+---+\n"
        "| A    | B | C |\n"
        "+------+---+---+\n"
        "| x    | y | z |\n"
        "+------+---+---+\n"
        "| Name | 日本  |\n"
        "|      | 語日  |\n"
        "|      | 本語  |\n"
        "|      | 日本  |\n"
        "|      | 語日  |\n"
        "|      | 本語  |\n"
        "+------+-------+"
    )
    assert text == expected
    assert len({wcswidth(line) for line in text.split("\n")}) == 1


def test_merge_compact():
    text = t2a(
        header=["Header", Merge.LEFT, "A", "B"],
        body=[
            ["A", "B", "C", Merge.LEFT],
            ["D", Merge.LEFT, "E", Merge.LEFT],
            ["F", "G", "H", "I"],
            ["J", "K", "L", Merge.LEFT],
        ],
        footer=["Footer", Merge.LEFT, "A", "B"],
        column_widths=[4, 4, None, None],
        style=PresetStyle.double_thin_compact,
        first_col_heading=True,
    )
    expected = (
        "╔═════════════════╗\n"
        "║ Header    A   B ║\n"
        "╟────╥────────────╢\n"
        "║ A  ║ B      C   ║\n"
        "║    D        E   ║\n"
        "║ F  ║ G    H   I ║\n"
        "║ J  ║ K      L   ║\n"
        "╟────╨────────────╢\n"
        "║ Footer    A   B ║\n"
        "╚═════════════════╝"
    )
    assert text == expected


def test_row_beginning_with_merge():
    text = t2a(
        header=[Merge.LEFT, "A", "B", Merge.LEFT],
        body=[
            [Merge.LEFT, "A", "B", "C"],
            [Merge.LEFT, Merge.LEFT, Merge.LEFT, Merge.LEFT],
            ["F", "G", "H", "I"],
            ["J", "K", "L", Merge.LEFT],
        ],
        footer=[Merge.LEFT, Merge.LEFT, "A", "B"],
        style=PresetStyle.double_thin_box,
    )
    expected = (
        "╔═══╤═══╤═══════╗\n"
        "║   │ A │   B   ║\n"
        "╠═══╪═══╪═══╤═══╣\n"
        "║   │ A │ B │ C ║\n"
        "╟───┴───┴───┴───╢\n"
        "║               ║\n"
        "╟───┬───┬───┬───╢\n"
        "║ F │ G │ H │ I ║\n"
        "╟───┼───┼───┴───╢\n"
        "║ J │ K │   L   ║\n"
        "╠═══╧═══╪═══╤═══╣\n"
        "║       │ A │ B ║\n"
        "╚═══════╧═══╧═══╝"
    )
    assert text == expected


def test_merge_up_issue_104():
    text = t2a(
        header=["ID", "Config", Merge.LEFT, Merge.LEFT, Merge.LEFT, "Oth"],
        body=[[Merge.UP, "A", "B", "C", "D", Merge.UP], ["0x0", 2, 0, 0, 4, 3]],
        style=PresetStyle.thin_box,
    )
    assert text == (
        "┌─────┬───────────────┬─────┐\n"
        "│ ID  │    Config     │ Oth │\n"
        "│     ├───┬───┬───┬───┤     │\n"
        "│     │ A │ B │ C │ D │     │\n"
        "├─────┼───┼───┼───┼───┼─────┤\n"
        "│ 0x0 │ 2 │ 0 │ 0 │ 4 │  3  │\n"
        "└─────┴───┴───┴───┴───┴─────┘"
    )


@pytest.mark.parametrize(
    ("style", "expected"),
    [
        (
            PresetStyle.double_thin_box,
            (
                "╔═════╦═════╤═════╤═════╤═════╦═════╗\n"
                "║  0  ║  1  │  A  │  B  │  C  ║  D  ║\n"
                "╠═════╣     ╞═════╡     │     ║     ║\n"
                "║  A  ║     │  C  │     │     ║     ║\n"
                "╟─────╨─────┼─────┴─────┼─────╫─────╢\n"
                "║     D     │     E     │  F  ║  G  ║\n"
                "╟─────╥─────┤           ├─────╫─────╢\n"
                "║  F  ║  G  │           │  J  ║  K  ║\n"
                "╟─────╢     ├─────┬─────┤     ║     ║\n"
                "║  J  ║     │  L  │  M  │     ║     ║\n"
                "╠═════╩═════╡     ╞═════╪═════╣     ║\n"
                "║  Footer   │     │  N  │  O  ║     ║\n"
                "╚═══════════╧═════╧═════╧═════╩═════╝"
            ),
        ),
        (
            PresetStyle.ascii_box,
            (
                "+-----+-----+-----+-----+-----+-----+\n"
                "|  0  |  1  |  A  |  B  |  C  |  D  |\n"
                "+-----+     +-----+     |     |     |\n"
                "|  A  |     |  C  |     |     |     |\n"
                "+-----+-----+-----+-----+-----+-----+\n"
                "|     D     |     E     |  F  |  G  |\n"
                "+-----+-----+           +-----+-----+\n"
                "|  F  |  G  |           |  J  |  K  |\n"
                "+-----+     +-----+-----+     |     |\n"
                "|  J  |     |  L  |  M  |     |     |\n"
                "+-----+-----+     +-----+-----+     |\n"
                "|  Footer   |     |  N  |  O  |     |\n"
                "+-----------+-----+-----+-----+-----+"
            ),
        ),
    ],
)
def test_merge_left_and_up_square(style, expected):
    text = t2a(
        header=["0", "1", "A", "B", "C", "D"],
        body=[
            ["A", Merge.UP, "C", Merge.UP, Merge.UP, Merge.UP],
            ["D", Merge.LEFT, "E", Merge.LEFT, "F", "G"],
            ["F", "G", Merge.UP, Merge.UP, "J", "K"],
            ["J", Merge.UP, "L", "M", Merge.UP, Merge.UP],
        ],
        column_widths=[5] * 6,
        footer=["Footer", Merge.LEFT, Merge.UP, "N", "O", Merge.UP],
        first_col_heading=True,
        last_col_heading=True,
        style=style,
    )
    assert text == expected


def test_merge_up_long_text_in_square():
    text = t2a(
        header=["Name", "Price", "Category", "Stock"],
        body=[
            ["Milk", "$2.99", "This rectangle intentionally left blank", Merge.LEFT],
            [Merge.UP, "$2.50", Merge.UP, Merge.UP],
        ],
        footer=["Description", "Milk is a nutritious beverage", Merge.LEFT, Merge.LEFT],
        style=PresetStyle.ascii_box,
    )
    assert text.splitlines() == [
        "+-------------+-------+----------+-------+",
        "|    Name     | Price | Category | Stock |",
        "+-------------+-------+----------+-------+",
        "|    Milk     | $2.99 |  This rectangle  |",
        "|             +-------+  intentionally   |",
        "|             | $2.50 |    left blank    |",
        "+-------------+-------+------------------+",
        "| Description |   Milk is a nutritious   |",
        "|             |         beverage         |",
        "+-------------+--------------------------+",
    ]


def test_merge_left_after_up_in_double_box():
    text = t2a(
        header=["Name", "Price", "Category", "Stock"],
        body=[
            ["Milk", "$2.99", "N/A", Merge.LEFT],
            [Merge.UP, "$2.50", Merge.UP, Merge.LEFT],
        ],
        style=PresetStyle.double_box,
    )
    assert text.splitlines() == [
        "╔══════╦═══════╦══════════╦═══════╗",
        "║ Name ║ Price ║ Category ║ Stock ║",
        "╠══════╬═══════╬══════════╩═══════╣",
        "║ Milk ║ $2.99 ║       N/A        ║",
        "║      ╠═══════╣                  ║",
        "║      ║ $2.50 ║                  ║",
        "╚══════╩═══════╩══════════════════╝",
    ]


def test_merge_up_header_footer_without_body():
    text = t2a(
        header=["ID", "AB", Merge.LEFT],
        footer=[Merge.UP, "A", "B"],
        style=PresetStyle.thin_box,
    )
    assert text.splitlines() == [
        "┌────┬───────┐",
        "│ ID │  AB   │",
        "│    ├───┬───┤",
        "│    │ A │ B │",
        "└────┴───┴───┘",
    ]


@pytest.mark.parametrize(
    ("second", "third"),
    [
        (Merge.UP, Merge.UP),
        (Merge.UP, Merge.LEFT),
        (Merge.LEFT, Merge.UP),
        (Merge.LEFT, Merge.LEFT),
    ],
)
def test_merge_up_rectangle_continuations_across_sections(second, third):
    text = t2a(
        header=["A", Merge.LEFT, Merge.LEFT, "B"],
        body=[[Merge.UP, second, third, "C"], [Merge.UP, second, third, "D"]],
        footer=[Merge.UP, second, third, "E"],
        style=PresetStyle.thin_box,
    )
    assert text.splitlines() == [
        "┌────────┬───┐",
        "│   A    │ B │",
        "│        ├───┤",
        "│        │ C │",
        "│        ├───┤",
        "│        │ D │",
        "│        ├───┤",
        "│        │ E │",
        "└────────┴───┘",
    ]


def test_merge_up_rectangles_at_both_edges():
    text = t2a(
        body=[
            ["a\nb\nc", Merge.LEFT, "x\ny\nz", Merge.LEFT],
            [Merge.UP, Merge.LEFT, Merge.UP, Merge.LEFT],
            [Merge.UP, Merge.LEFT, Merge.UP, Merge.LEFT],
        ],
        style=PresetStyle.thin_box,
    )
    assert text.splitlines() == [
        "┌─────┬─────┐",
        "│  a  │  x  │",
        "│  b  │  y  │",
        "│  c  │  z  │",
        "└─────┴─────┘",
    ]


def test_merge_up_with_leading_left():
    text = t2a(
        body=[["A", "B"], [Merge.LEFT, Merge.UP]],
        style=PresetStyle.thin_box,
    )
    assert text.splitlines() == [
        "┌───┬───┐",
        "│ A │ B │",
        "├───┤   │",
        "│   │   │",
        "└───┴───┘",
    ]


@pytest.mark.parametrize("continuation", [Merge.UP, Merge.LEFT])
def test_merge_up_wraps_across_separator(continuation):
    text = t2a(
        header=["Name", "Price", "Category", "Stock"],
        body=[
            ["Milk", "$2.99", "Milk is a nutritious beverage", Merge.LEFT],
            [Merge.UP, "$2.50", Merge.UP, continuation],
        ],
        style=PresetStyle.ascii_box,
    )
    assert text.splitlines()[3:-1] == [
        "| Milk | $2.99 |    Milk is a     |",
        "|      +-------+    nutritious    |",
        "|      | $2.50 |     beverage     |",
    ]


@pytest.mark.parametrize("use_wcwidth", [True, False])
def test_merge_up_respects_explicit_lines(use_wcwidth):
    text = t2a(
        body=[
            ["one two\nx\n\nend", Merge.LEFT, "a\nb"],
            [Merge.UP, Merge.UP, "c"],
            [Merge.UP, Merge.UP, "d"],
        ],
        column_widths=[3, 3, 3],
        use_wcwidth=use_wcwidth,
        style=PresetStyle.thin_box,
    )
    assert text == (
        "┌───────┬───┐\n"
        "│  one  │ a │\n"
        "│  two  │ b │\n"
        "│   x   ├───┤\n"
        "│       │ c │\n"
        "│  end  ├───┤\n"
        "│       │ d │\n"
        "└───────┴───┘"
    )


def test_merge_up_wide_text():
    text = t2a(
        body=[["中文", Merge.LEFT, "x"], [Merge.UP, Merge.UP, "y"]],
        cell_padding=0,
        style=PresetStyle.thin_box,
    )
    assert len({wcswidth(line) for line in text.splitlines()}) == 1
    assert "│中│x│" in text
    assert "│文├─┤" in text


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ([[Merge.UP]], "Merge.UP requires a row above"),
        ([["A", "B"], [Merge.UP, Merge.LEFT]], "Merge.UP cannot extend beyond the cell above"),
        ([["A", Merge.LEFT], [Merge.UP, "B"]], "Merge.UP must cover the entire merged cell"),
        ([["A", "B", "C"], [Merge.UP, Merge.LEFT, Merge.LEFT]], "Merge.UP cannot extend beyond"),
        ([["A", Merge.LEFT, Merge.LEFT], [Merge.UP, Merge.LEFT, "B"]], "must cover the entire"),
        ([["A", Merge.LEFT, "B"], ["C", Merge.UP, "D"]], "must cover the entire merged cell"),
        (
            [["A", "B", "C"], [Merge.LEFT, Merge.UP, Merge.LEFT]],
            "Merge.UP cannot extend beyond the cell above",
        ),
    ],
)
def test_invalid_merge_up(body, message):
    with pytest.raises(InvalidMergeError, match=message):
        t2a(body=body)


@pytest.mark.parametrize("section", ["header", "footer"])
def test_merge_up_requires_a_row_above_in_headings(section):
    with pytest.raises(InvalidMergeError, match="Merge.UP requires a row above"):
        # section will be either "header" or "footer"
        t2a(**{section: [Merge.UP]})  # pyright: ignore[reportArgumentType]


@pytest.mark.parametrize(
    ("header", "body", "footer", "row_index", "column_index", "reason"),
    [
        (["A", Merge.UP], None, None, 0, 1, "requires a row above"),
        (None, None, ["A", Merge.UP, Merge.UP], 0, 1, "requires a row above"),
        (None, [["A", Merge.UP], ["B", "C"]], None, 0, 1, "requires a row above"),
        (["A", "B"], [["C", "D"], [Merge.UP, Merge.LEFT]], None, 2, 1, "cannot extend beyond"),
        (["A", "B"], [["C", Merge.LEFT], [Merge.UP, "E"]], None, 2, 0, "must cover the entire"),
        (None, [["A", Merge.LEFT], [Merge.UP, "B"]], None, 1, 0, "must cover the entire"),
        (
            ["A", "B", "C"],
            [["D", Merge.LEFT, "E"], ["F", Merge.UP, "G"]],
            None,
            2,
            1,
            "must cover the entire",
        ),
        (["A", "B"], [["C", "D"]], [Merge.UP, Merge.LEFT], 2, 1, "cannot extend beyond"),
        (
            None,
            [["A", "B", "C"], [Merge.LEFT, Merge.UP, Merge.LEFT]],
            None,
            1,
            2,
            "cannot extend beyond",
        ),
        (["A", Merge.LEFT], None, [Merge.UP, "C"], 1, 0, "must cover the entire"),
    ],
)
def test_invalid_merge_location(header, body, footer, row_index, column_index, reason):
    with pytest.raises(InvalidMergeError, match=reason) as exc_info:
        t2a(header=header, body=body, footer=footer)

    error = exc_info.value
    assert error.row_index == row_index
    assert error.column_index == column_index
    assert f"row {row_index}, column {column_index}" in str(error)


def test_invalid_merge_without_location():
    error = InvalidMergeError("some reason")
    assert error.reason == "some reason"
    assert error.row_index is None
    assert error.column_index is None
    assert str(error) == "Invalid merge: some reason."


@pytest.mark.parametrize(
    ("body", "error_type", "reason", "row", "column"),
    [
        ([[Merge.UP]], MergeUpWithoutRowAboveError, "Merge.UP requires a row above", 0, 0),
        (
            [["A", Merge.LEFT], [Merge.UP, "B"]],
            MergeUpPartialCellError,
            "Merge.UP must cover the entire merged cell",
            1,
            0,
        ),
        (
            [["A", "B"], [Merge.UP, Merge.LEFT]],
            MergeUpExceedsCellError,
            "Merge.UP cannot extend beyond the cell above",
            1,
            1,
        ),
    ],
)
def test_invalid_merge_specific_error(body, error_type, reason, row, column):
    with pytest.raises(InvalidMergeError) as exc_info:
        t2a(body=body)

    error = exc_info.value
    assert type(error) is error_type
    assert error_type.__bases__ == (InvalidMergeError,)
    assert error.reason == reason
    assert (error.row_index, error.column_index) == (row, column)
    assert str(error) == f"Invalid merge: {reason} at row {row}, column {column}."
    restored = pickle.loads(pickle.dumps(error))
    assert type(restored) is error_type
    assert (restored.reason, restored.row_index, restored.column_index) == (reason, row, column)
    assert str(restored) == str(error)


def test_merge_up_compact():
    text = t2a(
        header=["A\nB\nC\nD", "X"],
        body=[[Merge.UP, "Y"], [Merge.UP, "Z"]],
        style=PresetStyle.thin_compact,
    )
    assert text.splitlines() == [
        "┌───────┐",
        "│ A   X │",
        "│ B ────┤",
        "│ C   Y │",
        "│ D   Z │",
        "└───────┘",
    ]


def test_merge_up_no_separator_when_all_cells_continue():
    text = t2a(body=[["a\nb", "x\ny"], [Merge.UP, Merge.UP]], style=PresetStyle.thin_box)
    assert text.splitlines()[1:-1] == ["│ a │ x │", "│ b │ y │"]


@pytest.mark.parametrize("row_sep", [" ", ""])
def test_merge_up_ignores_unused_heading_separator(row_sep):
    style = replace(PresetStyle.thin_compact, row_sep=row_sep, heading_col_row_cross="+")
    body = [["a\nb", "x"], [Merge.UP, "y"]]
    assert t2a(body=body, style=style) == t2a(body=body, style=PresetStyle.thin_compact)
    assert t2a(body=body, style=style, first_col_heading=True).splitlines()[2] == "│ b +    "


def test_merge_up_fixed_width_too_small():
    with pytest.raises(ColumnWidthTooSmallError):
        t2a(body=[["中文", Merge.LEFT], [Merge.UP, Merge.UP]], column_widths=[0, 0], cell_padding=0)


def test_merge_up_at_heading_boundary():
    text = t2a(
        body=[["A", Merge.LEFT, "X"], ["B", Merge.LEFT, Merge.UP]],
        first_col_heading=True,
        style=PresetStyle.thin_box,
    )
    assert text.splitlines()[2] == "├─────┤   │"


def test_merge_up_wraps_in_a_single_column():
    body = [["one two", "x"], [Merge.UP, "y"]]
    text = t2a(body=body, column_widths=[5, 3], style=PresetStyle.thin_box)
    assert text.splitlines() == [
        "┌─────┬───┐",
        "│ one │ x │",
        "│ two ├───┤",
        "│     │ y │",
        "└─────┴───┘",
    ]
    with pytest.raises(ColumnWidthTooSmallError):
        t2a(body=body + [["other", "z"]], column_widths=[5, 3])


@pytest.mark.parametrize("use_wcwidth", [True, False])
def test_merge_up_decimal_alignment_after_wrapping(use_wcwidth):
    text = t2a(
        body=[[123456, "x"], [Merge.UP, "y"], [7, "z"]],
        column_widths=[5, 3],
        number_alignments=Alignment.DECIMAL,
        use_wcwidth=use_wcwidth,
    )
    assert text.splitlines() == [
        "╔═════════╗",
        "║ 123   x ║",
        "║ 456   y ║",
        "║   7   z ║",
        "╚═════════╝",
    ]


@pytest.mark.parametrize("use_wcwidth", [True, False])
def test_merge_up_decimal_rectangle(use_wcwidth):
    text = t2a(
        body=[[12345, Merge.LEFT, "x"], [Merge.UP, Merge.UP, "y"]],
        column_widths=[2, 2, 3],
        number_alignments=Alignment.DECIMAL,
        use_wcwidth=use_wcwidth,
        style=PresetStyle.thin_box,
    )
    assert text.splitlines() == [
        "┌─────┬───┐",
        "│ 123 │ x │",
        "│  45 ├───┤",
        "│     │ y │",
        "└─────┴───┘",
    ]


@pytest.mark.parametrize("widths", [[2, None, 3], [None, 2, 3]])
def test_merge_up_decimal_rectangle_with_auto_width(widths):
    text = t2a(
        body=[[123.56, Merge.LEFT, "x"], [Merge.UP, Merge.UP, "y"]],
        column_widths=widths,
        number_alignments=Alignment.DECIMAL,
        style=PresetStyle.thin_box,
    )
    assert text.splitlines() == [
        "┌────────┬───┐",
        "│ 123.56 │ x │",
        "│        ├───┤",
        "│        │ y │",
        "└────────┴───┘",
    ]
