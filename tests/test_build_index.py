import json
import os
from pathlib import Path

import numpy as np
import pytest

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


class ZeroCoordIndex(TinyIndex):
    def _geocode_destination(self, destination):
        return 0.0, 20.2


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


def test_build_index_persists_zero_latitude(monkeypatch, tmp_path):
    destinations_dir, geocode_cache = _patch_paths(monkeypatch, tmp_path)

    source_file = destinations_dir / "01_demo.json"
    source_file.write_text(
        json.dumps(
            {
                "name": "Demo Place",
                "location": "Demo Region",
                "country": "Nowhere",
                "description": "Demo",
                "activities": ["hiking"],
                "scenery": ["mountains"],
                "amenities": ["hotels"],
                "best_season": ["summer"],
                "nearby_attractions": [],
                "keywords": [],
            }
        )
    )

    index = ZeroCoordIndex()
    index.build_index()

    payload = json.loads(geocode_cache.read_text())
    coords = next(iter(payload.values()))
    assert coords["latitude"] == 0.0
    assert coords["longitude"] == 20.2


def test_initialize_model_restores_hf_hub_offline_on_failure(monkeypatch):
    index = DestinationIndex()
    monkeypatch.setenv("HF_HUB_OFFLINE", "keep-me")

    class FailingTransformer:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("boom")

    monkeypatch.setattr(build_index_module, "SentenceTransformer", FailingTransformer)

    with pytest.raises(RuntimeError, match="Failed to initialize model"):
        index._initialize_model()

    assert os.environ.get("HF_HUB_OFFLINE") == "keep-me"


def test_initialize_model_restores_hf_hub_offline_on_success(monkeypatch, tmp_path):
    index = DestinationIndex()
    index.model_path = "sentence-transformers/custom-model"
    monkeypatch.setenv("HF_HUB_OFFLINE", "restore-this")
    monkeypatch.setattr(build_index_module, "BASE_DIR", tmp_path)

    cache_dir = tmp_path / "cache" / "sentence-transformers" / "custom-model"
    cache_dir.mkdir(parents=True)
    (cache_dir / "config.json").write_text("{}")
    (cache_dir / "modules.json").write_text("{}")

    class FakeTransformer:
        def __init__(self, *args, **kwargs):
            pass

        def eval(self):
            return self

        def parameters(self):
            return []

    monkeypatch.setattr(build_index_module, "SentenceTransformer", FakeTransformer)

    index._initialize_model()

    assert isinstance(index.model, FakeTransformer)
    assert os.environ.get("HF_HUB_OFFLINE") == "restore-this"


def test_load_index_rebuilds_for_corrupted_artifacts(monkeypatch, tmp_path):
    _, _ = _patch_paths(monkeypatch, tmp_path)
    index = TinyIndex()

    # Create artifact files so _artifacts_exist passes.
    build_index_module.DESTINATIONS_PATH.write_text("{not-json")
    for path in build_index_module.INDEX_ARTIFACT_PATHS[1:]:
        path.write_text("placeholder")

    rebuilt = {"called": False}

    def _fake_build():
        rebuilt["called"] = True

    monkeypatch.setattr(index, "build_index", _fake_build)
    index.load_index()

    assert rebuilt["called"] is True


def test_load_index_propagates_unexpected_errors(monkeypatch, tmp_path):
    _, _ = _patch_paths(monkeypatch, tmp_path)
    index = TinyIndex()

    build_index_module.DESTINATIONS_PATH.write_text("[]")
    for path in build_index_module.INDEX_ARTIFACT_PATHS[1:]:
        path.write_text("placeholder")

    def _raise_key_error(*_args, **_kwargs):
        raise KeyError("bad")

    monkeypatch.setattr(build_index_module.faiss, "read_index", _raise_key_error)

    with pytest.raises(KeyError):
        index.load_index()
