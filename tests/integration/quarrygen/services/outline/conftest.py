from pathlib import Path

import pytest

from quarrygen.services.layout.layout_file import load_layout
from quarrygen.services.layout.quarry_layout import QuarryLayout


@pytest.fixture(scope="session")
def circle_layout(circle_layout_path: Path) -> QuarryLayout:
    return load_layout(circle_layout_path)


@pytest.fixture(scope="session")
def rounded_rectangle_layout(rounded_rectangle_layout_path: Path) -> QuarryLayout:
    return load_layout(rounded_rectangle_layout_path)
