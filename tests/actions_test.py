from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from invisible_playwright.async_api import TimeoutError as PlaywrightTimeoutError

from src.actions import PageAction, run_actions
from src.endpoints import _run_actions
from src.models import LinkRequest
from src.utils import BrowserDepClass, TimeoutTimer


def _page(html: list[str]) -> MagicMock:
    page = MagicMock()
    page.content = AsyncMock(side_effect=html)
    locator = MagicMock()
    locator.click = AsyncMock()
    locator.wait_for = AsyncMock()
    page.get_by_text.return_value.first = locator
    page.locator.return_value.first = locator
    return page


@pytest.mark.asyncio
async def test_actions_click_wait_and_capture_in_order():
    page = _page(["<fases/>", "<decisoes/>"])
    actions = [
        PageAction(type="click", text="Fases"),
        PageAction(type="wait_for", selector="table"),
        PageAction(type="capture"),
        PageAction(type="click", text="Decisões"),
        PageAction(type="capture"),
    ]

    captures = await run_actions(page, actions, TimeoutTimer(duration=30))

    assert captures == ["<fases/>", "<decisoes/>"]
    page.get_by_text.assert_any_call("Fases", exact=True)
    page.get_by_text.assert_any_call("Decisões", exact=True)
    page.locator.assert_called_once_with("table")


@pytest.mark.asyncio
async def test_action_timeout_is_capped_by_max_timeout():
    page = _page([])
    timer = TimeoutTimer(duration=5)

    await run_actions(page, [PageAction(type="click", text="Fases", timeout=60)], timer)

    timeout = page.get_by_text.return_value.first.click.call_args.kwargs["timeout"]
    assert timeout <= 5000


@pytest.mark.asyncio
async def test_click_without_target_is_422():
    dep = BrowserDepClass(page=_page([]), context=MagicMock())
    request = LinkRequest(url="https://example.com", actions=[{"type": "click"}])

    with pytest.raises(HTTPException) as exc:
        await _run_actions(dep, request, TimeoutTimer(duration=5))
    assert exc.value.status_code == 422


@pytest.mark.asyncio
async def test_action_timeout_is_408():
    page = _page([])
    page.get_by_text.return_value.first.wait_for = AsyncMock(
        side_effect=PlaywrightTimeoutError("slow")
    )
    dep = BrowserDepClass(page=page, context=MagicMock())
    request = LinkRequest(
        url="https://example.com", actions=[{"type": "wait_for", "text": "Fases"}]
    )

    with pytest.raises(HTTPException) as exc:
        await _run_actions(dep, request, TimeoutTimer(duration=5))
    assert exc.value.status_code == 408


@pytest.mark.asyncio
async def test_no_actions_touches_nothing():
    page = _page([])
    dep = BrowserDepClass(page=page, context=MagicMock())

    assert await _run_actions(dep, LinkRequest(url="https://example.com"), TimeoutTimer(duration=5)) == []
    page.content.assert_not_called()
