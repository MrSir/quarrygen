import json
from pathlib import Path

import numpy as np

from quarrygen.constants import WALL_FILE_FORMAT_VERSION
from quarrygen.services.walls.wall_file import WallFileWriter
from quarrygen.services.walls.wall_mesh import WallMesh
from quarrygen.services.walls.wall_section import WallSection


def mesh() -> WallMesh:
    return WallMesh(
        np.array([[1.23456789, 2.0, 3.0]]),
        np.array([[0.0, 0.0, 1.0]]),
        np.array([[0.123456, 4.0]]),
        np.array([[0.25, 0.75]]),
        np.array([5.00006]),
        np.array([[0, 0, 0]]),
    )


def test_write_names_the_file_after_the_section_and_holds_every_lod(tmp_path: Path) -> None:
    path = WallFileWriter().write(WallSection("Upper01", ("sawn",), (mesh(), mesh())), tmp_path)

    expected = {
        "vertices": [[1.2346, 2.0, 3.0]],
        "normals": [[0.0, 0.0, 1.0]],
        "uvs": [[0.1235, 4.0]],
        "styles": [[0.25, 0.75]],
        "crest_depths": [5.0001],
        "triangles": [[0, 0, 0]],
    }
    assert tmp_path / "Upper01.json" == path
    assert {
        "format_version": WALL_FILE_FORMAT_VERSION,
        "name": "Upper01",
        "styles": ["sawn"],
        "lods": [expected, expected],
    } == json.loads(path.read_text(encoding="utf-8"))
