import pytest

from table2ascii import Merge
from table2ascii import table2ascii as t2a
from table2ascii.exceptions import (
    BodyColumnCountMismatchError,
    FooterColumnCountMismatchError,
    NoHeaderBodyOrFooterError,
)


def test_header_body_footer():
    text = t2a(
        header=["#", "G", "H", "R", "S"],
        body=[["1", "30", "40", "35", "30"], ["2", "30", "40", "35", "30"]],
        footer=["SUM", "130", "140", "135", "130"],
        first_col_heading=True,
    )
    expected = (
        "╔═════╦═══════════════════════╗\n"
        "║  #  ║  G     H     R     S  ║\n"
        "╟─────╫───────────────────────╢\n"
        "║  1  ║ 30    40    35    30  ║\n"
        "║  2  ║ 30    40    35    30  ║\n"
        "╟─────╫───────────────────────╢\n"
        "║ SUM ║ 130   140   135   130 ║\n"
        "╚═════╩═══════════════════════╝"
    )
    assert text == expected


def test_body_footer():
    text = t2a(
        body=[["1", "30", "40", "35", "30"], ["2", "30", "40", "35", "30"]],
        footer=["SUM", "130", "140", "135", "130"],
        first_col_heading=True,
    )
    expected = (
        "╔═════╦═══════════════════════╗\n"
        "║  1  ║ 30    40    35    30  ║\n"
        "║  2  ║ 30    40    35    30  ║\n"
        "╟─────╫───────────────────────╢\n"
        "║ SUM ║ 130   140   135   130 ║\n"
        "╚═════╩═══════════════════════╝"
    )
    assert text == expected


def test_header_body():
    text = t2a(
        header=["#", "G", "H", "R", "S"],
        body=[["1", "30", "40", "35", "30"], ["2", "30", "40", "35", "30"]],
        first_col_heading=True,
    )
    expected = (
        "╔═══╦═══════════════════╗\n"
        "║ # ║ G    H    R    S  ║\n"
        "╟───╫───────────────────╢\n"
        "║ 1 ║ 30   40   35   30 ║\n"
        "║ 2 ║ 30   40   35   30 ║\n"
        "╚═══╩═══════════════════╝"
    )
    assert text == expected


def test_header_footer():
    text = t2a(
        header=["#", "G", "H", "R", "S"],
        footer=["SUM", "130", "140", "135", "130"],
        first_col_heading=True,
    )
    expected = (
        "╔═════╦═══════════════════════╗\n"
        "║  #  ║  G     H     R     S  ║\n"
        "╟─────╫───────────────────────╢\n"
        "╟─────╫───────────────────────╢\n"
        "║ SUM ║ 130   140   135   130 ║\n"
        "╚═════╩═══════════════════════╝"
    )
    assert text == expected


def test_header():
    text = t2a(
        header=["#", "G", "H", "R", "S"],
        first_col_heading=True,
    )
    expected = (
        "╔═══╦═══════════════╗\n"
        "║ # ║ G   H   R   S ║\n"
        "╟───╫───────────────╢\n"
        "╚═══╩═══════════════╝"
    )
    assert text == expected


def test_body():
    text = t2a(
        body=[["1", "30", "40", "35", "30"], ["2", "30", "40", "35", "30"]],
        first_col_heading=True,
    )
    expected = (
        "╔═══╦═══════════════════╗\n"
        "║ 1 ║ 30   40   35   30 ║\n"
        "║ 2 ║ 30   40   35   30 ║\n"
        "╚═══╩═══════════════════╝"
    )
    assert text == expected


def test_footer():
    text = t2a(
        footer=["SUM", "130", "140", "135", "130"],
        first_col_heading=True,
    )
    expected = (
        "╔═════╦═══════════════════════╗\n"
        "╟─────╫───────────────────────╢\n"
        "║ SUM ║ 130   140   135   130 ║\n"
        "╚═════╩═══════════════════════╝"
    )
    assert text == expected


def test_no_header_body_or_footer():
    with pytest.raises(NoHeaderBodyOrFooterError):
        t2a()


def test_header_footer_unequal():
    with pytest.raises(FooterColumnCountMismatchError):
        t2a(
            header=["H", "R", "S"],
            footer=["SUM", "130", "140", "135", "130"],
            first_col_heading=True,
        )


def test_header_body_unequal():
    with pytest.raises(BodyColumnCountMismatchError):
        t2a(
            header=["#", "G", "H", "R", "S"],
            body=[
                ["0", "45", "30", "32", "28"],
                ["1", "30", "40", "35", "30", "36"],
                ["2", "30", "40", "35", "30"],
            ],
            first_col_heading=True,
        )


def test_footer_body_unequal():
    with pytest.raises(BodyColumnCountMismatchError):
        t2a(
            body=[
                ["0", "45", "30", "32", "28"],
                ["1", "30", "40", "35", "30"],
                ["2", "30", "40", "35", "30"],
            ],
            footer=["SUM", "130", "140", "135", "130", "36"],
            first_col_heading=True,
        )


def test_empty_header():
    text = t2a(
        header=[],
        body=[["1", "30", "40", "35", "30"], ["2", "30", "40", "35", "30"]],
        first_col_heading=True,
    )
    expected = (
        "╔═══╦═══════════════════╗\n"
        "║ 1 ║ 30   40   35   30 ║\n"
        "║ 2 ║ 30   40   35   30 ║\n"
        "╚═══╩═══════════════════╝"
    )
    assert text == expected


def test_empty_body():
    text = t2a(
        header=["#", "G", "H", "R", "S"],
        body=[],
        first_col_heading=True,
    )
    expected = (
        "╔═══╦═══════════════╗\n"
        "║ # ║ G   H   R   S ║\n"
        "╟───╫───────────────╢\n"
        "╚═══╩═══════════════╝"
    )
    assert text == expected


def test_numeric_data():
    text = t2a(
        header=[1, "G", "H", "R", "S"],
        body=[[1, 2, 3, 4, 5]],
        footer=["A", "B", 1, 2, 3],
        column_widths=[4, 5, 5, 4, 5],
        first_col_heading=True,
    )
    expected = (
        "╔════╦══════════════════════╗\n"
        "║ 1  ║  G     H    R     S  ║\n"
        "╟────╫──────────────────────╢\n"
        "║ 1  ║  2     3    4     5  ║\n"
        "╟────╫──────────────────────╢\n"
        "║ A  ║  B     1    2     3  ║\n"
        "╚════╩══════════════════════╝"
    )
    assert text == expected


def test_stringifiable_classes():
    class Foo:
        def __str__(self):
            return "Foo"

    text = t2a(
        header=[1, Foo(), None],
        body=[[1, Foo(), None]],
        footer=[1, Foo(), None],
        first_col_heading=True,
    )
    expected = (
        "╔═══╦════════════╗\n"
        "║ 1 ║ Foo   None ║\n"
        "╟───╫────────────╢\n"
        "║ 1 ║ Foo   None ║\n"
        "╟───╫────────────╢\n"
        "║ 1 ║ Foo   None ║\n"
        "╚═══╩════════════╝"
    )
    assert text == expected


def test_multiline_cells():
    text = t2a(
        header=["Multiline\nHeader\nCell", "G", "Two\nLines", "R", "S"],
        body=[[1, "Alpha\nBeta\nGamma", 3, 4, "One\nTwo"]],
        footer=["A", "Footer\nBreak", 1, "Second\nCell\nBroken", 3],
    )
    expected = (
        "╔═══════════════════════════════════════════╗\n"
        "║ Multiline     G       Two      R       S  ║\n"
        "║  Header              Lines                ║\n"
        "║   Cell                                    ║\n"
        "╟───────────────────────────────────────────╢\n"
        "║     1       Alpha      3       4      One ║\n"
        "║              Beta                     Two ║\n"
        "║             Gamma                         ║\n"
        "╟───────────────────────────────────────────╢\n"
        "║     A       Footer     1     Second    3  ║\n"
        "║             Break             Cell        ║\n"
        "║                              Broken       ║\n"
        "╚═══════════════════════════════════════════╝"
    )
    assert text == expected


def test_east_asian_wide_characters_and_zero_width_wcwidth():
    # using wcwidth.wcswidth() to count the number of characters
    text = t2a(
        header=["#\u200b", "🦁", "🦡", "🦅", "🐍"],
        body=[["💻", "✅", "✅", "❌", "❌"]],
        footer=["🥞", "日", "月", "火", "水"],
        first_col_heading=True,
    )
    text2 = t2a(
        header=["#\u200b", "🦁", "🦡", "🦅", "🐍"],
        body=[["💻", "✅", "✅", "❌", "❌"]],
        footer=["🥞", "日", "月", "火", "水"],
        first_col_heading=True,
        use_wcwidth=True,
    )
    expected = (
        "╔════╦═══════════════════╗\n"
        "║ #​  ║ 🦁   🦡   🦅   🐍 ║\n"
        "╟────╫───────────────────╢\n"
        "║ 💻 ║ ✅   ✅   ❌   ❌ ║\n"
        "╟────╫───────────────────╢\n"
        "║ 🥞 ║ 日   月   火   水 ║\n"
        "╚════╩═══════════════════╝"
    )
    assert text == expected
    assert text2 == expected


def test_terminal_sequences_width_wcwidth():
    text = t2a(
        header=["\x1b[38;2;255;0;0mX", "Foo", None],
        body=[[1, "Foo", None]],
        footer=["\x1b]8;;https://example.com\x07X\x1b]8;;\x07", "Foo", None],
        first_col_heading=True,
    )
    expected = (
        "╔═══╦════════════╗\n"
        "║ \x1b[38;2;255;0;0mX ║ Foo   None ║\n"
        "╟───╫────────────╢\n"
        "║ 1 ║ Foo   None ║\n"
        "╟───╫────────────╢\n"
        "║ \x1b]8;;https://example.com\x07X\x1b]8;;\x07 ║ Foo   None ║\n"
        "╚═══╩════════════╝"
    )
    assert text == expected


def test_east_asian_wide_characters_and_zero_width_no_wcwidth():
    # using len() to count the number of characters
    text = t2a(
        header=["#\u200b", "🦁", "🦡", "🦅", "🐍"],
        body=[["💻", "✅", "✅", "❌", "❌"]],
        footer=["🥞", "日", "月", "火", "水"],
        first_col_heading=True,
        use_wcwidth=False,
    )
    expected = (
        "╔════╦═══════════════╗\n"
        "║ #​ ║ 🦁   🦡   🦅   🐍 ║\n"
        "╟────╫───────────────╢\n"
        "║ 💻  ║ ✅   ✅   ❌   ❌ ║\n"
        "╟────╫───────────────╢\n"
        "║ 🥞  ║ 日   月   火   水 ║\n"
        "╚════╩═══════════════╝"
    )
    assert text == expected


def test_multiline_cells_with_wrappable_lines():
    text = t2a(
        header=["Test"],
        body=[["Line One...\nSecond Line...\nLineNumThree\nLineFour\nFive FinalLine"]],
    )
    expected = (
        "╔════════════════╗\n"
        "║      Test      ║\n"
        "╟────────────────╢\n"
        "║  Line One...   ║\n"
        "║ Second Line... ║\n"
        "║  LineNumThree  ║\n"
        "║    LineFour    ║\n"
        "║ Five FinalLine ║\n"
        "╚════════════════╝"
    )
    assert text == expected


class _Tabbed:
    """A cell whose string form contains a tab"""

    def __str__(self):
        return "a\tb"


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        (
            {"header": ["A", "B"], "body": [["a\tb", "2"]]},
            "╔═══════════════╗\n"
            "║     A       B ║\n"
            "╟───────────────╢\n"
            "║ a       b   2 ║\n"
            "╚═══════════════╝",
        ),
        (
            {"header": ["A\tB", "C"], "body": [["1", "2"]]},
            "╔═══════════════╗\n"
            "║ A       B   C ║\n"
            "╟───────────────╢\n"
            "║     1       2 ║\n"
            "╚═══════════════╝",
        ),
        (
            {"header": ["A", "B"], "body": [["1", "2"]], "footer": ["x\ty", "3"]},
            "╔═══════════════╗\n"
            "║     A       B ║\n"
            "╟───────────────╢\n"
            "║     1       2 ║\n"
            "╟───────────────╢\n"
            "║ x       y   3 ║\n"
            "╚═══════════════╝",
        ),
        (
            {"header": ["A", "B"], "body": [[_Tabbed(), "2"]]},
            "╔═══════════════╗\n"
            "║     A       B ║\n"
            "╟───────────────╢\n"
            "║ a       b   2 ║\n"
            "╚═══════════════╝",
        ),
    ],
)
def test_tab_in_cell_is_expanded(kwargs, expected):
    assert t2a(**kwargs) == expected


def test_column_counts_checked_before_tab_expansion():
    class InvalidCell:
        def __str__(self):
            raise AssertionError("Cell converted before validation")

    with pytest.raises(BodyColumnCountMismatchError):
        t2a(body=[["a", "b"], [InvalidCell()]])
    with pytest.raises(FooterColumnCountMismatchError):
        t2a(header=["a", "b"], footer=[InvalidCell()])


def test_tab_stops_use_column_width_mode():
    assert t2a(body=[["界\tX"]], column_widths=[11]) == t2a(body=[["界      X"]])
    assert t2a(body=[["界\tX"]], use_wcwidth=False) == t2a(body=[["界       X"]], use_wcwidth=False)


@pytest.mark.parametrize("separator", ["\r\n", "\v", "\x85", "\u2028"])
def test_tab_stops_restart_on_each_line(separator):
    assert t2a(body=[[f"abc{separator}a\tb\tc"]]) == t2a(body=[["abc\na       b       c"]])


@pytest.mark.parametrize(
    ("cell", "expanded"),
    [
        ("1234567\tX", "1234567 X"),
        ("12345678\tX", "12345678" + " " * 8 + "X"),
        ("123456789\tX", "123456789" + " " * 7 + "X"),
        ("a\t\tb", "a" + " " * 15 + "b"),
        ("\tX", " " * 8 + "X"),
        ("a\t", "a" + " " * 7),
        ("\t", " " * 8),
        ("e\u0301\tX", "e\u0301" + " " * 7 + "X"),
    ],
)
def test_tab_expansion_at_cell_and_tab_boundaries(cell, expanded):
    assert t2a(body=[[cell]]) == t2a(body=[[expanded]])


def test_tab_stops_restart_in_each_column():
    assert t2a(body=[["a\tb", "abc\td"]]) == t2a(body=[["a       b", "abc     d"]])


def test_tabs_expand_before_wrapping_merged_cells():
    def render(cell):
        return t2a(
            body=[[cell, Merge.LEFT, "x"], [Merge.UP, Merge.UP, "y"]],
            column_widths=[4, 4, 3],
        )

    assert render("a\tb") == render("a       b")
