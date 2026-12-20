from __future__ import annotations

import re
from pathlib import Path

import pytest


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    """Сохраняет скриншот страницы, если UI-тест завершился ошибкой."""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")
        if page is not None:
            screenshot_dir = Path("artifacts") / "screenshots"
            screenshot_dir.mkdir(parents=True, exist_ok=True)
            safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", item.name)
            try:
                page.screenshot(
                    path=str(screenshot_dir / f"FAILED_{safe_name}.png"),
                    full_page=True,
                )
            except Exception as exc:
                (screenshot_dir / f"FAILED_{safe_name}.txt").write_text(
                    f"Не удалось сохранить скриншот: {exc}", encoding="utf-8"
                )
