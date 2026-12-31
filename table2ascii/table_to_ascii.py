from __future__ import annotations

import textwrap
from collections.abc import Iterator, Sequence
from itertools import islice
from math import ceil, floor
from typing import List

from wcwidth import width, wrap as wcwidth_wrap

from .alignment import Alignment
from .annotations import SupportsStr
from .exceptions import (
    AlignmentCountMismatchError,
    BodyColumnCountMismatchError,
    ColumnWidthTooSmallError,
    ColumnWidthsCountMismatchError,
    FooterColumnCountMismatchError,
    InvalidAlignmentError,
    InvalidCellPaddingError,
    InvalidColumnWidthError,
    MergeUpExceedsCellError,
    MergeUpPartialCellError,
    MergeUpWithoutRowAboveError,
    NoHeaderBodyOrFooterError,
)
from .merge import Merge
from .options import Options
from .preset_style import PresetStyle
from .table_style import TableStyle

# Remove the left or right arm of a box junction where a vertical span begins.
_LEFT_TEES = str.maketrans("┼╋╬╪╫┿", "├┣╠╞╟┝")
_RIGHT_TEES = str.maketrans("┼╋╬╪╫┿", "┤┫╣╡╢┥")


class _Row(List[SupportsStr]):
    """Keep vertical joins separate from wrapped content and horizontal joins."""

    __slots__ = ("up", "down", "separator")

    def __init__(self, values: Sequence[SupportsStr]):
        super().__init__(values)
        # A LEFT following an UP continues the same rectangular cell.
        up: set[int] = set()
        for i, value in enumerate(self):
            if value is Merge.UP or (value is Merge.LEFT and i - 1 in up):
                up.add(i)
        self.up = up or None
        self.down: set[int] | None = None
        self.separator: _Row | None = None

    def is_vertical(self, col: int) -> bool:
        """Return whether this cell extends into the preceding or following row."""
        return col in (self.up or ()) or col in (self.down or ())

    def spans(self) -> Iterator[tuple[int, int]]:
        """Yield the start and exclusive end of each cell, including horizontal joins."""
        start = 0
        for col in range(1, len(self)):
            if self[col] is not Merge.LEFT:
                yield start, col
                start = col
        yield start, len(self)


class TableToAscii:
    """Class used to convert a 2D Python table to ASCII text"""

    def __init__(
        self,
        header: Sequence[SupportsStr] | None,
        body: Sequence[Sequence[SupportsStr]] | None,
        footer: Sequence[SupportsStr] | None,
        options: Options,
    ):
        """Validate arguments and initialize fields

        Args:
            header: The values in the header of the table
            body: The rows of values in the body of the table
            footer: The values in the footer of the table
            options: The options for the table
        """
        # initialize fields
        self.__header = _Row(header) if header else None
        self.__body = [_Row(row) for row in body] if body else None
        self.__footer = _Row(footer) if footer else None
        self.__style = options.style
        self.__first_col_heading = options.first_col_heading
        self.__last_col_heading = options.last_col_heading
        self.__cell_padding = options.cell_padding
        self.__use_wcwidth = options.use_wcwidth

        # calculate number of columns
        self.__columns = self.__count_columns()

        # check if footer has a different number of columns
        if footer and len(footer) != self.__columns:
            raise FooterColumnCountMismatchError(footer, self.__columns)
        # check if any rows in body have a different number of columns
        if body and any(len(row) != self.__columns for row in body):
            raise BodyColumnCountMismatchError(body, self.__columns)

        # check that at least one of header, body, or footer is not None
        if not header and not body and not footer:
            raise NoHeaderBodyOrFooterError()

        self.__alignments = self.__determine_alignments(
            options.alignments, default=Alignment.CENTER
        )
        self.__number_alignments = self.__determine_alignments(
            options.number_alignments, default=self.__alignments
        )

        # check if the cell padding is valid
        if self.__cell_padding < 0:
            raise InvalidCellPaddingError(self.__cell_padding)

        # if any row starts with Merge.LEFT, replace it with an empty string
        self.__fix_rows_beginning_with_merge()

        rows = [row for row in (self.__header, *(self.__body or []), self.__footer) if row]
        self.__has_vertical_merges = any(row.up for row in rows)
        if options.column_widths and len(options.column_widths) != self.__columns:
            raise ColumnWidthsCountMismatchError(options.column_widths, self.__columns)
        for row in rows:
            self.__expand_tabs(row)
        if self.__has_vertical_merges:
            self.__prepare_spans(rows, options.column_widths)

        self.__decimal_sizes = self.__measure_decimals(rows)
        self.__column_widths = self.__calculate_column_widths(options.column_widths)
        if self.__has_vertical_merges:
            if self.__decimal_sizes or (not self.__cell_padding and self.__use_wcwidth):
                self.__fit_merged_cells(rows, options.column_widths)
            self.__merge_rows(rows)

    def __prepare_spans(self, rows: list[_Row], widths: Sequence[int | None] | None) -> None:
        """Validate rectangles and carry their horizontal joins into subsequent rows."""
        if rows[0].up:
            raise MergeUpWithoutRowAboveError(0, min(rows[0].up))
        for row_index, (row, below) in enumerate(zip(rows, rows[1:]), start=1):
            if not below.up:
                continue
            row.down = below.up
            for start, end in row.spans():
                joined = below.up.intersection(range(start, end))
                if not joined:
                    continue
                if len(joined) != end - start:
                    raise MergeUpPartialCellError(row_index, min(joined))
                if end < self.__columns and below[end] is Merge.LEFT:
                    raise MergeUpExceedsCellError(row_index, end)
                for col in range(start + 1, end):
                    below[col] = Merge.LEFT

                # Wrap fixed-width cells before measuring decimal alignment.
                if not widths:
                    continue
                fixed = [w for w in widths[start:end] if w is not None]
                if len(fixed) != end - start:
                    continue
                separators = (end - start - 1) * len(self.__style.col_sep)
                text_width = sum(fixed) + separators - 2 * self.__cell_padding
                if text_width > 0 and self.__widest_line(row[start]) > text_width:
                    row[start] = self.__wrap_lines(str(row[start]), text_width)

    def __fit_merged_cells(self, rows: list[_Row], requested: Sequence[int | None] | None) -> None:
        """Reserve space for aligned numbers and wide glyphs across a whole span."""
        for row in rows:
            for start, end in row.spans():
                if end == start + 1:
                    continue
                separators = (end - start - 1) * len(self.__style.col_sep)
                available = sum(self.__column_widths[start:end]) + separators
                decimal_width = sum(self.__decimal_sizes.get((start, end), (0, 0)))
                minimum = decimal_width + 2 * self.__cell_padding
                if available < 2 and self.__use_wcwidth:
                    lines = wcwidth_wrap(str(row[start]), max(1, available))
                    minimum = max(minimum, max(map(self.__str_width, lines), default=0))
                extra = minimum - available
                if extra <= 0:
                    continue
                for col in range(start, end):
                    if not requested or requested[col] is None:
                        self.__column_widths[col] += extra
                        break
                else:
                    current = self.__column_widths[start]
                    raise ColumnWidthTooSmallError(start, current, current + extra)

    def __merge_rows(self, rows: list[_Row]) -> None:
        """Continue rectangular spans and distribute their text from top to bottom."""
        pending: dict[int, Iterator[str]] = {}
        for index, row in enumerate(rows):
            row[:] = self.__wrap_long_lines_in_merged_cells(row, self.__style.col_sep)
            # Render without the spanning cells first. Only consume a line if
            # the neighboring cells actually draw a separator.
            if row.up and self.__separator_to_ascii(rows[index - 1], row):
                row.separator = _Row(row)
                for col, lines in pending.items():
                    row.separator[col] = next(lines, "")
            down = row.down
            # A span ending here uses all remaining lines and can increase this row's height.
            for col in pending.keys() - (down or ()):
                row[col] = "".join(pending.pop(col))
            if not down:
                continue
            height = max(
                [1] + [len(str(cell).splitlines()) for j, cell in enumerate(row) if j not in down]
            )
            for col in down:
                if row[col] is Merge.LEFT:
                    continue
                if col not in pending:
                    pending[col] = iter(str(row[col]).splitlines(keepends=True))
                row[col] = "".join(islice(pending[col], height))

    def __expand_tabs(self, row: _Row) -> None:
        """Expand tabs at eight-column stops relative to each line of a cell."""
        for index, cell in enumerate(row):
            if isinstance(cell, Merge):
                continue
            text = str(cell)
            if "\t" not in text:
                continue
            expanded: list[str] = []
            for line in text.splitlines(keepends=True):
                parts = line.split("\t")
                for part in parts[:-1]:
                    expanded.append(part)
                    # Each preceding tab already ended on a tab stop.
                    expanded.append(" " * (8 - self.__str_width(part) % 8))
                expanded.append(parts[-1])
            row[index] = "".join(expanded)

    def __count_columns(self) -> int:
        """Get the number of columns in the table based on the provided header, footer, and body lists.

        Returns:
            The number of columns in the table
        """
        if self.__header:
            return len(self.__header)
        if self.__footer:
            return len(self.__footer)
        if self.__body and len(self.__body) > 0:
            return len(self.__body[0])
        return 0

    def __determine_alignments(
        self,
        user_alignments: Sequence[Alignment] | Alignment | None,
        *,
        default: Sequence[Alignment] | Alignment,
    ) -> list[Alignment]:
        """Determine the alignments for each column based on the user provided alignments option.

        Args:
            user_alignments: The alignments specified by the user
            default: The default alignments to use if user_alignments is None

        Returns:
            The alignments for each column in the table
        """
        alignments = user_alignments if user_alignments is not None else default

        # if alignments is a single Alignment, convert it to a list of that Alignment
        if isinstance(alignments, Alignment):
            alignments = [alignments] * self.__columns

        # check if alignments specified have a different number of columns
        if len(alignments) != self.__columns:
            raise AlignmentCountMismatchError(alignments, self.__columns)

        return list(alignments)

    def __widest_line(self, value: SupportsStr) -> int:
        """Returns the width of the longest line in a multi-line string"""
        text = str(value)
        return max(self.__str_width(line) for line in text.splitlines()) if len(text) else 0

    def __auto_column_widths(self) -> list[int]:
        """Get the minimum number of characters needed for the values in each column in the table
        with 1 space of padding on each side.

        Returns:
            The minimum number of characters needed for each column
        """

        def get_column_width(row: Sequence[SupportsStr], column: int) -> int:
            """Get the width of a cell in a column"""
            value = row[column]
            next_value = row[column + 1] if column < self.__columns - 1 else None
            if value is Merge.LEFT or next_value is Merge.LEFT:
                return 0
            return self.__widest_line(value)

        column_widths = []
        # get the width necessary for each column
        for i in range(self.__columns):
            # number of characters in column of i of header, each body row, and footer
            header_size = get_column_width(self.__header, i) if self.__header else 0
            body_size = max(get_column_width(row, i) for row in self.__body) if self.__body else 0
            footer_size = get_column_width(self.__footer, i) if self.__footer else 0
            decimal_width = sum(self.__decimal_sizes.get((i, i + 1), (0, 0)))
            min_text_width = max(header_size, body_size, footer_size, decimal_width)
            # get the max and add 2 for padding each side with a space depending on cell padding
            column_widths.append(min_text_width + self.__cell_padding * 2)
        return column_widths

    def __measure_decimals(self, rows: Sequence[_Row]) -> dict[tuple[int, int], tuple[int, int]]:
        """Measure the space on each side of the decimal point by column range."""
        sizes: dict[tuple[int, int], tuple[int, int]] = {}
        if Alignment.DECIMAL not in self.__number_alignments:
            return sizes
        for row in rows:
            for start, end in row.spans():
                if self.__number_alignments[start] != Alignment.DECIMAL:
                    continue
                text = str(row[start])
                if row.is_vertical(start):
                    values = text.splitlines()
                else:
                    # Keep the existing alignment of cells without a vertical merge.
                    end = start + 1
                    values = [text]
                for value in values:
                    if not self.__is_number(value):
                        continue
                    left, right = self.__split_decimal(value)
                    before, after = sizes.get((start, end), (0, 0))
                    sizes[start, end] = (
                        max(before, self.__str_width(left)),
                        max(after, self.__str_width(right) + int("." in value)),
                    )
        return sizes

    def __calculate_column_widths(
        self, user_column_widths: Sequence[int | None] | None
    ) -> list[int]:
        """Calculate the width of each column in the table based on the cell values and provided column widths.

        Args:
            user_column_widths: The user specified column widths

        Returns:
            The width of each column in the table
        """
        column_widths = self.__auto_column_widths()
        if user_column_widths:
            # check that each column is at least as large as the minimum size
            for i in range(len(user_column_widths)):
                option = user_column_widths[i]
                minimum = column_widths[i]
                if option is None:
                    option = minimum
                elif option < 0:
                    raise InvalidColumnWidthError(i, option)
                elif option < minimum:
                    raise ColumnWidthTooSmallError(i, option, minimum)
                column_widths[i] = option
        return column_widths

    def __fix_rows_beginning_with_merge(self) -> None:
        """Fix rows that begin with Merge.LEFT by replacing the cell with an empty string."""
        if self.__body:
            for row_index, row in enumerate(self.__body):
                if row and row[0] == Merge.LEFT:
                    self.__body[row_index][0] = ""
        if self.__header and self.__header[0] == Merge.LEFT:
            self.__header[0] = ""
        if self.__footer and self.__footer[0] == Merge.LEFT:
            self.__footer[0] = ""

    def __pad(self, cell_value: SupportsStr, width: int, col_index: int, end: int) -> str:
        """Pad a string of text to a given width with specified alignment

        Args:
            cell_value: The text in the cell to pad
            width: The width in characters to pad to
            col_index: The index of the column
            end: The exclusive end of the decimal alignment range

        Returns:
            The padded text
        """
        alignment = self.__alignments[col_index]
        text = str(cell_value)
        # set alignment for numeric values
        if self.__is_number(text):
            # if the number alignment is decimal, pad such that the decimal point
            # is aligned to the column's decimal position and use the default alignment
            if self.__number_alignments[col_index] == Alignment.DECIMAL:
                sizes = self.__decimal_sizes.get((col_index, end), (0, 0))
                decimal_position = sizes[0]
                decimal_max_width = sum(sizes)
                text_before_decimal = self.__split_decimal(text)[0]
                before = " " * (decimal_position - self.__str_width(text_before_decimal))
                after = " " * (decimal_max_width - self.__str_width(text) - len(before))
                text = f"{before}{text}{after}"
            # otherwise use the number alignment as the alignment for the cell
            else:
                alignment = self.__number_alignments[col_index]
        # add minimum cell padding around the text
        padding = " " * self.__cell_padding
        padded_text = f"{padding}{text}{padding}"
        text_width = self.__str_width(padded_text)
        # pad the text based on the alignment
        if alignment == Alignment.LEFT:
            # pad with spaces on the end
            return padded_text + (" " * (width - text_width))
        elif alignment in (Alignment.CENTER, Alignment.DECIMAL):
            # pad with spaces, half on each side
            before = " " * floor((width - text_width) / 2)
            after = " " * ceil((width - text_width) / 2)
            return before + padded_text + after
        elif alignment == Alignment.RIGHT:
            # pad with spaces at the beginning
            return (" " * (width - text_width)) + padded_text
        raise InvalidAlignmentError(alignment)

    def __wrap_lines(self, cell: str, text_width: int) -> str:
        """Preserve explicit line breaks when wrapping text across rows."""
        wrap = wcwidth_wrap if self.__use_wcwidth else textwrap.wrap
        if not self.__has_vertical_merges:
            return "\n".join(wrap(cell, text_width))
        return "\n".join(
            "\n".join(wrap(line, text_width)) if self.__str_width(line) > text_width else line
            for line in cell.split("\n")
        )

    def __wrap_long_lines_in_merged_cells(
        self, row: Sequence[SupportsStr], column_separator: str
    ) -> list[SupportsStr]:
        """Wrap long lines in merged cells to the width of the merged cell

        Args:
            row: The row to wrap cells in
            column_separator: The column separator between cells

        Returns:
            The row with long lines wrapped
        """
        wrapped_row: list[SupportsStr] = []
        for col_index, cell in enumerate(row):
            if isinstance(cell, Merge):
                wrapped_row.append(cell)
                continue
            merged_width = self.__column_widths[col_index]
            # if the columns to the right are Merge.LEFT, add their width to the padding
            for other_col_index in range(col_index + 1, self.__columns):
                if row[other_col_index] is not Merge.LEFT:
                    break
                merged_width += self.__column_widths[other_col_index] + len(column_separator)
            cell = str(cell)
            # if the text is too wide, wrap it
            inner_cell_width = merged_width - self.__cell_padding * 2
            if self.__widest_line(cell) > inner_cell_width:
                cell = self.__wrap_lines(cell, inner_cell_width)
            # add the wrapped cell to the row
            wrapped_row.append(cell)
        return wrapped_row

    def __row_to_ascii(
        self,
        left_edge: str,
        heading_col_sep: str,
        column_separator: str,
        right_edge: str,
        filler: str | Sequence[SupportsStr],
        previous_content_row: Sequence[SupportsStr] | None = None,
        next_content_row: _Row | None = None,
        top_tee: str | None = None,
        bottom_tee: str | None = None,
        heading_col_top_tee: str | None = None,
        heading_col_bottom_tee: str | None = None,
    ) -> str:
        """Assembles a line of text in the ascii table

        Returns:
            The line in the ascii table
        """
        output = ""
        # wrap long lines in merged cells
        if isinstance(filler, list) and not self.__has_vertical_merges:
            filler = self.__wrap_long_lines_in_merged_cells(filler, column_separator)
        # find the maximum number of lines a single cell in the column has (minimum of 1)
        num_lines = max(len(str(cell).splitlines()) for cell in filler) or 1
        # repeat for each line of text in the cell
        for line_index in range(num_lines):
            output += self.__line_in_row_to_ascii(
                line_index=line_index,
                left_edge=left_edge,
                heading_col_sep=heading_col_sep,
                column_separator=column_separator,
                right_edge=right_edge,
                filler=filler,
                previous_content_row=previous_content_row,
                next_content_row=next_content_row,
                top_tee=top_tee,
                bottom_tee=bottom_tee,
                heading_col_top_tee=heading_col_top_tee,
                heading_col_bottom_tee=heading_col_bottom_tee,
            )
        # don't use separation row if it's only space
        if isinstance(filler, str) and output.strip() == "":
            output = ""
        return output

    def __line_in_row_to_ascii(
        self,
        line_index: int,
        left_edge: str,
        heading_col_sep: str,
        column_separator: str,
        right_edge: str,
        filler: str | Sequence[SupportsStr],
        previous_content_row: Sequence[SupportsStr] | None = None,
        next_content_row: _Row | None = None,
        top_tee: str | None = None,
        bottom_tee: str | None = None,
        heading_col_top_tee: str | None = None,
        heading_col_bottom_tee: str | None = None,
    ) -> str:
        """Assembles a line of text in the ascii table

        Returns:
            The line in the ascii table
        """
        if next_content_row and next_content_row.up:
            if len(next_content_row.up) == self.__columns:
                return ""
            # Skip compact separators without visiting each column.
            border = str(filler) + left_edge + right_edge + heading_col_sep + column_separator
            tees = (top_tee, bottom_tee, heading_col_top_tee, heading_col_bottom_tee)
            if not border.strip() and not any(tee and tee.strip() for tee in tees):
                return ""
            if 0 in next_content_row.up:
                left_edge = self.__style.left_and_right_edge if next_content_row.separator else ""
        output = left_edge
        # add columns
        for col_index in range(self.__columns):
            output += self.__line_in_cell_column_to_ascii(
                line_index=line_index,
                col_index=col_index,
                heading_col_sep=heading_col_sep,
                column_separator=column_separator,
                right_edge=right_edge,
                filler=filler,
                previous_content_row=previous_content_row,
                next_content_row=next_content_row,
                top_tee=top_tee,
                bottom_tee=bottom_tee,
                heading_col_top_tee=heading_col_top_tee,
                heading_col_bottom_tee=heading_col_bottom_tee,
            )
        output += "\n"
        return output

    def __line_in_cell_column_to_ascii(
        self,
        line_index: int,
        col_index: int,
        heading_col_sep: str,
        column_separator: str,
        right_edge: str,
        filler: str | Sequence[SupportsStr],
        previous_content_row: Sequence[SupportsStr] | None = None,
        next_content_row: _Row | None = None,
        top_tee: str | None = None,
        bottom_tee: str | None = None,
        heading_col_top_tee: str | None = None,
        heading_col_bottom_tee: str | None = None,
    ) -> str:
        """Assembles a column of text in the ascii table

        Returns:
            The column in the ascii table
        """
        output = ""
        col_content = (
            # if filler is a separator character, repeat it for the full width of the column
            filler * self.__column_widths[col_index]
            if isinstance(filler, str)
            # otherwise, use the text from the corresponding column in the filler list
            else self.__get_padded_cell_line_content(
                line_index=line_index,
                col_index=col_index,
                column_separator=column_separator,
                filler=filler,
            )
        )
        output += col_content
        # check for merged cells
        next_value = prev_row_next_value = next_row_next_value = None
        if col_index < self.__columns - 1:
            next_value = filler[col_index + 1] if isinstance(filler, list) else None
            prev_row_next_value = (
                previous_content_row[col_index + 1] if previous_content_row else None
            )
            next_row_next_value = next_content_row[col_index + 1] if next_content_row else None
        # column separator
        sep = column_separator
        # handle separators between rows when previous or next row is a merged cell
        if top_tee and prev_row_next_value is Merge.LEFT:
            sep = top_tee
        if bottom_tee and next_row_next_value is Merge.LEFT:
            sep = bottom_tee
        if (
            isinstance(filler, str)
            and prev_row_next_value in (Merge.LEFT, None)
            and next_row_next_value in (Merge.LEFT, None)
        ):
            sep = filler
        # use column heading if first or last column option is specified
        heading_column = (col_index == 0 and self.__first_col_heading) or (
            col_index == self.__columns - 2 and self.__last_col_heading
        )
        if self.__has_vertical_merges and prev_row_next_value is next_row_next_value is Merge.LEFT:
            # No heading divider reaches this junction from either side.
            heading_column = False
        if heading_column:
            sep = heading_col_sep
            # handle separators between rows when previous or next row is a merged cell
            if heading_col_top_tee and prev_row_next_value is Merge.LEFT:
                sep = heading_col_top_tee
            if heading_col_bottom_tee and next_row_next_value is Merge.LEFT:
                sep = heading_col_bottom_tee
        # replace last separator with symbol for edge of the row
        elif col_index == self.__columns - 1:
            sep = right_edge
        # if this is cell contents and the next column is Merge.LEFT, don't add a separator
        if next_value is Merge.LEFT:
            sep = ""
        if next_content_row and next_content_row.up:
            up = col_index in next_content_row.up
            next_up = col_index + 1 in next_content_row.up
            if up:
                if next_content_row.separator is None:
                    # Check for a visible border without counting the span's own edges.
                    return "" if next_up or col_index == self.__columns - 1 else sep
                output = self.__get_padded_cell_line_content(
                    0, col_index, self.__style.col_sep, next_content_row.separator
                )
            if up and col_index == self.__columns - 1:
                sep = self.__style.left_and_right_edge
            elif up and next_up:
                if next_row_next_value is Merge.LEFT:
                    sep = ""
                elif heading_column:
                    sep = self.__style.heading_col_sep
                else:
                    sep = self.__style.col_sep
            elif up or next_up:
                # Keep only the arm pointing towards the unmerged cell.
                sep = sep.translate(_LEFT_TEES if up else _RIGHT_TEES)
        return output + sep

    def __get_padded_cell_line_content(
        self, line_index: int, col_index: int, column_separator: str, filler: Sequence[SupportsStr]
    ) -> str:
        # If this is a merge cell, merge with the previous column
        if filler[col_index] is Merge.LEFT:
            return ""
        # get the text of the current line in the cell
        # if there are fewer lines in the current cell than others, empty string is used
        col_lines = str(filler[col_index]).splitlines()
        col_content = col_lines[line_index] if line_index < len(col_lines) else ""
        pad_width = self.__column_widths[col_index]
        end = col_index + 1
        # if the columns to the right are Merge.LEFT, add their width to the padding
        for other_col_index in range(col_index + 1, self.__columns):
            if filler[other_col_index] is not Merge.LEFT:
                break
            pad_width += self.__column_widths[other_col_index] + len(column_separator)
            end = other_col_index + 1
        if end > col_index + 1 and not (isinstance(filler, _Row) and filler.is_vertical(col_index)):
            end = col_index + 1
        # pad the text to the width of the column using the alignment
        return self.__pad(
            cell_value=col_content,
            width=pad_width,
            col_index=col_index,
            end=end,
        )

    def __top_edge_to_ascii(self) -> str:
        """Assembles the top edge of the ascii table

        Returns:
            The top edge of the ascii table
        """
        first_row = self.__body[0] if self.__body else None
        first_row = self.__header if self.__header else first_row
        return self.__row_to_ascii(
            left_edge=self.__style.top_left_corner,
            heading_col_sep=self.__style.heading_col_top_tee,
            column_separator=self.__style.top_tee,
            right_edge=self.__style.top_right_corner,
            filler=self.__style.top_and_bottom_edge,
            next_content_row=first_row,
            top_tee=self.__style.col_row_top_tee,
            bottom_tee=self.__style.top_and_bottom_edge,
            heading_col_top_tee=self.__style.heading_col_top_tee,
            heading_col_bottom_tee=self.__style.top_and_bottom_edge,
        )

    def __bottom_edge_to_ascii(self) -> str:
        """Assembles the bottom edge of the ascii table

        Returns:
            The bottom edge of the ascii table
        """
        last_row = self.__body[-1] if self.__body else None
        last_row = self.__footer if self.__footer else last_row
        return self.__row_to_ascii(
            left_edge=self.__style.bottom_left_corner,
            heading_col_sep=self.__style.heading_col_bottom_tee,
            column_separator=self.__style.bottom_tee,
            right_edge=self.__style.bottom_right_corner,
            filler=self.__style.top_and_bottom_edge,
            previous_content_row=last_row,
            top_tee=self.__style.top_and_bottom_edge,
            bottom_tee=self.__style.col_row_bottom_tee,
            heading_col_top_tee=self.__style.top_and_bottom_edge,
            heading_col_bottom_tee=self.__style.heading_col_bottom_tee,
        )

    def __content_row_to_ascii(self, row: Sequence[SupportsStr]) -> str:
        """Assembles a row of cell values into a single line of the ascii table

        Returns:
            The row of the ascii table
        """
        return self.__row_to_ascii(
            left_edge=self.__style.left_and_right_edge,
            heading_col_sep=self.__style.heading_col_sep,
            column_separator=self.__style.col_sep,
            right_edge=self.__style.left_and_right_edge,
            filler=row,
        )

    def __heading_sep_to_ascii(
        self,
        previous_content_row: Sequence[SupportsStr] | None = None,
        next_content_row: _Row | None = None,
    ) -> str:
        """Assembles the separator below the header or above footer of the ascii table

        Returns:
            The separator line
        """
        return self.__row_to_ascii(
            left_edge=self.__style.heading_row_left_tee,
            heading_col_sep=self.__style.heading_col_heading_row_cross,
            column_separator=self.__style.heading_row_cross,
            right_edge=self.__style.heading_row_right_tee,
            filler=self.__style.heading_row_sep or " ",
            previous_content_row=previous_content_row,
            next_content_row=next_content_row,
            top_tee=self.__style.heading_row_top_tee,
            bottom_tee=self.__style.heading_row_bottom_tee,
            heading_col_top_tee=self.__style.heading_col_heading_row_top_tee,
            heading_col_bottom_tee=self.__style.heading_col_heading_row_bottom_tee,
        )

    def __separator_to_ascii(self, above: _Row, below: _Row) -> str:
        """Render the separator between two content rows."""
        if above is self.__header or below is self.__footer:
            return self.__heading_sep_to_ascii(above, below)
        return self.__row_to_ascii(
            left_edge=self.__style.row_left_tee,
            heading_col_sep=self.__style.heading_col_row_cross,
            column_separator=self.__style.col_row_cross,
            right_edge=self.__style.row_right_tee,
            filler=self.__style.row_sep or " ",
            previous_content_row=above,
            next_content_row=below,
            top_tee=self.__style.col_row_top_tee,
            bottom_tee=self.__style.col_row_bottom_tee,
            heading_col_top_tee=self.__style.heading_col_body_row_top_tee,
            heading_col_bottom_tee=self.__style.heading_col_body_row_bottom_tee,
        )

    def __body_to_ascii(self, body: Sequence[_Row]) -> str:
        """Assembles the body of the ascii table

        Returns:
            The body of the ascii table
        """
        # first content row
        output = self.__content_row_to_ascii(body[0]) if len(body) else ""
        for row_index, row in enumerate(body[1:], 1):
            # separator between rows
            output += self.__separator_to_ascii(body[row_index - 1], row)
            # content row
            output += self.__content_row_to_ascii(row)
        return output

    def __str_width(self, text: str) -> int:
        """
        Returns the width of the string in characters for the purposes of monospace
        formatting. This is usually the same as the length of the string, but can be
        different for double-width characters (East Asian Wide and East Asian Fullwidth)
        or zero-width characters (combining characters, zero-width space, etc.),
        some kinds of emoji sequences, and terminal attributes (color, etc).

        Args:
            text: The text to measure

        Returns:
            The width of the string in characters
        """
        return width(text) if self.__use_wcwidth else len(text)

    @staticmethod
    def __is_number(text: str) -> bool:
        """Returns True if the string is a signed or unsigned number, with or without a decimal point."""
        if text.startswith(("+", "-")):
            text = text[1:]
        return text.replace(".", "", 1).isdecimal()

    @staticmethod
    def __split_decimal(text: str) -> tuple[str, str]:
        """Splits a string into a tuple of the integer and decimal parts"""
        if "." in text:
            before, after = text.split(".", 1)
            return before, after
        return text, ""

    def to_ascii(self) -> str:
        """Generates a formatted ASCII table

        Returns:
            The generated ASCII table
        """
        # top row of table
        table = self.__top_edge_to_ascii()
        # A vertical span can join the header directly to the footer.
        join_headings = not self.__body and self.__has_vertical_merges
        # add table header
        if self.__header:
            table += self.__content_row_to_ascii(self.__header)
            if not join_headings:
                table += self.__heading_sep_to_ascii(
                    previous_content_row=self.__header,
                    next_content_row=self.__body[0] if self.__body else None,
                )
        # add table body
        if self.__body:
            table += self.__body_to_ascii(self.__body)
        # add table footer
        if self.__footer:
            last_row = self.__body[-1] if self.__body else None
            table += self.__heading_sep_to_ascii(
                previous_content_row=self.__header if join_headings else last_row,
                next_content_row=self.__footer,
            )
            table += self.__content_row_to_ascii(self.__footer)
        # bottom row of table
        table += self.__bottom_edge_to_ascii()
        # reurn ascii table
        return table.strip("\n")


def table2ascii(
    header: Sequence[SupportsStr] | None = None,
    body: Sequence[Sequence[SupportsStr]] | None = None,
    footer: Sequence[SupportsStr] | None = None,
    *,
    first_col_heading: bool = False,
    last_col_heading: bool = False,
    column_widths: Sequence[int | None] | None = None,
    alignments: Sequence[Alignment] | Alignment | None = None,
    number_alignments: Sequence[Alignment] | Alignment | None = None,
    cell_padding: int = 1,
    style: TableStyle = PresetStyle.double_thin_compact,
    use_wcwidth: bool = True,
) -> str:
    """Convert a 2D Python table to ASCII text

    Args:
        header (:data:`Optional <typing.Optional>` [:class:`Sequence <collections.abc.Sequence>` [:class:`SupportsStr`]]):
            List of column values in the table's header row. All values should be :class:`str`
            or support :class:`str` conversion. If not specified, the table will not have a header row.
        body (:data:`Optional <typing.Optional>` [:class:`Sequence <collections.abc.Sequence>` [:class:`Sequence <collections.abc.Sequence>` [:class:`SupportsStr`]]]):
            2-dimensional list of values in the table's body. All values should be :class:`str`
            or support :class:`str` conversion. If not specified, the table will not have a body.
        footer (:data:`Optional <typing.Optional>` [:class:`Sequence <collections.abc.Sequence>` [:class:`SupportsStr`]]):
            List of column values in the table's footer row. All values should be :class:`str`
            or support :class:`str` conversion. If not specified, the table will not have a footer row.
        first_col_heading: Whether to add a header column separator after the first column.
            Defaults to :py:obj:`False`.
        last_col_heading: Whether to add a header column separator before the last column.
            Defaults to :py:obj:`False`.
        column_widths (:data:`Optional <typing.Optional>` [:class:`Sequence <collections.abc.Sequence>` [:data:`Optional <typing.Optional>` [:class:`int`]]]):
            List of widths in characters for each column. Any value of :py:obj:`None`
            indicates that the column width should be determined automatically. If :py:obj:`None`
            is passed instead of a :class:`~collections.abc.Sequence`, all columns will be automatically
            sized. Defaults to :py:obj:`None`.
        alignments: List of alignments for each column
            (ex. [:attr:`Alignment.LEFT`, :attr:`Alignment.CENTER`, :attr:`Alignment.RIGHT`, :attr:`Alignment.DECIMAL`])
            or a single alignment to apply to all columns (ex. :attr:`Alignment.LEFT`).
            If not specified or set to :py:obj:`None`, all columns will be center-aligned.
            Defaults to :py:obj:`None`.

            .. versionchanged:: 1.1.0
                ``alignments`` can now also be specified as a single :class:`Alignment` value to apply to all columns.
        number_alignments: List of alignments for numeric values in each column or a single alignment
            to apply to all columns. This argument can be used to override the alignment of numbers and
            is ignored for non-numeric values. Numeric values include integers, floats, and strings containing only
            :meth:`decimal <str.isdecimal>` characters, optionally prefixed with a sign, and at most one decimal point.
            If not specified or set to :py:obj:`None`, numbers will be aligned based on the ``alignments`` argument.
            Defaults to :py:obj:`None`.

            .. versionadded:: 1.1.0
        cell_padding: The minimum number of spaces to add between the cell content and the column
            separator. If set to ``0``, the cell content will be flush against the column separator.
            Defaults to ``1``.
        style: Table style to use for styling (preset styles can be imported).
            Defaults to :ref:`PresetStyle.double_thin_compact`.
        use_wcwidth: Whether to use :func:`wcwidth.width` to determine the width of each cell instead of
            :func:`len`. The :func:`~wcwidth.width` function takes into account double-width characters
            (East Asian Wide and East Asian Fullwidth) and zero-width characters (combining characters,
            zero-width space, etc.), emoji sequences, and terminal control codes and escape
            sequences, whereas :func:`len` determines the width solely based on the number of
            characters in the string. Defaults to :py:obj:`True`.

            .. versionchanged:: 1.2.0
                ``use_wcwidth`` now uses the :func:`wcwidth.width` function from the ``wcwidth`` package
                instead of :func:`wcwidth.wcswidth` to better handle terminal control codes, escape sequences,
                certain emoji sequences, and other strings with mixed-width characters.
            .. versionadded:: 1.0.0

    Returns:
        The generated ASCII table
    """
    return TableToAscii(
        header,
        body,
        footer,
        Options(
            first_col_heading=first_col_heading,
            last_col_heading=last_col_heading,
            column_widths=column_widths,
            alignments=alignments,
            number_alignments=number_alignments,
            cell_padding=cell_padding,
            style=style,
            use_wcwidth=use_wcwidth,
        ),
    ).to_ascii()
