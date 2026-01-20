"""
YouTube Transcript Extractor

Fetches transcripts from YouTube videos using the youtube-transcript-api library.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional, List, Dict

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
)

from config import CHANNELS_FILE, TRANSCRIPTS_DIR


# Module-level API instance (youtube-transcript-api 1.x is instance-based)
_api = YouTubeTranscriptApi()


def fetch_transcript(video_id: str) -> Optional[List[dict]]:
    """
    Fetch transcript for a single YouTube video.

    Args:
        video_id: YouTube video ID

    Returns:
        List of transcript segments with 'text', 'start', 'duration' keys,
        or None if transcript unavailable.
    """
    try:
        # youtube-transcript-api 1.x uses instance methods
        transcript = _api.fetch(video_id, languages=['en', 'en-US', 'en-GB'])
        # Convert FetchedTranscript to list of dicts
        return [{'text': s.text, 'start': s.start, 'duration': s.duration} for s in transcript]
    except (NoTranscriptFound, TranscriptsDisabled, VideoUnavailable) as e:
        print(f"  Could not fetch transcript for {video_id}: {e}")
        return None
    except Exception as e:
        print(f"  Unexpected error for {video_id}: {e}")
        return None


def save_transcript(video_id: str, channel_name: str, title: str,
                    transcript: list[dict], output_dir: str) -> str:
    """
    Save transcript to JSON file.

    Args:
        video_id: YouTube video ID
        channel_name: Name of the channel
        title: Video title
        transcript: List of transcript segments
        output_dir: Directory to save to

    Returns:
        Path to saved file
    """
    output_path = Path(output_dir) / f"{video_id}.json"

    data = {
        "video_id": video_id,
        "channel": channel_name,
        "title": title,
        "segment_count": len(transcript),
        "segments": transcript
    }

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    return str(output_path)


def fetch_all_transcripts(channels_file: str = CHANNELS_FILE,
                          output_dir: str = TRANSCRIPTS_DIR) -> dict:
    """
    Fetch transcripts for all videos in channels.json.

    Args:
        channels_file: Path to channels JSON file
        output_dir: Directory to save transcripts

    Returns:
        Summary dict with success/failure counts
    """
    # Ensure output directory exists
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    # Load channels
    with open(channels_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    stats = {"success": 0, "failed": 0, "skipped": 0, "videos": []}

    # Support both old "channels" format and new "places" format
    places = data.get("places", data.get("channels", []))

    for place in places:
        # Handle both formats: "name" + "state" (new) or just "name" (old)
        if "state" in place:
            place_name = f"{place['name']}, {place['state']}"
        else:
            place_name = place.get("name", "Unknown")

        print(f"\nProcessing: {place_name}")

        for video in place.get("videos", []):
            video_id = video["id"]
            title = video.get("title", "Unknown")

            # Skip placeholder IDs
            if video_id.startswith("REPLACE_"):
                print(f"  Skipping placeholder: {video_id}")
                stats["skipped"] += 1
                continue

            # Check if already fetched
            output_path = Path(output_dir) / f"{video_id}.json"
            if output_path.exists():
                print(f"  Already exists: {video_id}")
                stats["skipped"] += 1
                continue

            print(f"  Fetching: {video_id} - {title}")
            transcript = fetch_transcript(video_id)

            if transcript:
                save_transcript(video_id, place_name, title, transcript, output_dir)
                stats["success"] += 1
                stats["videos"].append({
                    "video_id": video_id,
                    "channel": place_name,
                    "title": title,
                    "segments": len(transcript)
                })
                print(f"    Saved {len(transcript)} segments")
            else:
                stats["failed"] += 1

    return stats


def load_transcript(video_id: str, transcripts_dir: str = TRANSCRIPTS_DIR) -> Optional[dict]:
    """
    Load a previously saved transcript.

    Args:
        video_id: YouTube video ID
        transcripts_dir: Directory containing transcripts

    Returns:
        Transcript data dict or None if not found
    """
    path = Path(transcripts_dir) / f"{video_id}.json"
    if not path.exists():
        return None

    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_all_transcripts(transcripts_dir: str = TRANSCRIPTS_DIR) -> list[dict]:
    """
    Load all saved transcripts.

    Args:
        transcripts_dir: Directory containing transcripts

    Returns:
        List of transcript data dicts
    """
    transcripts = []
    transcripts_path = Path(transcripts_dir)

    if not transcripts_path.exists():
        return transcripts

    for file in transcripts_path.glob("*.json"):
        with open(file, 'r', encoding='utf-8') as f:
            transcripts.append(json.load(f))

    return transcripts


if __name__ == "__main__":
    print("Fetching YouTube transcripts...")
    print("=" * 50)

    stats = fetch_all_transcripts()

    print("\n" + "=" * 50)
    print("Summary:")
    print(f"  Successful: {stats['success']}")
    print(f"  Failed: {stats['failed']}")
    print(f"  Skipped: {stats['skipped']}")

    if stats['videos']:
        print("\nFetched videos:")
        for v in stats['videos']:
            print(f"  - {v['channel']}: {v['title']} ({v['segments']} segments)")
