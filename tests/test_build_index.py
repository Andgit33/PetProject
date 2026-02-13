import json
from pathlib import Path

import numpy as np

import src.build_index as build_index_module
from src.build_index import DestinationIndex


class TinyIndex(DestinationIndex):
    def _initialize_model(self):
        self.model = object()

    def _embed_text(self, text):
        vec = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        return vec / np.linalg.norm(vec)

    def _geocode_destination(self, destination):
        return 10.1, 20.2


def _patch_paths(monkeypatch, tmp_path: Path):
    destinations_dir = tmp_path / "destinations"
    derived_dir = tmp_path / "derived"
    index_dir = derived_dir / "index"

    destinations_dir.mkdir(parents=True)
    index_dir.mkdir(parents=True)

    index_path = index_dir / "index"
    destinations_path = index_dir / "destinations.json"
    geocode_cache = derived_dir / "geocode_cache.json"

    monkeypatch.setattr(build_index_module, "DESTINATIONS_DIR", destinations_dir)
    monkeypatch.setattr(build_index_module, "INDEX_PATH", index_path)
    monkeypatch.setattr(build_index_module, "DESTINATIONS_PATH", destinations_path)
    monkeypatch.setattr(build_index_module, "GEOCODE_CACHE_PATH", geocode_cache)
    monkeypatch.setattr(
        build_index_module,
        "INDEX_ARTIFACT_PATHS",
        [
            destinations_path,
            index_path.with_suffix(".activities.idx"),
            index_path.with_suffix(".scenery.idx"),
            index_path.with_suffix(".amenities.idx"),
            index_path.with_suffix(".location.idx"),
        ],
    )

    return destinations_dir, geocode_cache


def test_build_index_does_not_mutate_source_files(monkeypatch, tmp_path):
    destinations_dir, geocode_cache = _patch_paths(monkeypatch, tmp_path)

    source_file = destinations_dir / "01_demo.json"
    source_payload = {
        "name": "Demo Place",
        "location": "Demo Region",
        "state": None,
        "country": "Nowhere",
        "description": "Demo",
        "activities": ["hiking"],
        "scenery": ["mountains"],
        "amenities": ["hotels"],
        "best_season": ["summer"],
        "nearby_attractions": [],
        "keywords": [],
    }
    source_file.write_text(json.dumps(source_payload))

    index = TinyIndex()
    index.build_index()

    reloaded_source = json.loads(source_file.read_text())
    assert "latitude" not in reloaded_source
    assert "longitude" not in reloaded_source

    cache_payload = json.loads(geocode_cache.read_text())
    assert cache_payload


def test_load_index_rebuilds_when_artifacts_missing(monkeypatch, tmp_path):
    _patch_paths(monkeypatch, tmp_path)

    index = TinyIndex()
    rebuilt = {"called": False}

    def _fake_build():
        rebuilt["called"] = True

    monkeypatch.setattr(index, "build_index", _fake_build)
    index.load_index()

    assert rebuilt["called"] is True
