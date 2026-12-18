"""Regression test for concurrent CTM configuration entry setup."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from custom_components import china_telecom


async def test_three_accounts_register_the_same_card_only_once(monkeypatch):
    registered = False

    async def register_static_paths(paths):
        nonlocal registered
        await asyncio.sleep(0)
        if registered:
            raise RuntimeError("Added route will never be executed, method GET is already registered")
        registered = True

    async def setup_component(*args):
        await asyncio.sleep(0)

    async def executor_job(*args):
        await asyncio.sleep(0)
        return "test-version"

    hass = SimpleNamespace(
        data={},
        config=SimpleNamespace(path=lambda *parts: "/".join(parts)),
        http=SimpleNamespace(async_register_static_paths=AsyncMock(side_effect=register_static_paths)),
        config_entries=SimpleNamespace(async_forward_entry_setups=AsyncMock()),
        async_add_executor_job=executor_job,
    )
    monkeypatch.setattr(china_telecom, "async_setup_component", setup_component)
    inject_card = MagicMock()
    monkeypatch.setattr(china_telecom, "add_extra_js_url", inject_card)
    entries = [
        SimpleNamespace(
            entry_id=f"test-{index}", data={}, async_on_unload=lambda _: None,
            add_update_listener=lambda _: None,
        )
        for index in range(3)
    ]
    results = await asyncio.gather(
        *(china_telecom.async_setup_entry(hass, entry) for entry in entries),
        return_exceptions=True,
    )
    assert results == [True, True, True]
    hass.http.async_register_static_paths.assert_awaited_once()
    inject_card.assert_called_once()
    assert hass.config_entries.async_forward_entry_setups.await_count == 3
