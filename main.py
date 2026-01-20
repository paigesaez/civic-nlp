#!/usr/bin/env python3
"""
CivicSearch Prototype - Main Pipeline

Orchestrates the full pipeline:
1. Fetch YouTube transcripts
2. Build topic keywords via Datamuse
3. Classify transcripts by topic
4. Provide search interface
"""

import argparse
import json
import sys
from pathlib import Path

from config import RESULTS_DIR, TOPICS_DIR, TRANSCRIPTS_DIR


def run_fetch_transcripts():
    """Run transcript fetching step."""
    print("\n" + "=" * 60)
    print("STEP 1: Fetching YouTube Transcripts")
    print("=" * 60)

    from fetch_transcripts import fetch_all_transcripts
    stats = fetch_all_transcripts()

    print(f"\nTranscripts fetched: {stats['success']}")
    print(f"Failed: {stats['failed']}")
    print(f"Skipped: {stats['skipped']}")

    return stats['success'] > 0 or stats['skipped'] > 0


def run_build_topics():
    """Run topic building step."""
    print("\n" + "=" * 60)
    print("STEP 2: Building Topic Keywords via Datamuse")
    print("=" * 60)

    from build_topics import build_all_topics
    topics = build_all_topics()

    print(f"\nTopics built: {len(topics)}")
    for topic, data in topics.items():
        print(f"  {topic}: {data['keyword_count']} keywords")

    return len(topics) > 0


def run_classify():
    """Run classification step."""
    print("\n" + "=" * 60)
    print("STEP 3: Classifying Transcripts")
    print("=" * 60)

    from classify import classify_all_transcripts
    results = classify_all_transcripts()

    print(f"\nVideos classified: {len(results)}")

    return len(results) > 0


def run_search_topic(topic: str):
    """Search videos by topic."""
    from classify import search_by_topic

    print(f"\nSearching for topic: {topic}")
    print("-" * 40)

    matches = search_by_topic(topic)

    if not matches:
        print(f"No videos found with topic '{topic}'")
        return

    print(f"Found {len(matches)} videos:\n")
    for match in matches:
        print(f"Video: {match['title']}")
        print(f"  Channel: {match['channel']}")
        print(f"  ID: {match['video_id']}")
        print(f"  Topics: {', '.join(match['topics'])}")

        if match['relevant_segments']:
            print("  Relevant segments:")
            for seg in match['relevant_segments'][:2]:
                timestamp = format_timestamp(seg['start'])
                print(f"    [{timestamp}] {seg['text'][:200]}...")
        print()


def run_search_keyword(keyword: str):
    """Search segments by keyword."""
    from classify import search_by_keyword

    print(f"\nSearching for keyword: {keyword}")
    print("-" * 40)

    matches = search_by_keyword(keyword)

    if not matches:
        print(f"No segments found containing '{keyword}'")
        return

    print(f"Found {len(matches)} matching segments:\n")
    for match in matches[:10]:  # Limit to 10 results
        timestamp = format_timestamp(match['start'])
        print(f"[{timestamp}] {match['channel']} - {match['title']}")
        print(f"  Topics: {', '.join(match['topics'])}")
        print(f"  Text: {match['text'][:200]}...")
        print(f"  Link: https://youtube.com/watch?v={match['video_id']}&t={int(match['start'])}")
        print()


def format_timestamp(seconds: float) -> str:
    """Format seconds as HH:MM:SS."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)

    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def show_summary():
    """Show summary of processed data."""
    print("\n" + "=" * 60)
    print("DATA SUMMARY")
    print("=" * 60)

    # Check transcripts
    transcripts_path = Path(TRANSCRIPTS_DIR)
    if transcripts_path.exists():
        transcript_files = list(transcripts_path.glob("*.json"))
        print(f"\nTranscripts: {len(transcript_files)} videos")
    else:
        print("\nTranscripts: None (run pipeline first)")

    # Check topics
    topics_file = Path(TOPICS_DIR) / "all_topics.json"
    if topics_file.exists():
        with open(topics_file, 'r') as f:
            topics = json.load(f)
        print(f"Topics: {len(topics)} categories")
        for topic, data in topics.items():
            kw_count = data.get('keyword_count', len(data.get('keywords', [])))
            ph_count = data.get('phrase_count', len(data.get('phrases', [])))
            total = data.get('total_terms', kw_count + ph_count)
            print(f"  - {topic}: {kw_count} keywords + {ph_count} phrases = {total} terms")
    else:
        print("Topics: None (run pipeline first)")

    # Check results
    results_file = Path(RESULTS_DIR) / "all_results.json"
    if results_file.exists():
        with open(results_file, 'r') as f:
            results = json.load(f)
        print(f"\nClassified videos: {len(results)}")

        # Aggregate topics
        from collections import defaultdict
        topic_counts = defaultdict(int)
        for r in results:
            for t in r['topics']:
                topic_counts[t] += 1

        if topic_counts:
            print("Topic distribution:")
            for topic, count in sorted(topic_counts.items(), key=lambda x: x[1], reverse=True):
                print(f"  - {topic}: {count} videos")
    else:
        print("\nResults: None (run pipeline first)")


def main():
    parser = argparse.ArgumentParser(
        description="CivicSearch Prototype - YouTube transcript topic classification",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --run-all              Run full pipeline
  python main.py --fetch                Fetch transcripts only
  python main.py --build-topics         Build topic keywords only
  python main.py --classify             Classify transcripts only
  python main.py --search-topic housing Search videos about housing
  python main.py --search-keyword budget Search for 'budget' keyword
  python main.py --summary              Show data summary
        """
    )

    parser.add_argument('--run-all', action='store_true',
                        help='Run full pipeline (fetch, build topics, classify)')
    parser.add_argument('--fetch', action='store_true',
                        help='Fetch YouTube transcripts')
    parser.add_argument('--build-topics', action='store_true',
                        help='Build topic keyword sets via Datamuse')
    parser.add_argument('--classify', action='store_true',
                        help='Classify transcripts by topic')
    parser.add_argument('--search-topic', type=str, metavar='TOPIC',
                        help='Search videos by topic')
    parser.add_argument('--search-keyword', type=str, metavar='KEYWORD',
                        help='Search segments by keyword')
    parser.add_argument('--summary', action='store_true',
                        help='Show summary of processed data')

    args = parser.parse_args()

    # If no arguments, show help
    if len(sys.argv) == 1:
        parser.print_help()
        return

    print("=" * 60)
    print("CivicSearch Prototype")
    print("=" * 60)

    if args.run_all:
        success = run_fetch_transcripts()
        if success:
            run_build_topics()
            run_classify()
        print("\n" + "=" * 60)
        print("Pipeline complete!")
        show_summary()

    elif args.fetch:
        run_fetch_transcripts()

    elif args.build_topics:
        run_build_topics()

    elif args.classify:
        run_classify()

    elif args.search_topic:
        run_search_topic(args.search_topic)

    elif args.search_keyword:
        run_search_keyword(args.search_keyword)

    elif args.summary:
        show_summary()


if __name__ == "__main__":
    main()
