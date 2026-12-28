import json
from pathlib import Path
from typing import Any

import numpy as np

from quarrygen.constants import (
    WALL_FILE_CREST_DEPTHS_KEY,
    WALL_FILE_DECIMALS,
    WALL_FILE_FORMAT_VERSION,
    WALL_FILE_LODS_KEY,
    WALL_FILE_NAME_KEY,
    WALL_FILE_NORMALS_KEY,
    WALL_FILE_STYLES_KEY,
    WALL_FILE_TRIANGLES_KEY,
    WALL_FILE_UVS_KEY,
    WALL_FILE_VERSION_KEY,
    WALL_FILE_VERTICES_KEY,
)
from quarrygen.services.walls.wall_mesh import WallMesh
from quarrygen.services.walls.wall_section import WallSection


class WallFileWriter:
    def write(self, section: WallSection, folder: Path) -> Path:
        path = folder / f"{section.name}.json"
        document = {
            WALL_FILE_VERSION_KEY: WALL_FILE_FORMAT_VERSION,
            WALL_FILE_NAME_KEY: section.name,
            WALL_FILE_STYLES_KEY: list(section.styles),
            WALL_FILE_LODS_KEY: [self.mesh(lod) for lod in section.lods],
        }
        path.write_text(json.dumps(document), encoding="utf-8")
        return path

    @staticmethod
    def mesh(mesh: WallMesh) -> dict[str, Any]:
        return {
            WALL_FILE_VERTICES_KEY: np.round(mesh.vertices, WALL_FILE_DECIMALS).tolist(),
            WALL_FILE_NORMALS_KEY: np.round(mesh.normals, WALL_FILE_DECIMALS).tolist(),
            WALL_FILE_UVS_KEY: np.round(mesh.uvs, WALL_FILE_DECIMALS).tolist(),
            WALL_FILE_STYLES_KEY: np.round(mesh.styles, WALL_FILE_DECIMALS).tolist(),
            WALL_FILE_CREST_DEPTHS_KEY: np.round(mesh.crest_depths, WALL_FILE_DECIMALS).tolist(),
            WALL_FILE_TRIANGLES_KEY: mesh.triangles.tolist(),
        }
