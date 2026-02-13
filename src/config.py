from pathlib import Path
import os

# Base directories
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
DERIVED_DIR = DATA_DIR / "derived"

# Input directories
DESTINATIONS_DIR = DATA_DIR / "destinations"

# Output directories
INDEX_PATH = DERIVED_DIR / "index" / "index"
DESTINATIONS_PATH = DERIVED_DIR / "index" / "destinations.json"
GEOCODE_CACHE_PATH = DERIVED_DIR / "geocode_cache.json"
INDEX_ARTIFACT_PATHS = [
    DESTINATIONS_PATH,
    INDEX_PATH.with_suffix(".activities.idx"),
    INDEX_PATH.with_suffix(".scenery.idx"),
    INDEX_PATH.with_suffix(".amenities.idx"),
    INDEX_PATH.with_suffix(".location.idx"),
]

# Model paths
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-MiniLM-L3-v2"

# Environment variables to prevent threading issues
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

# Matching weights for different aspects
MATCH_WEIGHTS = {
    "activities": 0.4,
    "scenery": 0.3,
    "amenities": 0.2,
    "location": 0.1
}

# Create necessary directories
for dir_path in [DERIVED_DIR, INDEX_PATH.parent, GEOCODE_CACHE_PATH.parent]:
    dir_path.mkdir(parents=True, exist_ok=True)
