"""Page actions run after the challenge is solved (sinteselabs fork).

A request may carry ``actions``: click a tab, wait for what it loads, capture
the HTML. They run on the same page that passed the challenge, so a site whose
content sits behind clicks is read in one request. Without ``actions`` the
endpoint behaves exactly like upstream Byparr.

Kept in its own module so merges from upstream rarely touch it.
"""

from __future__ import annotations

from typing import Literal

from playwright.async_api import Page
from pydantic import BaseModel, Field

from src.utils import TimeoutTimer, remaining_ms

MAX_ACTIONS = 20


class PageAction(BaseModel):
    type: Literal["click", "wait_for", "capture"]
    text: str | None = Field(
        default=None, description="Visible text of the element (exact, trimmed)."
    )
    selector: str | None = Field(
        default=None, description="CSS or XPath (xpath=...) selector."
    )
    timeout: int | None = Field(
        default=None,
        description="Seconds for this action; defaults to what is left of maxTimeout.",
    )


def _locator(page: Page, action: PageAction):
    if action.selector:
        return page.locator(action.selector).first
    if action.text:
        return page.get_by_text(action.text, exact=True).first
    msg = f"'{action.type}' needs 'text' or 'selector'"
    raise ValueError(msg)


def _timeout_ms(action: PageAction, timer: TimeoutTimer) -> float:
    left = remaining_ms(timer)
    if action.timeout is None:
        return left
    return min(left, action.timeout * 1000)


async def run_actions(
    page: Page, actions: list[PageAction], timer: TimeoutTimer
) -> list[str]:
    """Run ``actions`` in order; return the HTML of every ``capture``."""
    captures: list[str] = []
    for action in actions:
        if action.type == "capture":
            captures.append(await page.content())
            continue
        locator = _locator(page, action)
        timeout = _timeout_ms(action, timer)
        if action.type == "click":
            await locator.click(timeout=timeout)
        else:
            await locator.wait_for(state="visible", timeout=timeout)
    return captures
