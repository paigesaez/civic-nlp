# NLP Approach: Keyword Expansion + Phrase Matching

This document explains the text classification approach used in the CivicSearch prototype, based on research into the [LocalView dataset](https://pmc.ncbi.nlm.nih.gov/articles/PMC10015146/) methodology.

## Overview

We use a **dictionary-based classification** approach that combines:
1. **Single-word keywords** expanded via the Datamuse API
2. **Multi-word phrases** curated for civic domain specificity

This approach balances **broad coverage** (via keyword expansion) with **precision** (via exact phrase matching).

---

## Why Not Hand-Craft Keywords?

### The Problem

If we manually created keyword lists for 8 civic topics, we'd need to:
- Brainstorm every possible term (and inevitably miss many)
- Account for synonyms, regional variations, and jargon
- Repeat this process for each new topic
- Maintain consistency across topics

A human might define "housing" keywords as: `housing, apartment, rent, tenant`. But what about `dwelling, domicile, subsidized, HUD, mortgage, foreclosure, eviction`?

### The Solution: Seed + Expand

```
Human expertise (seeds)  →  Datamuse API  →  Comprehensive keyword set
     7 terms                                      200+ terms
```

We provide **seed terms** that capture the core concept, then Datamuse expands them using semantic relationships:

| Relation | What It Finds | Example: "housing" |
|----------|---------------|-------------------|
| `rel_trg` | Statistically co-occurring words | mortgage, foreclosure, HUD |
| `ml` | "Means like" - similar meaning | dwelling, residence, domicile |
| `rel_syn` | Direct synonyms | lodging, accommodation |

**Result:** From 7 seed terms, we generate 200+ related keywords per topic.

---

## Why Phrases Matter

### The Problem with Keywords Alone

Single-word matching creates ambiguity:
- "Affordable" + "housing" separately could match: "The affordable option for housing materials..."
- "Public" + "transit" separately could match: "The public commented on transit times..."
- "Land" + "use" separately matches almost anything

### Phrase Matching Adds Precision

Multi-word phrases are highly specific to civic discourse:

| Phrase | Specificity |
|--------|-------------|
| "affordable housing" | Housing policy term of art |
| "general fund" | Municipal budget concept |
| "zoning variance" | Land use regulatory term |
| "public transit" | Transportation policy term |

These phrases appear in city council meetings with very specific meanings. Matching them as units dramatically improves classification accuracy.

---

## Implementation Details

### Keyword Expansion (build_topics.py)

```python
# For each seed term, query Datamuse with multiple relationship types
relations = ["rel_trg", "ml", "rel_syn"]

for seed in seeds:
    for relation in relations:
        related_words = datamuse_api.query(seed, relation)
        keywords.update(related_words)
```

**Datamuse API endpoints used:**
- `rel_trg` - "Triggers" (statistically associated words)
- `ml` - "Means like" (semantic similarity)
- `rel_syn` - Synonyms

### Phrase Matching (classify.py)

```python
def find_phrases(text: str, phrases: list[str]) -> list[str]:
    normalized = text.lower()
    matched = []

    for phrase in phrases:
        # Word boundary matching prevents partial matches
        # e.g., "public housing" won't match "republic housing"
        pattern = r'\b' + re.escape(phrase) + r'\b'
        if re.search(pattern, normalized):
            matched.append(phrase)

    return matched
```

### Scoring Algorithm

```python
# Keywords: 1 point each
# Phrases: 3 points each (more specific = more valuable)
keyword_score = count(matched_keywords)
phrase_score = count(matched_phrases) * 3

# Normalize by text length
total_score = (keyword_score + phrase_score) / token_count
```

**Why weight phrases 3x?**
- Phrases are more specific signals of topic relevance
- A single phrase match ("affordable housing") is stronger evidence than three generic keyword matches ("the", "city", "council")
- Prevents keyword flooding from drowning out meaningful phrase matches

---

## Topic Data Structure

Each topic contains both keywords and phrases:

```json
{
  "topic": "housing",
  "seeds": ["housing", "affordable", "residential", "apartment", "rent", "tenant", "landlord"],
  "keywords": ["housing", "apartment", "dwelling", "residence", "mortgage", "foreclosure", ...],
  "keyword_count": 200,
  "phrases": ["affordable housing", "low income housing", "housing authority", "section 8", ...],
  "phrase_count": 16,
  "total_terms": 216
}
```

---

## Classification Output

For each transcript segment, we return:

```json
{
  "topic": "housing",
  "score": 0.42,
  "matched_keywords": ["housing", "affordable", "rent"],
  "matched_phrases": ["affordable housing", "housing authority", "section 8"]
}
```

This transparency helps with:
- Debugging classification decisions
- Understanding why a segment was tagged
- Tuning keyword/phrase lists based on results

---

## Current Topic Coverage

| Topic | Seeds | Keywords | Phrases | Total |
|-------|-------|----------|---------|-------|
| housing | 7 | 200 | 16 | 216 |
| zoning | 6 | 211 | 23 | 234 |
| budget | 7 | 183 | 20 | 203 |
| public_safety | 6 | 218 | 18 | 236 |
| infrastructure | 7 | 238 | 18 | 256 |
| education | 6 | 173 | 15 | 188 |
| environment | 6 | 213 | 20 | 233 |
| transportation | 7 | 221 | 20 | 241 |

**Total: ~1,800 terms across 8 topics**

---

## Comparison with Other Approaches

| Approach | Pros | Cons | Best For |
|----------|------|------|----------|
| **Hand-crafted keywords** | Full control, precise | Labor-intensive, misses terms | Small, narrow domains |
| **Datamuse expansion** | Broad coverage, fast to set up | Some noise, no phrases | General topic matching |
| **Our hybrid approach** | Coverage + precision | Requires phrase curation | Domain-specific classification |
| **ML topic modeling (LDA)** | Discovers topics automatically | Requires training data, less interpretable | Exploratory analysis |
| **Embeddings/transformers** | Semantic understanding | Compute-heavy, black box | When accuracy is critical |

### Why We Chose This Approach

1. **No training data required** - Works out of the box
2. **Interpretable** - Can see exactly why a segment was classified
3. **Domain-appropriate** - Civic discourse has predictable vocabulary
4. **Scalable** - Adding topics is fast (just add seeds + phrases)
5. **Tunable** - Easy to adjust keywords/phrases based on results

---

## Limitations and Future Improvements

### Current Limitations

1. **No context understanding** - "Fire the manager" matches public_safety due to "fire"
2. **No negation handling** - "We did not discuss housing" still matches housing
3. **English only** - Would need translation for multilingual content
4. **Static dictionaries** - Doesn't learn from new civic terminology

### Potential Improvements

1. **Add stopword filtering** - Remove common words from keyword matches
2. **Implement TF-IDF weighting** - Reduce impact of common terms
3. **Add negative keywords** - Exclude false positive triggers
4. **Consider embeddings** - Use sentence embeddings for semantic similarity
5. **Human-in-the-loop** - Flag low-confidence classifications for review

---

## References

- [LocalView Dataset Paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC10015146/) - Barari & Simko, Nature Scientific Data 2023
- [Datamuse API Documentation](https://www.datamuse.com/api/)
- [CivicSearch](https://civicsearch.org/) - Search interface built on LocalView data
