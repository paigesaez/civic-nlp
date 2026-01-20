"""
Topic Classifier

Scores transcript segments against topic keyword dictionaries
and assigns topics to videos and segments.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from config import (
    MIN_KEYWORD_SCORE,
    RESULTS_DIR,
    SEGMENT_WINDOW_SIZE,
    TOP_TOPICS_PER_SEGMENT,
    TOPICS_DIR,
    TRANSCRIPTS_DIR,
)
from build_topics import load_topics
from fetch_transcripts import get_all_transcripts


def tokenize(text: str) -> list[str]:
    """
    Tokenize text into lowercase words.

    Args:
        text: Input text

    Returns:
        List of lowercase word tokens
    """
    # Remove punctuation and split
    words = re.findall(r'\b[a-zA-Z0-9]+\b', text.lower())
    return words


def normalize_text(text: str) -> str:
    """
    Normalize text for phrase matching.
    Lowercases and normalizes whitespace.

    Args:
        text: Input text

    Returns:
        Normalized text
    """
    # Lowercase and normalize whitespace
    return ' '.join(text.lower().split())


def find_phrases(text: str, phrases: list[str]) -> list[str]:
    """
    Find all matching phrases in text.

    Args:
        text: Input text to search
        phrases: List of phrases to match

    Returns:
        List of matched phrases
    """
    normalized = normalize_text(text)
    matched = []

    for phrase in phrases:
        # Use word boundary matching to avoid partial matches
        # e.g., "public housing" shouldn't match "republic housing"
        pattern = r'\b' + re.escape(phrase.lower()) + r'\b'
        if re.search(pattern, normalized):
            matched.append(phrase)

    return matched


def score_text_against_topic(text: str, keywords: set[str], phrases: list[str] = None) -> tuple[float, list[str], list[str]]:
    """
    Score text against a topic's keyword set and phrases.

    Args:
        text: Input text to score
        keywords: Set of single-word keywords for the topic
        phrases: List of multi-word phrases for the topic

    Returns:
        Tuple of (score, matched_keywords, matched_phrases)
    """
    tokens = tokenize(text)
    if not tokens:
        return 0.0, [], []

    # Match single keywords
    matched_keywords = []
    for token in tokens:
        if token in keywords:
            matched_keywords.append(token)

    # Match phrases
    matched_phrases = []
    if phrases:
        matched_phrases = find_phrases(text, phrases)

    # Calculate score:
    # - Each keyword match counts as 1
    # - Each phrase match counts as 3 (phrases are more specific/meaningful)
    keyword_score = len(matched_keywords)
    phrase_score = len(matched_phrases) * 3

    # Normalize by text length (in tokens)
    total_score = (keyword_score + phrase_score) / len(tokens) if tokens else 0.0

    return total_score, list(set(matched_keywords)), matched_phrases


def classify_segment(text: str, topic_keywords: dict) -> list[dict]:
    """
    Classify a single segment against all topics.

    Args:
        text: Segment text
        topic_keywords: Dict mapping topic names to keyword/phrase data

    Returns:
        List of topic assignments with scores
    """
    results = []

    for topic, data in topic_keywords.items():
        keywords = set(data["keywords"])
        phrases = data.get("phrases", [])

        score, matched_kw, matched_ph = score_text_against_topic(text, keywords, phrases)

        if score >= MIN_KEYWORD_SCORE:
            results.append({
                "topic": topic,
                "score": round(score, 4),
                "matched_keywords": matched_kw[:5],  # Limit to top 5
                "matched_phrases": matched_ph[:5]    # Limit to top 5
            })

    # Sort by score descending and take top N
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:TOP_TOPICS_PER_SEGMENT]


def group_segments(segments: list[dict], window_size: int = SEGMENT_WINDOW_SIZE) -> list[dict]:
    """
    Group transcript segments into larger windows for classification.

    Args:
        segments: List of transcript segments
        window_size: Number of segments per window

    Returns:
        List of grouped segments with combined text
    """
    grouped = []

    for i in range(0, len(segments), window_size):
        window = segments[i:i + window_size]

        combined_text = " ".join(s["text"] for s in window)
        start_time = window[0]["start"]
        end_time = window[-1]["start"] + window[-1].get("duration", 0)

        grouped.append({
            "start": start_time,
            "end": end_time,
            "text": combined_text,
            "segment_indices": list(range(i, min(i + window_size, len(segments))))
        })

    return grouped


def classify_transcript(transcript_data: dict, topic_keywords: dict) -> dict:
    """
    Classify all segments in a transcript.

    Args:
        transcript_data: Transcript data with segments
        topic_keywords: Dict mapping topic names to keyword data

    Returns:
        Classification results for the video
    """
    segments = transcript_data.get("segments", [])

    # Group segments into windows
    grouped = group_segments(segments)

    # Classify each group
    classified_segments = []
    topic_counts = defaultdict(int)

    for group in grouped:
        topics = classify_segment(group["text"], topic_keywords)

        if topics:
            classified_segments.append({
                "start": group["start"],
                "end": group["end"],
                "text": group["text"][:500] + "..." if len(group["text"]) > 500 else group["text"],
                "topics": topics
            })

            for t in topics:
                topic_counts[t["topic"]] += 1

    # Determine overall video topics (those appearing most frequently)
    video_topics = sorted(topic_counts.items(), key=lambda x: x[1], reverse=True)
    video_topics = [t[0] for t in video_topics[:3]]  # Top 3 topics

    return {
        "video_id": transcript_data["video_id"],
        "title": transcript_data.get("title", "Unknown"),
        "channel": transcript_data.get("channel", "Unknown"),
        "topics": video_topics,
        "topic_distribution": dict(topic_counts),
        "classified_segments": classified_segments,
        "total_segments": len(grouped),
        "segments_with_topics": len(classified_segments)
    }


def classify_all_transcripts(transcripts_dir: str = TRANSCRIPTS_DIR,
                              topics_dir: str = TOPICS_DIR,
                              results_dir: str = RESULTS_DIR) -> list[dict]:
    """
    Classify all available transcripts.

    Args:
        transcripts_dir: Directory containing transcripts
        topics_dir: Directory containing topic keyword files
        results_dir: Directory to save results

    Returns:
        List of classification results
    """
    Path(results_dir).mkdir(parents=True, exist_ok=True)

    # Load topics
    topic_keywords = load_topics(topics_dir)
    if not topic_keywords:
        print("Error: No topic keywords found. Run build_topics.py first.")
        return []

    print(f"Loaded {len(topic_keywords)} topic categories")

    # Load transcripts
    transcripts = get_all_transcripts(transcripts_dir)
    if not transcripts:
        print("Error: No transcripts found. Run fetch_transcripts.py first.")
        return []

    print(f"Found {len(transcripts)} transcripts to classify")

    # Classify each transcript
    results = []
    for transcript in transcripts:
        video_id = transcript["video_id"]
        print(f"\nClassifying: {video_id} - {transcript.get('title', 'Unknown')}")

        result = classify_transcript(transcript, topic_keywords)
        results.append(result)

        # Save individual result
        result_file = Path(results_dir) / f"{video_id}.json"
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        print(f"  Topics: {', '.join(result['topics']) if result['topics'] else 'None detected'}")
        print(f"  Segments with topics: {result['segments_with_topics']}/{result['total_segments']}")

    # Save combined results
    combined_file = Path(results_dir) / "all_results.json"
    with open(combined_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nSaved combined results to {combined_file}")

    return results


def search_by_topic(topic: str, results_dir: str = RESULTS_DIR) -> list[dict]:
    """
    Search classified results by topic.

    Args:
        topic: Topic to search for
        results_dir: Directory containing results

    Returns:
        List of videos containing the topic
    """
    combined_file = Path(results_dir) / "all_results.json"

    if not combined_file.exists():
        return []

    with open(combined_file, 'r', encoding='utf-8') as f:
        all_results = json.load(f)

    matches = []
    for result in all_results:
        if topic.lower() in [t.lower() for t in result["topics"]]:
            matches.append({
                "video_id": result["video_id"],
                "title": result["title"],
                "channel": result["channel"],
                "topics": result["topics"],
                "relevant_segments": [
                    s for s in result["classified_segments"]
                    if any(t["topic"].lower() == topic.lower() for t in s["topics"])
                ][:5]  # Limit to 5 segments
            })

    return matches


def search_by_keyword(keyword: str, results_dir: str = RESULTS_DIR) -> list[dict]:
    """
    Search classified results by keyword in segment text.

    Args:
        keyword: Keyword to search for
        results_dir: Directory containing results

    Returns:
        List of matching segments
    """
    combined_file = Path(results_dir) / "all_results.json"

    if not combined_file.exists():
        return []

    with open(combined_file, 'r', encoding='utf-8') as f:
        all_results = json.load(f)

    matches = []
    keyword_lower = keyword.lower()

    for result in all_results:
        for segment in result["classified_segments"]:
            if keyword_lower in segment["text"].lower():
                matches.append({
                    "video_id": result["video_id"],
                    "title": result["title"],
                    "channel": result["channel"],
                    "start": segment["start"],
                    "text": segment["text"],
                    "topics": [t["topic"] for t in segment["topics"]]
                })

    return matches


if __name__ == "__main__":
    print("Topic Classification")
    print("=" * 50)

    results = classify_all_transcripts()

    if results:
        print("\n" + "=" * 50)
        print("Classification Summary:")
        print(f"  Videos classified: {len(results)}")

        # Topic distribution across all videos
        all_topics = defaultdict(int)
        for r in results:
            for topic in r["topics"]:
                all_topics[topic] += 1

        print("\nTopic frequency:")
        for topic, count in sorted(all_topics.items(), key=lambda x: x[1], reverse=True):
            print(f"  {topic}: {count} videos")
