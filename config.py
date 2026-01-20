"""
Configuration for CivicSearch Prototype
"""

# Single-word seed terms for keyword expansion via Datamuse
TOPIC_SEEDS = {
    "housing": ["housing", "affordable", "residential", "apartment", "rent", "tenant", "landlord"],
    "zoning": ["zoning", "variance", "permit", "rezoning", "setback", "density"],
    "budget": ["budget", "fiscal", "appropriation", "revenue", "expenditure", "tax", "funding"],
    "public_safety": ["police", "fire", "emergency", "safety", "crime", "enforcement"],
    "infrastructure": ["roads", "utilities", "water", "sewer", "bridge", "maintenance", "construction"],
    "education": ["school", "education", "students", "teachers", "curriculum", "district"],
    "environment": ["environment", "climate", "sustainability", "recycling", "parks", "green"],
    "transportation": ["transit", "traffic", "parking", "sidewalk", "bicycle", "bus", "commute"],
}

# Multi-word phrases (not expanded via Datamuse - used as-is)
# These are common civic terms that must be matched as complete phrases
TOPIC_PHRASES = {
    "housing": [
        "affordable housing", "low income housing", "public housing", "housing authority",
        "housing development", "housing project", "rent control", "rental assistance",
        "section 8", "housing voucher", "fair housing", "housing crisis",
        "homeless shelter", "transitional housing", "senior housing", "mixed income",
    ],
    "zoning": [
        "land use", "zoning ordinance", "zoning variance", "zoning board",
        "conditional use", "special use permit", "building permit", "site plan",
        "master plan", "comprehensive plan", "planned unit development", "PUD",
        "floor area ratio", "FAR", "building height", "lot coverage",
        "mixed use", "single family", "multi family", "residential zone",
        "commercial zone", "industrial zone", "overlay district",
    ],
    "budget": [
        "general fund", "capital budget", "operating budget", "fiscal year",
        "budget amendment", "budget hearing", "tax rate", "property tax",
        "sales tax", "tax levy", "mill rate", "tax increase",
        "budget deficit", "budget surplus", "reserve fund", "rainy day fund",
        "bond issue", "municipal bond", "debt service", "capital improvement",
    ],
    "public_safety": [
        "police department", "fire department", "public safety", "law enforcement",
        "crime rate", "violent crime", "property crime", "emergency services",
        "911 services", "first responders", "police chief", "fire chief",
        "community policing", "neighborhood watch", "traffic enforcement",
        "fire prevention", "emergency management", "disaster preparedness",
    ],
    "infrastructure": [
        "public works", "road repair", "street maintenance", "water main",
        "sewer line", "storm drain", "stormwater management", "water treatment",
        "wastewater treatment", "utility infrastructure", "bridge repair",
        "capital improvement", "infrastructure project", "road construction",
        "sidewalk repair", "curb and gutter", "street lighting", "traffic signal",
    ],
    "education": [
        "public school", "school district", "school board", "board of education",
        "school budget", "teacher salary", "class size", "special education",
        "charter school", "school choice", "after school program", "head start",
        "early childhood", "community college", "vocational training",
    ],
    "environment": [
        "climate change", "climate action", "greenhouse gas", "carbon footprint",
        "renewable energy", "solar panel", "clean energy", "energy efficiency",
        "recycling program", "waste management", "solid waste", "composting",
        "green space", "open space", "urban forest", "tree canopy",
        "air quality", "water quality", "environmental impact", "sustainability plan",
    ],
    "transportation": [
        "public transit", "public transportation", "bus service", "bus route",
        "light rail", "commuter rail", "bike lane", "bicycle infrastructure",
        "pedestrian safety", "traffic calming", "speed limit", "traffic study",
        "parking lot", "parking garage", "street parking", "parking meter",
        "complete streets", "road diet", "crosswalk", "traffic congestion",
    ],
}

# Datamuse API settings
DATAMUSE_BASE_URL = "https://api.datamuse.com/words"
DATAMUSE_MAX_RESULTS = 20  # Max related words per seed term

# Classifier settings
MIN_KEYWORD_SCORE = 0.3  # Minimum score to assign a topic to a segment
TOP_TOPICS_PER_SEGMENT = 2  # Max topics to assign per segment
SEGMENT_WINDOW_SIZE = 5  # Number of transcript segments to group together

# File paths
DATA_DIR = "data"
TRANSCRIPTS_DIR = f"{DATA_DIR}/transcripts"
TOPICS_DIR = f"{DATA_DIR}/topics"
RESULTS_DIR = f"{DATA_DIR}/results"
CHANNELS_FILE = "channels.json"
