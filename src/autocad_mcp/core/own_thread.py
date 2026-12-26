"""A blocking call on a thread of its own, which never holds up the server's exit (D-184).

``asyncio.to_thread`` uses a pool whose threads Python waits for before it
ends. A question to the modeller blocks for as long as he takes, up to nine
minutes: with its chat's program gone, the server would stay that long.
"""

from __future__ import annotations

import asyncio
import contextvars
import threading
from collections.abc import Callable
from typing import Any, TypeVar

T = TypeVar("T")


async def own_thread(fn: Callable[..., T], *args: Any) -> T:
    """``fn(*args)`` on a daemon thread, awaited here."""
    loop = asyncio.get_running_loop()
    answer: asyncio.Future = loop.create_future()
    context = contextvars.copy_context()

    def told(ok: bool, result: Any) -> None:
        if answer.done():
            return
        if ok:
            answer.set_result(result)
        else:
            answer.set_exception(result)

    def work() -> None:
        try:
            ok, result = True, context.run(fn, *args)
        except Exception as exc:  # noqa: BLE001 - raised where it is awaited
            ok, result = False, exc
        try:
            loop.call_soon_threadsafe(told, ok, result)
        except RuntimeError:
            pass  # the server has closed: nobody is left to tell

    threading.Thread(target=work, name="heron-ask", daemon=True).start()
    return await answer
