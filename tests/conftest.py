"""Shared fixtures."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Optional

import pytest

# Importing parts of nuvel runs load_dotenv(), which walks up from the package and would copy
# a `.env` above the checkout (a worktree inside another clone) into os.environ, for this
# process and every subprocess a test starts. python-dotenv 1.2 reads this switch.
os.environ["PYTHON_DOTENV_DISABLED"] = "1"

_TEMP_ROOT = Path(tempfile.gettempdir()).resolve()


def hermetic_find_env_file(start: Path) -> Optional[Path]:
    """doctor._find_env_file, minus every directory outside the temp root."""
    for directory in (start, *start.parents):
        if not directory.resolve().is_relative_to(_TEMP_ROOT):
            return None
        if os.path.isfile(directory / ".env"):
            return directory / ".env"
    return None


@pytest.fixture(autouse=True)
def _isolate_feedback_dir(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    """Trace discovery reads the feedback store's `_runs`; never the developer's real one."""
    monkeypatch.setenv("NUVEL_FEEDBACK_DIR", str(tmp_path_factory.mktemp("feedback") / "none"))


@pytest.fixture(autouse=True)
def _isolate_platform_sync(monkeypatch: pytest.MonkeyPatch) -> None:
    """Never write fixtures to the developer's database: these beat what a `.env` sets."""
    monkeypatch.setenv("NUVEL_PLATFORM_SYNC", "")
    monkeypatch.setenv("NUVEL_PLATFORM_DATABASE_URL", "")


@pytest.fixture(autouse=True)
def _isolate_doctor_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """Doctor walks up for a `.env` as load_dotenv() does; in tests it stops at the temp root.

    Without this, a checkout inside a folder that has a `.env` (a worktree in another clone)
    lends that file's keys to every test, and doctor goes on to probe the providers.
    """
    from nuvel import doctor

    monkeypatch.setattr(doctor, "_find_env_file", hermetic_find_env_file)
