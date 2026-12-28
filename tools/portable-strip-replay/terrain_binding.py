"""Load the terrain replay with its frozen half-tangent coefficients."""

from hashlib import sha256
from importlib.abc import Loader, MetaPathFinder
from importlib.machinery import PathFinder
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys


TERRAIN = Path("successors/terrain-strip-coverage-v1")
RUN_PIN = "39e41ccb6e5455ef45e7cc53280aaaa7f4f4dcc4840ac93b25662243c53b70fd"
PLAN_PIN = "17492840ff73b412d1c913d0d5e03dd3df7e6561438cd3913241ce680d99d1b1"


def pinned_bytes(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"frozen terrain input differs: {path.name}")
    return raw


def camera_tangents(repo):
    plan = json.loads(pinned_bytes(repo / TERRAIN / "protocol.json", PLAN_PIN))
    catalog = Path("component_cards/catalog.json")
    cards = json.loads(pinned_bytes(repo / catalog, plan["source_files_sha256"][str(catalog)]))
    registered = plan["half_tangent_hex"]
    angles = {}
    for sensor in cards["sensors"]:
        fov = sensor["parameters"]["fov"]
        half_angle = fov["value"] / 2
        if fov["unit"] != "rad" or sensor["frame"] != "body_nadir" or half_angle in angles:
            raise ValueError("unexpected frozen camera field of view")
        angles[half_angle] = float.fromhex(registered[sensor["sensor_id"]])
    return angles


class FrozenTerrainLoader(Loader):
    def __init__(self, repo):
        self.repo = repo
        self.path = repo / TERRAIN / "run.py"

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        source = pinned_bytes(self.path, RUN_PIN)
        angles = camera_tangents(self.repo)
        exec(compile(source, str(self.path), "exec"), module.__dict__)
        module.tan = angles.__getitem__


class FrozenTerrainFinder(MetaPathFinder):
    def __init__(self, repo):
        self.loader = FrozenTerrainLoader(repo)

    def find_spec(self, fullname, path=None, target=None):
        if fullname != "run":
            return None
        spec = PathFinder.find_spec(fullname, path, target)
        if spec is not None and spec.origin and Path(spec.origin).resolve() == self.loader.path:
            return spec_from_file_location(fullname, self.loader.path, loader=self.loader)
        return None


def install(repo):
    sys.meta_path.insert(0, FrozenTerrainFinder(repo))


def replay_terrain(repo):
    loader = FrozenTerrainLoader(repo)
    spec = spec_from_file_location("frozen_terrain_run", loader.path, loader=loader)
    module = module_from_spec(spec)
    sys.path.insert(0, str(loader.path.parent))
    loader.exec_module(module)
    module.main()
