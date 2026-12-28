"""Code shapes that a line tracer can read wrongly (plan 264, T0). `run()` runs each line with
code but one, which the comment `cover: miss` marks. `test_cover.py` asserts that the tracer
reports exactly that line. Keep the syntax valid on Python 3.10.
"""
from __future__ import annotations

import asyncio
import contextlib
import functools

TOTAL = 0


def decorate(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper


@decorate
def annotated(
    first: int,
    second: int = 2,
) -> int:
    return (
        first
        + second
    )


def seeded(flag: bool) -> str:
    if flag:
        return "missed"  # cover: miss
    return "ran"


def branches(value: int) -> str:
    if value < 0:
        kind = "negative"
    elif value == 0:
        kind = "zero"
    else:
        kind = "positive"
    return (
        kind.upper()
        if value % 2
        else kind
    )


def loops() -> list[int]:
    out = []
    for i in range(5):
        if i == 1:
            continue
        if i == 4:
            break
        out.append(i)
    for i in range(2):
        out.append(i)
    else:
        out.append(-1)
    n = 0
    while n < 2:
        n += 1
    else:
        out.append(n)
    for _ in (1,):
        pass
    else:
        out.append(99)
    return out


def comprehensions() -> int:
    squares = [x * x for x in range(4)
               if x != 2]
    table = {x: str(x)
             for x in squares}
    unique = {len(text) for text in table.values()}
    lazy = (x + 1
            for x in unique)
    pick = lambda item: item * 2  # noqa: E731
    return sum(map(pick, lazy))


def generator():
    try:
        yield 1
        yield 2
    finally:
        global TOTAL
        TOTAL += 1


def errors(fail: bool) -> str:
    try:
        if fail:
            raise ValueError("no")
        state = "clean"
    except ValueError as exc:
        state = str(exc)
    else:
        state += " else"
    finally:
        state += " finally"
    try:
        return state
    finally:
        del fail


class Managed:
    kind = "manager"

    def __init__(self) -> None:
        self.events: list[str] = []

    def __enter__(self) -> "Managed":
        self.events.append("enter")
        return self

    def __exit__(self, *exc) -> bool:
        self.events.append("exit")
        return True

    @property
    def count(self) -> int:
        return len(self.events)

    @staticmethod
    def name() -> str:
        return "managed"


def managers() -> int:
    with (
        Managed() as one,
        Managed() as two,
    ):
        one.events.append("body")
        raise RuntimeError("swallowed")
    with contextlib.suppress(KeyError):
        {}["absent"]
    with Managed() as three:
        pass
    return one.count + two.count + three.count


def matched(value: object) -> str:
    match value:
        case int() if value > 1:
            return "big"
        case int():
            return "int"
        case [first, *_]:
            return f"list {first}"
        case {"key": inner}:
            return f"map {inner}"
        case _:
            return "other"


async def waits() -> int:
    await asyncio.sleep(0)
    values = [x async for x in agen()]
    return len(values)


async def agen():
    for item in (1, 2):
        yield item


def closure() -> int:
    count = 0

    def bump(step: int = 1) -> None:
        nonlocal count
        count += step

    bump()
    bump(
        step=2,
    )
    assert count == 3, "the closure counts"
    if (total := count * 2) > 5:
        count = total
    return count


def run() -> list[object]:
    return [
        annotated(1), seeded(False), branches(-1), branches(0), branches(3), branches(2), loops(),
        comprehensions(), list(generator()), errors(True), errors(False), managers(), Managed.name(),
        Managed.kind, matched(5), matched(1), matched([7, 8]), matched({"key": "v"}), matched(None),
        asyncio.run(waits()), closure(),
    ]
