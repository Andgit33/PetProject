import gc
import re
from typing import Dict, List, Sequence, Tuple

import numpy as np
import torch

from src.build_index import DestinationIndex
from src.config import DEFAULT_EMBEDDING_MODEL, MATCH_WEIGHTS

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "i", "in", "is", "it",
    "me", "my", "of", "on", "or", "that", "the", "to", "want", "with", "you", "your", "trip",
    "travel", "destination", "destinations", "road", "go", "looking", "like",
}

ASPECT_KEYWORDS = {
    "activities": {
        "hiking", "skiing", "diving", "snorkeling", "camping", "climbing", "kayaking", "surfing",
        "photography", "nightlife", "museum", "museums", "food", "dining", "shopping", "adventure",
        "boat", "cruise", "wildlife", "trek", "walking", "tours", "biking",
    },
    "scenery": {
        "beach", "beaches", "coast", "coastal", "cliffs", "mountain", "mountains", "lake", "lakes",
        "desert", "island", "islands", "forest", "waterfall", "waterfalls", "glacier", "glaciers",
        "valley", "valleys", "fjord", "fjords", "sunset", "views", "scenic", "nature", "landscape",
        "architecture", "historic", "cityscape",
    },
    "amenities": {
        "hotel", "hotels", "resort", "resorts", "spa", "restaurants", "restaurant", "cafes", "bars",
        "wifi", "family", "friendly", "luxury", "budget", "hostel", "campground", "transport",
        "shopping", "parking", "airport", "private", "guide", "public", "transit",
    },
    "location": {
        "europe", "asia", "africa", "america", "usa", "canada", "france", "italy", "japan", "iceland",
        "switzerland", "australia", "india", "greece", "coast", "island", "city", "mountains", "north",
        "south", "east", "west", "near", "around", "within", "roadtrip", "road", "drive",
    },
}


class TripPlanner:
    def __init__(self, model_name: str = DEFAULT_EMBEDDING_MODEL):
        self.index = DestinationIndex(model_name)
        self.index.load_index()

        if not self.index.model:
            self.index._initialize_model()

        self.model = self.index.model
        self.weights = MATCH_WEIGHTS.copy()

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return [
            token
            for token in re.findall(r"[a-zA-Z][a-zA-Z\-']+", (text or "").lower())
            if token not in STOPWORDS
        ]

    def _embed_text(self, text: str) -> np.ndarray:
        """Create an embedding for text."""
        try:
            with torch.no_grad():
                embeddings = self.model.encode(
                    [text],
                    convert_to_numpy=True,
                    device="cpu",
                    show_progress_bar=False,
                    batch_size=1,
                )

            embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
            return embeddings[0].astype(np.float32)
        except Exception as exc:
            raise RuntimeError(f"Failed to embed text: {str(exc)}") from exc
        finally:
            gc.collect()

    def _parse_query(self, query_text: str) -> Dict[str, str]:
        """Extract aspect-specific hints from the query while preserving a robust fallback."""
        query_lower = query_text.lower()
        query_tokens = self._tokenize(query_text)

        aspect_terms: Dict[str, List[str]] = {k: [] for k in ASPECT_KEYWORDS}

        for aspect, keywords in ASPECT_KEYWORDS.items():
            matched_single_tokens = [token for token in query_tokens if token in keywords]
            matched_multi_terms = [term for term in keywords if " " in term and term in query_lower]
            merged = list(dict.fromkeys(matched_multi_terms + matched_single_tokens))
            aspect_terms[aspect] = merged

        location_phrase = re.search(r"\b(?:in|near|around|to|from)\s+([a-z][a-z\s\-]{2,40})", query_lower)
        if location_phrase:
            candidate = location_phrase.group(1).strip()
            if candidate:
                aspect_terms["location"].append(candidate)

        extracted = {
            aspect: " ".join(dict.fromkeys(tokens)) if tokens else query_text
            for aspect, tokens in aspect_terms.items()
        }

        if not any(aspect_terms.values()):
            return {
                "activities": query_text,
                "scenery": query_text,
                "amenities": query_text,
                "location": query_text,
            }

        return extracted

    def _match_terms(self, query_terms: Sequence[str], options: Sequence[str]) -> List[str]:
        matched = []
        query_set = set(query_terms)
        for option in options:
            option_tokens = set(self._tokenize(option))
            if option_tokens.intersection(query_set):
                matched.append(option)
        return matched

    def _generate_explanation(self, query_text: str, destination: Dict) -> Tuple[str, List[str]]:
        """Generate explanation with stopword-aware term matching."""
        explanation_parts = []
        matching_aspects = []

        query_terms = self._tokenize(query_text)

        activities = destination.get("activities", [])
        scenery = destination.get("scenery", [])
        amenities = destination.get("amenities", [])

        activity_matches = self._match_terms(query_terms, activities)
        scenery_matches = self._match_terms(query_terms, scenery)
        amenity_matches = self._match_terms(query_terms, amenities)

        for activity in activity_matches[:3]:
            matching_aspects.append(f"Activity: {activity}")
        for scene in scenery_matches[:3]:
            matching_aspects.append(f"Scenery: {scene}")
        for amenity in amenity_matches[:3]:
            matching_aspects.append(f"Amenity: {amenity}")

        explanation_parts.append(f"**{destination.get('name', 'Unknown')}**")
        explanation_parts.append(f"Location: {destination.get('location', 'N/A')}")

        description = destination.get("description")
        if description:
            explanation_parts.append(f"\n{description}")

        if matching_aspects:
            explanation_parts.append(f"\n**Why this matches:** {', '.join(matching_aspects[:4])}")

        if activities:
            explanation_parts.append(f"\n**Activities:** {', '.join(activities[:5])}")

        if scenery:
            explanation_parts.append(f"**Scenery:** {', '.join(scenery[:5])}")

        if destination.get("best_season"):
            explanation_parts.append(f"**Best Season:** {', '.join(destination.get('best_season', []))}")

        explanation = "\n".join(explanation_parts)
        return explanation, matching_aspects

    def _destination_vector(self, dest_idx: int) -> np.ndarray:
        """Build a weighted destination vector for diversity reranking."""
        act_vec = self.index.activities_index.reconstruct(dest_idx)
        scen_vec = self.index.scenery_index.reconstruct(dest_idx)
        amen_vec = self.index.amenities_index.reconstruct(dest_idx)
        loc_vec = self.index.location_index.reconstruct(dest_idx)

        weighted = (
            self.weights["activities"] * act_vec
            + self.weights["scenery"] * scen_vec
            + self.weights["amenities"] * amen_vec
            + self.weights["location"] * loc_vec
        ).astype(np.float32)

        norm = np.linalg.norm(weighted)
        if norm <= 1e-8:
            return weighted
        return weighted / norm

    def _mmr_rerank(
        self,
        ranked_candidates: List[Tuple[int, Dict[str, float]]],
        top_k: int,
        diversity_lambda: float,
    ) -> List[Tuple[int, Dict[str, float]]]:
        """MMR-style reranking to keep relevant but more varied results."""
        if len(ranked_candidates) <= 1 or top_k <= 1:
            return ranked_candidates[:top_k]

        diversity_lambda = float(max(0.0, min(1.0, diversity_lambda)))
        top_k = min(top_k, len(ranked_candidates))

        relevance = np.array([item[1]["score"] for item in ranked_candidates], dtype=np.float32)
        rel_min = float(relevance.min())
        rel_max = float(relevance.max())
        if rel_max - rel_min > 1e-8:
            relevance = (relevance - rel_min) / (rel_max - rel_min)
        else:
            relevance = np.ones_like(relevance)

        vectors = np.vstack([self._destination_vector(dest_idx) for dest_idx, _ in ranked_candidates])
        similarity = vectors @ vectors.T

        selected = [0]
        remaining = set(range(1, len(ranked_candidates)))

        while remaining and len(selected) < top_k:
            best_idx = None
            best_value = -float("inf")

            for candidate_idx in remaining:
                redundancy = max(float(similarity[candidate_idx, sel]) for sel in selected)
                value = diversity_lambda * float(relevance[candidate_idx]) - (1 - diversity_lambda) * redundancy
                if value > best_value:
                    best_value = value
                    best_idx = candidate_idx

            if best_idx is None:
                break

            selected.append(best_idx)
            remaining.remove(best_idx)

        return [ranked_candidates[idx] for idx in selected]

    def search_destinations(
        self,
        query_text: str,
        top_k: int = 5,
        candidate_k: int | None = None,
        diversity_mode: bool = False,
        diversity_lambda: float = 0.75,
    ) -> List[Dict]:
        """
        Search for destinations matching the query.

        Args:
            query_text: User's query (e.g., "I want to go hiking in the mountains")
            top_k: Number of top results to return
            candidate_k: Number of candidates to evaluate before top_k truncation
            diversity_mode: If True, rerank with diversity-aware MMR logic
            diversity_lambda: Tradeoff between relevance (1.0) and diversity (0.0)

        Returns:
            List of destination matches with scores
        """
        try:
            top_k = int(top_k)
        except (TypeError, ValueError) as exc:
            raise ValueError("top_k must be an integer >= 1") from exc
        if top_k < 1:
            raise ValueError("top_k must be >= 1")

        if candidate_k is not None:
            try:
                candidate_k = int(candidate_k)
            except (TypeError, ValueError) as exc:
                raise ValueError("candidate_k must be an integer >= 1 when provided") from exc
            if candidate_k < 1:
                raise ValueError("candidate_k must be >= 1 when provided")

        if not query_text.strip():
            return []

        query_aspects = self._parse_query(query_text)
        query_embeddings = {
            "activities": self._embed_text(query_aspects["activities"]),
            "scenery": self._embed_text(query_aspects["scenery"]),
            "amenities": self._embed_text(query_aspects["amenities"]),
            "location": self._embed_text(query_aspects["location"]),
        }

        num_destinations = len(self.index.destinations)
        if num_destinations == 0:
            return []

        if candidate_k is None:
            search_k = num_destinations
        else:
            search_k = min(num_destinations, max(candidate_k, top_k))

        activities_scores, activities_indices = self.index.activities_index.search(
            query_embeddings["activities"].reshape(1, -1), search_k
        )
        scenery_scores, scenery_indices = self.index.scenery_index.search(
            query_embeddings["scenery"].reshape(1, -1), search_k
        )
        amenities_scores, amenities_indices = self.index.amenities_index.search(
            query_embeddings["amenities"].reshape(1, -1), search_k
        )
        location_scores, location_indices = self.index.location_index.search(
            query_embeddings["location"].reshape(1, -1), search_k
        )

        activities_score_map = {
            int(activities_indices[0][i]): float(activities_scores[0][i]) for i in range(search_k)
        }
        scenery_score_map = {
            int(scenery_indices[0][i]): float(scenery_scores[0][i]) for i in range(search_k)
        }
        amenities_score_map = {
            int(amenities_indices[0][i]): float(amenities_scores[0][i]) for i in range(search_k)
        }
        location_score_map = {
            int(location_indices[0][i]): float(location_scores[0][i]) for i in range(search_k)
        }

        all_dest_indices = (
            set(activities_score_map.keys())
            | set(scenery_score_map.keys())
            | set(amenities_score_map.keys())
            | set(location_score_map.keys())
        )

        combined_scores = {}
        for dest_idx in all_dest_indices:
            act_score = activities_score_map.get(dest_idx, 0.0)
            scen_score = scenery_score_map.get(dest_idx, 0.0)
            amen_score = amenities_score_map.get(dest_idx, 0.0)
            loc_score = location_score_map.get(dest_idx, 0.0)

            weighted_score = (
                self.weights["activities"] * act_score
                + self.weights["scenery"] * scen_score
                + self.weights["amenities"] * amen_score
                + self.weights["location"] * loc_score
            )

            combined_scores[dest_idx] = {
                "score": weighted_score,
                "activities_score": act_score,
                "scenery_score": scen_score,
                "amenities_score": amen_score,
                "location_score": loc_score,
            }

        sorted_indices = sorted(combined_scores.items(), key=lambda x: x[1]["score"], reverse=True)

        if diversity_mode:
            sorted_indices = self._mmr_rerank(sorted_indices, top_k=top_k, diversity_lambda=diversity_lambda)
        else:
            sorted_indices = sorted_indices[:top_k]

        results = []
        for dest_idx, scores in sorted_indices:
            destination = self.index.destinations[dest_idx]
            explanation, matching_aspects = self._generate_explanation(query_text, destination)

            results.append(
                {
                    "destination": destination.get("name", "Unknown"),
                    "location": destination.get("location", "N/A"),
                    "score": scores["score"],
                    "activities_score": scores["activities_score"],
                    "scenery_score": scores["scenery_score"],
                    "amenities_score": scores["amenities_score"],
                    "location_score": scores["location_score"],
                    "explanation": explanation,
                    "matching_aspects": matching_aspects,
                    "full_data": destination,
                    "destination_index": int(dest_idx),
                }
            )

        return results
