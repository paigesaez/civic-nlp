# CivicSearch Prototype

A minimal prototype for extracting and classifying city council meeting transcripts by topic, replicating the CivicSearch/LocalView approach.

## Overview

This prototype:
1. **Fetches transcripts** from YouTube city council meeting videos
2. **Expands topic keywords** using the Datamuse API
3. **Classifies transcripts** by topic using keyword + phrase matching
4. **Enables search** by topic or keyword

## Project Structure

```
civic-prototype/
├── config.py               # Topic seeds, phrases, API settings, paths
├── channels.json           # Places and video IDs (from CivicSearch API)
├── fetch_transcripts.py    # YouTube transcript extraction
├── build_topics.py         # Datamuse keyword expansion + phrase loading
├── classify.py             # Topic classification logic (keywords + phrases)
├── main.py                 # CLI pipeline orchestration
├── requirements.txt        # Python dependencies
└── data/
    ├── transcripts/        # Fetched transcript JSON files
    ├── topics/             # Expanded keyword sets + phrases
    └── results/            # Classification results
```

## Setup

### 1. Create and activate virtual environment

```bash
cd civic-prototype
python3 -m venv venv
source venv/bin/activate  # On macOS/Linux
# or: venv\Scripts\activate  # On Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Video IDs in channels.json

The `channels.json` file contains places and video IDs sourced from the [CivicSearch API](https://civicsearch.org/api/get_place_list). The file supports two formats:

- **New format ("places")**: From CivicSearch API with `name`, `state`, `query_id`, and `videos`
- **Legacy format ("channels")**: Manual entries with `name`, `city`, `state`, `youtube_channel`, and `videos`

The fetch script automatically handles both formats.

## Usage

### Run the full pipeline

```bash
python main.py --run-all
```

This will:
1. Fetch transcripts for all videos in `channels.json`
2. Build topic keyword sets via Datamuse API + load phrases
3. Classify all transcripts by topic

### Run individual steps

```bash
# Fetch transcripts only
python main.py --fetch

# Build topic keywords only (uses Datamuse API)
python main.py --build-topics

# Classify transcripts only
python main.py --classify

# Show data summary
python main.py --summary
```

### Search

```bash
# Search videos by topic
python main.py --search-topic housing
python main.py --search-topic budget

# Search segments by keyword or phrase
python main.py --search-keyword "affordable housing"
python main.py --search-keyword "tax increase"
```

## Topics

The prototype classifies content into 8 topic categories using both **single-word keywords** (expanded via Datamuse) and **multi-word phrases** (curated civic terms):

| Topic | Keywords | Phrases | Total Terms |
|-------|----------|---------|-------------|
| housing | 200 | 16 | 216 |
| zoning | 211 | 23 | 234 |
| budget | 183 | 20 | 203 |
| public_safety | 218 | 18 | 236 |
| infrastructure | 238 | 18 | 256 |
| education | 173 | 15 | 188 |
| environment | 213 | 20 | 233 |
| transportation | 221 | 20 | 241 |

### Example Phrases by Topic

| Topic | Example Phrases |
|-------|-----------------|
| housing | affordable housing, low income housing, section 8, housing authority |
| zoning | land use, zoning variance, special use permit, master plan |
| budget | general fund, fiscal year, property tax, municipal bond |
| public_safety | police department, community policing, emergency services |
| infrastructure | public works, water treatment, storm drain, road construction |
| education | school board, special education, charter school |
| environment | climate change, renewable energy, air quality, green space |
| transportation | public transit, bike lane, traffic calming, bus service |

Topics can be customized in `config.py` under `TOPIC_SEEDS` (keywords) and `TOPIC_PHRASES` (phrases).

## Output Format

Classification results are saved in `data/results/` as JSON:

```json
{
  "video_id": "abc123",
  "title": "City Council Meeting - Jan 15, 2026",
  "channel": "Springfield City",
  "topics": ["budget", "housing"],
  "topic_distribution": {"budget": 5, "housing": 3, "infrastructure": 1},
  "classified_segments": [
    {
      "start": 1234.5,
      "end": 1289.2,
      "text": "...discussion of affordable housing initiative...",
      "topics": [
        {
          "topic": "housing",
          "score": 0.42,
          "matched_keywords": ["housing", "affordable"],
          "matched_phrases": ["affordable housing", "housing authority"]
        }
      ]
    }
  ]
}
```

## Configuration

Edit `config.py` to customize:

- `TOPIC_SEEDS` - Single-word seed terms for each topic (expanded via Datamuse)
- `TOPIC_PHRASES` - Multi-word phrases for each topic (used as-is)
- `DATAMUSE_MAX_RESULTS` - Max related words per seed term (default: 20)
- `MIN_KEYWORD_SCORE` - Minimum score to assign a topic (default: 0.3)
- `SEGMENT_WINDOW_SIZE` - Transcript segments to group together (default: 5)

## How Classification Works

See [NLP_APPROACH.md](./NLP_APPROACH.md) for detailed documentation on the keyword expansion and phrase matching approach.

## Next Steps

After validating the prototype:

1. **Automate channel discovery** - Use YouTube API to find city council channels
2. **Scale video collection** - Target top 5,000 municipalities by population
3. **Add persistence layer** - Move from JSON files to a database
4. **Add monitoring** - Watch for new videos on tracked channels
5. **Improve classification** - Consider ML-based topic modeling (LDA, embeddings)

## Dependencies

- `youtube-transcript-api>=1.0.0` - Fetches YouTube video transcripts (uses instance-based API)
- `requests` - HTTP client for Datamuse API calls

**Note:** The [Datamuse API](https://www.datamuse.com/api/) is free to use with no API key required (up to 100,000 requests/day).

## Acknowledgments

This project is an experimental recreation of the approaches developed by these researchers and projects:

### LocalView

The foundational research on large-scale local government meeting analysis:

> Barari, S., & Simko, T. (2023). LocalView, a database of public meetings for the study of local politics and policy-making in the United States. *Scientific Data*, 10(1), 135. https://doi.org/10.1038/s41597-023-02044-y

- **Paper**: [Nature Scientific Data](https://www.nature.com/articles/s41597-023-02044-y)
- **Dataset**: [localview.net](https://localview.net)

### CivicSearch

A search and discovery platform built on the LocalView corpus:

- **Platform**: [civicsearch.org](https://civicsearch.org)
- **Project**: [MIT Center for Constructive Communication](https://www.ccc.mit.edu/project/city-meeting-transcript-analysis/)

### Datamuse API

Topic keyword expansion powered by the [Datamuse API](https://www.datamuse.com/api/), a free word-finding service.

### Why This Exists

I built this prototype to understand the technical approach behind these tools — learning by recreating. All credit for the original research methodology goes to the teams above.
