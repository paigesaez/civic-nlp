"""
Topic Keyword Builder using Datamuse API

Expands seed terms into comprehensive keyword sets for topic classification.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import requests

from config import (
    DATAMUSE_BASE_URL,
    DATAMUSE_MAX_RESULTS,
    TOPIC_PHRASES,
    TOPIC_SEEDS,
    TOPICS_DIR,
)


def get_related_words(word: str, relation_type: str, max_results: int = DATAMUSE_MAX_RESULTS) -> list[str]:
    """
    Get related words from Datamuse API.

    Args:
        word: The seed word to expand
        relation_type: Type of relation (rel_trg, ml, rel_syn, etc.)
        max_results: Maximum number of results to return

    Returns:
        List of related words
    """
    params = {
        relation_type: word,
        "max": max_results
    }

    try:
        response = requests.get(DATAMUSE_BASE_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        return [item["word"] for item in data]
    except requests.RequestException as e:
        print(f"  Error fetching related words for '{word}': {e}")
        return []


def expand_seed_term(seed: str) -> set[str]:
    """
    Expand a single seed term using multiple Datamuse relations.

    Args:
        seed: The seed term to expand

    Returns:
        Set of related words including the seed
    """
    related = {seed.lower()}

    # rel_trg: "Triggers" - words statistically associated
    # ml: "Means like" - words with similar meaning
    # rel_syn: Synonyms

    relations = ["rel_trg", "ml", "rel_syn"]

    for relation in relations:
        words = get_related_words(seed, relation)
        for word in words:
            # Only include single words (no phrases with spaces)
            if " " not in word:
                related.add(word.lower())
        # Small delay to be nice to the API
        time.sleep(0.1)

    return related


def build_topic_keywords(topic: str, seeds: list[str], phrases: list[str] = None) -> dict:
    """
    Build expanded keyword set for a topic, including phrases.

    Args:
        topic: Topic name
        seeds: List of single-word seed terms (will be expanded via Datamuse)
        phrases: List of multi-word phrases (used as-is, not expanded)

    Returns:
        Dict with topic info, expanded keywords, and phrases
    """
    print(f"\nExpanding topic: {topic}")
    all_keywords = set()

    for seed in seeds:
        print(f"  Seed: {seed}")
        expanded = expand_seed_term(seed)
        print(f"    Found {len(expanded)} related words")
        all_keywords.update(expanded)

    # Also add the original seeds
    all_keywords.update(s.lower() for s in seeds)

    # Process phrases (lowercase, no expansion needed)
    all_phrases = []
    if phrases:
        all_phrases = [p.lower() for p in phrases]
        print(f"  Added {len(all_phrases)} phrases")

    return {
        "topic": topic,
        "seeds": seeds,
        "keywords": sorted(list(all_keywords)),
        "keyword_count": len(all_keywords),
        "phrases": sorted(all_phrases),
        "phrase_count": len(all_phrases),
        "total_terms": len(all_keywords) + len(all_phrases)
    }


def build_all_topics(topic_seeds: dict = TOPIC_SEEDS,
                     topic_phrases: dict = TOPIC_PHRASES,
                     output_dir: str = TOPICS_DIR) -> dict:
    """
    Build keyword sets for all topics, including phrases.

    Args:
        topic_seeds: Dict mapping topic names to seed term lists
        topic_phrases: Dict mapping topic names to phrase lists
        output_dir: Directory to save topic files

    Returns:
        Summary dict with all topics
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    all_topics = {}

    for topic, seeds in topic_seeds.items():
        phrases = topic_phrases.get(topic, [])
        topic_data = build_topic_keywords(topic, seeds, phrases)
        all_topics[topic] = topic_data

        # Save individual topic file
        topic_file = Path(output_dir) / f"{topic}.json"
        with open(topic_file, 'w', encoding='utf-8') as f:
            json.dump(topic_data, f, indent=2)
        print(f"  Saved to {topic_file}")

    # Save combined topics file
    combined_file = Path(output_dir) / "all_topics.json"
    with open(combined_file, 'w', encoding='utf-8') as f:
        json.dump(all_topics, f, indent=2)
    print(f"\nSaved combined topics to {combined_file}")

    return all_topics


def load_topics(topics_dir: str = TOPICS_DIR) -> dict:
    """
    Load all topic keyword sets.

    Args:
        topics_dir: Directory containing topic files

    Returns:
        Dict mapping topic names to keyword sets
    """
    combined_file = Path(topics_dir) / "all_topics.json"

    if combined_file.exists():
        with open(combined_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    # Fall back to loading individual files
    topics = {}
    topics_path = Path(topics_dir)

    if not topics_path.exists():
        return topics

    for file in topics_path.glob("*.json"):
        if file.name == "all_topics.json":
            continue
        with open(file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            topics[data["topic"]] = data

    return topics


def get_keyword_set(topic: str, topics_dir: str = TOPICS_DIR) -> set[str]:
    """
    Get the keyword set for a specific topic.

    Args:
        topic: Topic name
        topics_dir: Directory containing topic files

    Returns:
        Set of keywords for the topic
    """
    topics = load_topics(topics_dir)
    if topic in topics:
        return set(topics[topic]["keywords"])
    return set()


if __name__ == "__main__":
    print("Building topic keyword sets via Datamuse API...")
    print("=" * 50)

    topics = build_all_topics()

    print("\n" + "=" * 50)
    print("Summary:")
    for topic, data in topics.items():
        print(f"  {topic}: {data['keyword_count']} keywords + {data['phrase_count']} phrases = {data['total_terms']} total")

    print("\nSample keywords for each topic:")
    for topic, data in topics.items():
        sample_kw = data['keywords'][:5]
        sample_ph = data['phrases'][:3]
        print(f"  {topic}:")
        print(f"    Keywords: {', '.join(sample_kw)}...")
        print(f"    Phrases: {', '.join(sample_ph)}...")
