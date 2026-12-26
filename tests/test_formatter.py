from __future__ import annotations

from collections.abc import Callable
from datetime import date
from datetime import datetime
from datetime import time
from datetime import timedelta

import py
import pytest
import pytz
from click.testing import CliRunner
from freezegun import freeze_time

from tests.helpers import pyicu_sensitive
from todoman.cli import cli
from todoman.formatters import DefaultFormatter
from todoman.formatters import HumanizedFormatter
from todoman.formatters import rgb_to_ansi


@pyicu_sensitive
@pytest.mark.parametrize("interval", [(65, "in a minute"), (-10800, "3 hours ago")])
@pytest.mark.parametrize("tz", ["CET", "HST"])
@freeze_time("2017-03-25")
def test_humanized_datetime(
    runner: CliRunner,
    create: Callable,
    interval: tuple[int, str],
    now_for_tz: Callable[[str], datetime],
    tz: str,
) -> None:
    seconds, expected = interval
    due = now_for_tz(tz) + timedelta(seconds=seconds)
    create(
        "test.ics",
        "SUMMARY:Hi human!\nDUE;VALUE=DATE-TIME;TZID={}:{}\n".format(
            tz, due.strftime("%Y%m%dT%H%M%S")
        ),
    )

    result = runner.invoke(cli, ["--humanize", "list", "--status", "ANY"])
    assert not result.exception
    assert expected in result.output


@pyicu_sensitive
@pytest.mark.parametrize("interval", [(65, "today"), (-10800, "today")])
@pytest.mark.parametrize("tz", ["CET", "HST"])
@freeze_time("2017-03-25 18:00:00")
def test_humanized_date(
    runner: CliRunner,
    create: Callable,
    interval: tuple[int, str],
    now_for_tz: Callable[[str], datetime],
    tz: str,
) -> None:
    seconds, expected = interval
    due = now_for_tz(tz) + timedelta(seconds=seconds)
    create(
        "test.ics",
        "SUMMARY:Hi human!\nDUE;VALUE=DATE:{}\n".format(due.strftime("%Y%m%d")),
    )

    result = runner.invoke(cli, ["--humanize", "list", "--status", "ANY"])
    assert not result.exception
    assert expected in result.output


def test_format_priority(default_formatter: DefaultFormatter) -> None:
    assert default_formatter.format_priority(None) == "none"
    assert default_formatter.format_priority(0) == "none"
    assert default_formatter.format_priority(5) == "medium"
    for i in range(1, 5):
        assert default_formatter.format_priority(i) == "high"
    for i in range(6, 10):
        assert default_formatter.format_priority(i) == "low"

    with pytest.raises(ValueError, match="priority is an invalid value"):
        assert default_formatter.format_priority(12)


def test_format_priority_compact(default_formatter: DefaultFormatter) -> None:
    assert default_formatter.format_priority_compact(None) == ""
    assert default_formatter.format_priority_compact(0) == ""
    assert default_formatter.format_priority_compact(5) == "!!"
    for i in range(1, 5):
        assert default_formatter.format_priority_compact(i) == "!!!"
    for i in range(6, 10):
        assert default_formatter.format_priority_compact(i) == "!"

    with pytest.raises(ValueError, match="priority is an invalid value"):
        assert default_formatter.format_priority_compact(12)


def test_format_date(default_formatter: DefaultFormatter) -> None:
    assert default_formatter.format_datetime(date(2017, 3, 4)) == "2017-03-04"


def test_format_datetime(default_formatter: DefaultFormatter) -> None:
    assert (
        default_formatter.format_datetime(datetime(2017, 3, 4, 17, 00))
        == "2017-03-04 17:00"
    )
    assert default_formatter.format_datetime(None) == ""


def test_detailed_format(runner: CliRunner, todo_factory: Callable) -> None:
    todo_factory(
        description=(
            "Test detailed formatting\nThis includes multiline descriptions\nBlah!"
        ),
        location="Over the hills, and far away",
    )

    # TODO:use formatter instead of runner?
    result = runner.invoke(cli, ["show", "1"])
    expected = [
        "[ ] 1  (no due date) YARR! @default",
        "",
        "Description:",
        "Test detailed formatting",
        "This includes multiline descriptions",
        "Blah!",
        "",
        "Location: Over the hills, and far away",
    ]

    assert not result.exception
    assert result.output.strip().splitlines() == expected


def test_parse_time(default_formatter: DefaultFormatter) -> None:
    tz = pytz.timezone("CET")
    parsed = default_formatter.parse_datetime("12:00")
    expected = datetime.combine(
        date.today(),
        time(hour=12, minute=0),
    ).replace(tzinfo=tz)
    assert parsed == expected


def test_parse_datetime(default_formatter: DefaultFormatter) -> None:
    tz = pytz.timezone("CET")

    parsed = default_formatter.parse_datetime("2017-03-05")
    assert parsed == date(2017, 3, 5)

    parsed = default_formatter.parse_datetime("2017-03-05 12:00")
    assert parsed == datetime(2017, 3, 5, 12).replace(tzinfo=tz)

    # Notes. will round to the NEXT matching date, so we need to freeze time
    # for this one:
    with freeze_time("2017-03-04"):
        parsed = default_formatter.parse_datetime("Mon Mar  6 22:50:52 -03 2017")
    assert parsed == datetime(2017, 3, 6, 20, 17).replace(tzinfo=tz)

    assert default_formatter.parse_datetime("") is None

    assert default_formatter.parse_datetime(None) is None


def test_humanized_parse_datetime(humanized_formatter: HumanizedFormatter) -> None:
    tz = pytz.timezone("CET")

    humanized_formatter.now = datetime(2017, 3, 6, 22, 17).replace(tzinfo=tz)
    dt = datetime(2017, 3, 6, 20, 17).replace(tzinfo=tz)

    assert humanized_formatter.format_datetime(dt) == "2 hours ago"
    assert humanized_formatter.format_datetime(None) == ""


def test_simple_action(
    default_formatter: DefaultFormatter,
    todo_factory: Callable,
) -> None:
    todo = todo_factory()
    assert default_formatter.simple_action("Delete", todo) == 'Delete "YARR!"'


def test_formatting_parsing_consitency(default_formatter: DefaultFormatter) -> None:
    tz = pytz.timezone("CET")
    dt = datetime(2017, 3, 8, 21, 6).replace(tzinfo=tz)

    formatted = default_formatter.format_datetime(dt)
    assert formatted is not None
    assert isinstance(formatted, str)  # FIXME: see default_formatter.format_datetime
    assert default_formatter.parse_datetime(formatted) == dt


def test_rgb_to_ansi() -> None:
    assert rgb_to_ansi(None) is None
    assert rgb_to_ansi("#8ab6d") is None
    assert rgb_to_ansi("#8ab6d2f") == "\x1b[38;2;138;182;210m"
    assert rgb_to_ansi("red") is None
    assert rgb_to_ansi("#8ab6d2") == "\x1b[38;2;138;182;210m"


def test_format_multiple_with_list(
    default_formatter: DefaultFormatter,
    todo_factory: Callable,
) -> None:
    todo = todo_factory()
    assert todo.list
    assert (
        default_formatter.compact_multiple([todo])
        == "[ ] 1 \x1b[35m\x1b[0m \x1b[37m(no due date)\x1b[0m YARR! @default\x1b[0m"
    )


def test_format_multiple_without_list(
    default_formatter: DefaultFormatter,
    todo_factory: Callable,
) -> None:
    todo = todo_factory()
    todo.list = None
    assert not todo.list
    with pytest.raises(ValueError, match="Cannot format todo without a list"):
        default_formatter.compact_multiple([todo])


@pytest.mark.parametrize("marker", ["[R] ", ""])
def test_configured_recurring_marker(
    runner: CliRunner, create: Callable, config: py.path.local, marker: str
) -> None:
    config.write(f"repeat_symbol = {marker!r}\n", "a")
    create("rec.ics", "UID:recur\nSUMMARY:Water plants\nRRULE:FREQ=DAILY\n")
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0, result.output
    assert marker + "Water plants" in result.output
    assert "⟳" not in result.output


def test_default_recurring_marker(runner: CliRunner, create: Callable) -> None:
    create("rec.ics", "UID:recur\nSUMMARY:Water plants\nRRULE:FREQ=DAILY\n")
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0, result.output
    assert "⟳Water plants" in result.output
