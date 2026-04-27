#!/usr/bin/env python3
"""Extract transcripts from YouTube videos and save as plain text."""

import sys
import re
import argparse
from pathlib import Path


def get_video_id(url_or_id: str) -> str:
    patterns = [
        r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})",
        r"^([A-Za-z0-9_-]{11})$",
    ]
    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)
    raise ValueError(f"Could not extract video ID from: {url_or_id}")


def fetch_transcript(video_id: str, languages: list[str] = None) -> list[dict]:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError:
        print("Install dependencies: pip install youtube-transcript-api")
        sys.exit(1)

    api = YouTubeTranscriptApi()
    langs = languages or ["en", "en-GB", "en-AU"]

    try:
        transcript_list = api.list(video_id)
        # Try preferred languages first, then fall back to first available
        for lang in langs:
            try:
                return transcript_list.find_transcript([lang]).fetch()
            except Exception:
                continue
        # Fallback: use first available transcript (may be auto-generated)
        for t in transcript_list:
            return t.fetch()
    except Exception as e:
        print(f"Error fetching transcript for {video_id}: {e}")
        return []


def format_transcript(segments: list, include_timestamps: bool = False) -> str:
    lines = []
    for seg in segments:
        text = seg.text.strip().replace("\n", " ")
        if include_timestamps:
            start = seg.start
            minutes, seconds = divmod(int(start), 60)
            hours, minutes = divmod(minutes, 60)
            timestamp = f"[{hours:02d}:{minutes:02d}:{seconds:02d}]" if hours else f"[{minutes:02d}:{seconds:02d}]"
            lines.append(f"{timestamp} {text}")
        else:
            lines.append(text)
    return "\n".join(lines)


def save_transcript(video_id: str, content: str, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / f"{video_id}.txt"
    out_path.write_text(content, encoding="utf-8")
    return out_path


def main():
    parser = argparse.ArgumentParser(description="Extract YouTube video transcripts")
    parser.add_argument("urls", nargs="+", help="YouTube video URL(s) or video ID(s)")
    parser.add_argument("-o", "--output-dir", default="transcripts", help="Output directory (default: transcripts/)")
    parser.add_argument("-t", "--timestamps", action="store_true", help="Include timestamps in output")
    parser.add_argument("-l", "--languages", nargs="+", default=None, help="Preferred language codes (e.g. en id)")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    success, failed = [], []

    for url in args.urls:
        try:
            video_id = get_video_id(url)
            print(f"Fetching transcript for {video_id}...")
            segments = fetch_transcript(video_id, args.languages)
            if not segments:
                print(f"  No transcript found for {video_id}")
                failed.append(video_id)
                continue
            content = format_transcript(segments, include_timestamps=args.timestamps)
            out_path = save_transcript(video_id, content, output_dir)
            print(f"  Saved to {out_path} ({len(segments)} segments)")
            success.append(video_id)
        except Exception as e:
            print(f"  Error processing {url}: {e}")
            failed.append(url)

    print(f"\nDone: {len(success)} succeeded, {len(failed)} failed")
    if failed:
        print(f"Failed: {failed}")


if __name__ == "__main__":
    main()
