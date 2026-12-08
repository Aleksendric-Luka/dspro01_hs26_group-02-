"""One look for notebook figures and tables, and for exported report figures."""

import hashlib
import html
import re

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from pandas.api.types import is_bool_dtype, is_datetime64_any_dtype, is_numeric_dtype
from pandas.io.formats.format import DataFrameFormatter
from pandas.io.formats.style import Styler

from src import config


def set_matplotlib_style() -> None:
    """Light grid, colour-blind-safe defaults, readable sizes, no top/right spines."""
    sns.set_theme(style="whitegrid", palette="colorblind", context="notebook")
    plt.rcParams.update({
        "figure.figsize": (10, 4.5),
        "axes.spines.top": False,
        "axes.spines.right": False,
        "grid.color": config.COLORS["grid"],
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    })


def save(fig, folder: str, name: str):
    """Save a figure to ``figures/<folder>/<name>.png`` and return the path."""
    path = config.FIGURES_DIR / folder / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    return path


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------
# The neutral grey of VS Code's notebook tables: readable on light and dark themes.
GREY = "130, 130, 130"
# A number as pandas displays it, optionally followed by a percent sign ("52 %").
_NUMBER = re.compile(r"^(?P<number>[-+−]?\d[\d',]*(?:\.(?P<decimals>\d+))?)(?P<unit>\s?%)?$")
_MISSING = {"", "NaN", "nan", "<NA>", "NaT", "None"}
_FIGURE_SPACE = "\u2007"       # as wide as a digit
_PUNCTUATION_SPACE = "\u2008"  # as wide as a decimal point
_WRAP_AT = 32                  # texts and row labels longer than this may wrap
_LONG_HEADER = 15              # a header longer than this and than its values goes onto two lines ...
_SHORT_HEADER = 10             # ... and then, in the same table, every header longer than this as well

_BASE_RULES = [
    ("", "border-collapse: collapse; border-spacing: 0; border: none; margin: 4px 0 12px;"
         " line-height: 1.35; font-variant-numeric: tabular-nums;"),
    ("th", "padding: 4px 8px; border: none; text-align: left; vertical-align: bottom;"),
    ("td", "padding: 4px 8px; border: none; text-align: left; vertical-align: baseline;"),
    ("thead", f"background-color: rgba({GREY}, 0.16);"),
    ("thead tr", "background-color: transparent;"),
    ("thead th", "font-weight: bold; white-space: nowrap;"),
    ("thead tr:last-child th", f"border-bottom: 1px solid rgba({GREY}, 0.6);"),
    ("th.index_name", "white-space: nowrap;"),
    ("tbody th", "font-weight: normal; vertical-align: baseline;"),
    ("tbody tr", "background-color: transparent;"),
    ("tbody tr:nth-child(even)", f"background-color: rgba({GREY}, 0.08);"),
    ("tbody tr:hover", f"background-color: rgba({GREY}, 0.18);"),
]


class Table:
    """A DataFrame in the shared table look; the data itself is not changed."""

    def __init__(self, frame: pd.DataFrame, html_table: str):
        self.frame = frame
        self._html = html_table

    def _repr_html_(self) -> str:
        return self._html

    def __repr__(self) -> str:
        return repr(self.frame)


def table(data: pd.DataFrame | pd.Series) -> Table:
    """Show a DataFrame (or Series) in the shared notebook table look.

    Only the presentation changes. Every value keeps the text pandas displays
    (same rounding, labels and order; long texts are no longer cut off). Texts,
    timestamps and row labels are left-aligned; numbers are right-aligned with
    equally wide digits and aligned decimal points; headers sit above their
    values and long ones break onto two lines; grouped columns are bracketed
    and separated from neighbouring groups.
    """
    frame = data.to_frame() if isinstance(data, pd.Series) else data
    with pd.option_context("display.max_colwidth", None):
        formatter = DataFrameFormatter(frame)
        texts = [[text.strip() for text in formatter.format_col(i)] for i in range(frame.shape[1])]
    kinds = [_kind(frame.iloc[:, i], column) for i, column in enumerate(texts)]
    texts = [_align_decimals(column) if kind == "number" else column for column, kind in zip(texts, kinds)]

    shown = pd.DataFrame({i: [html.escape(text, quote=False) for text in column] for i, column in enumerate(texts)},
                         index=frame.index.copy())
    shown.columns = _column_labels(frame, texts)
    shown.index.names = [_escape(name) for name in shown.index.names]
    column_names = [_escape(name) for name in shown.columns.names]
    # A single index name moves into the empty corner of the header row, next to the column headers
    index_name_in_header = frame.index.nlevels == 1 and frame.index.name is not None and column_names[-1] is None
    if index_name_in_header:
        column_names[-1] = shown.index.names[0]
    shown.columns.names = column_names

    uuid = hashlib.sha1(shown.to_csv().encode()).hexdigest()[:10]
    styler = (Styler(shown, uuid=uuid, cell_ids=False)
              .format_index(escape="html", axis=0))
    if index_name_in_header:
        styler.hide(axis="index", names=True)
    rules = _BASE_RULES + _layout_rules(frame, texts, kinds)
    styler.set_table_styles([{"selector": selector, "props": props} for selector, props in rules])
    return Table(frame, styler.to_html())


def _escape(name):
    return None if name is None else html.escape(str(name), quote=False)


def _escape_label(label):
    return html.escape(label, quote=False) if isinstance(label, str) else label


def _column_labels(frame: pd.DataFrame, texts: list[list[str]]) -> pd.Index:
    """Escaped column labels; long headers of the lowest level get one line break."""
    nested = frame.columns.nlevels > 1
    headers = [label[-1] if nested else label for label in frame.columns]
    widest = [max(map(len, column), default=0) for column in texts]
    splits = [_split_header(header) if isinstance(header, str) else None for header in headers]
    wrap_table = any(split and len(header) > max(width, _LONG_HEADER)
                     for header, width, split in zip(headers, widest, splits))
    lowest = []
    for header, width, split in zip(headers, widest, splits):
        if wrap_table and split and len(header) > max(width, _SHORT_HEADER):
            lowest.append("<br>".join(html.escape(line, quote=False) for line in split))
        else:
            lowest.append(_escape_label(header))
    if not nested:
        return pd.Index(lowest, name=frame.columns.name)
    upper = [tuple(_escape_label(part) for part in label[:-1]) for label in frame.columns]
    return pd.MultiIndex.from_tuples([u + (l,) for u, l in zip(upper, lowest)], names=frame.columns.names)


def _split_header(header: str) -> tuple[str, str] | None:
    """Where to break a header into two lines of similar length.

    Never inside brackets and never in front of a symbol such as "+", "·" or "±";
    a trailing unit like "(MW)" gets its own line when that costs little width.
    """
    words = header.split(" ")
    options = []
    for k in range(1, len(words)):
        first, second = " ".join(words[:k]), " ".join(words[k:])
        if second[:1].isalnum() or second.startswith("("):
            options.append((first, second, first.count("(") > first.count(")")))
    options = [option for option in options if not option[2]] or options
    if not options:
        return None
    width = lambda option: max(len(option[0]), len(option[1]))
    best = min(options, key=width)
    units = [option for option in options if option[1].startswith("(") and width(option) <= width(best) + 3]
    first, second, _ = units[0] if units else best
    return first, second


def _kind(column: pd.Series, texts: list[str]) -> str:
    """'number', 'time' or 'text': decides alignment and wrapping of a column."""
    if is_bool_dtype(column.dtype):
        return "text"
    if is_datetime64_any_dtype(column.dtype):
        return "time"
    if is_numeric_dtype(column.dtype):
        return "number"
    filled = [text for text in texts if text not in _MISSING]
    return "number" if filled and all(_NUMBER.match(text) for text in filled) else "text"


def _align_decimals(texts: list[str]) -> list[str]:
    """Pad shorter decimals with invisible digit-wide spaces so the decimal points line up."""
    matches = [_NUMBER.match(text) for text in texts]
    widest = max((len(match["decimals"] or "") for match in matches if match), default=0)
    if widest == 0:
        return texts
    aligned = []
    for text, match in zip(texts, matches):
        if match is None:
            aligned.append(text)
            continue
        decimals = len(match["decimals"] or "")
        pad = _FIGURE_SPACE * (widest - decimals) if decimals else _PUNCTUATION_SPACE + _FIGURE_SPACE * widest
        aligned.append(match["number"] + pad + (match["unit"] or ""))
    return aligned


def _layout_rules(frame: pd.DataFrame, texts: list[list[str]], kinds: list[str]) -> list[tuple[str, str]]:
    """CSS rules that depend on the content: alignment, wrapping and column groups."""
    rules = []
    header_levels = frame.columns.nlevels
    last = header_levels - 1

    # Names of column levels in the corner describe the headers to their right
    for row, name in enumerate(frame.columns.names, start=1):
        if name is not None:
            rules.append((f"thead tr:nth-child({row}) th.index_name", "text-align: right; font-style: italic; font-weight: normal;"))

    labels = [str(label) for label in frame.index]
    if max(map(len, labels), default=0) > _WRAP_AT:
        rules.append(("tbody th", "white-space: normal; min-width: 24ch;"))
    else:
        rules.append(("tbody th", "white-space: nowrap;"))

    for j, (column, kind) in enumerate(zip(texts, kinds)):
        heading = f"th.col_heading.level{last}.col{j}"
        if kind == "number":
            rules.append((f"td.col{j}", "text-align: right; white-space: nowrap;"))
            rules.append((heading, "text-align: right;"))
        elif kind == "time" or max(map(len, column), default=0) <= _WRAP_AT:
            rules.append((f"td.col{j}", "white-space: nowrap;"))
        else:
            rules.append((f"td.col{j}", "white-space: normal; min-width: 24ch;"))

    if header_levels > 1:
        # Group headers: centred over their columns and underlined; a thin line separates the groups
        for level in range(last):
            rules.append((f"th.col_heading.level{level}", "text-align: center; white-space: nowrap; position: relative;"))
            rules.append((f"th.col_heading.level{level}::after",
                          f'content: ""; position: absolute; left: 8px; right: 8px; bottom: 2px;'
                          f" border-bottom: 1px solid rgba({GREY}, 0.7);"))
        groups = frame.columns.get_level_values(0)
        for j in range(1, frame.shape[1]):
            if groups[j] != groups[j - 1]:
                rules.append((f"th.col{j}", f"border-left: 1px solid rgba({GREY}, 0.35);"))
                rules.append((f"td.col{j}", f"border-left: 1px solid rgba({GREY}, 0.35);"))
    return rules
