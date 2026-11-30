"""
search_tool.py: the tool the model can call. RAG in miniature: how the model gets information it doesn't have.

What it does:
  - search_library(): a plain Python function that finds existing prompts, skills, and
    workflows matching a colleague's idea (this is the retrieval step, like the R in RAG)
  - SEARCH_TOOL: the description we hand to the model so it knows the tool exists,
    what it does, and what to pass it

Important: the model never runs this code. It only sees SEARCH_TOOL, asks us to run
the function, and we send the result back.

RAG retrieval only returns what’s in the index, so governance means indexing approved sources only,
filtering results by the user’s permissions at query time, separating indexes by sensitivity,
citing sources, and logging what was retrieved
"""

from use_case_router.infra.data_io import load_library

LIBRARY = load_library()  # read library.json once, at startup

# Common words that would match everything and tell us nothing
STOPWORDS = {"a", "an", "the", "to", "of", "and", "for", "in", "on", "we", "i", "can", "ai",
             "my", "our", "you", "it", "is", "are", "be", "with", "that", "this", "from",
             "into", "do", "does", "use", "want", "need", "help", "me", "us", "how"}


def search_library(query: str, limit: int = 5) -> list[dict]:
    """Return up to `limit` library entries that match the query, best first, with a match score."""
    words = [w.strip(".,?!;:\"'()") for w in query.lower().split()]
    words = [w for w in words if len(w) > 2 and w not in STOPWORDS]
    scored = []
    for entry in LIBRARY:
        haystack = (entry["name"] + " " + entry["description"]).lower()
        score = sum(1 for w in words if w in haystack)  # how many query words appear
        if score > 0:
            scored.append((score, entry))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [{**entry, "match_score": score} for score, entry in scored[:limit]]

SEARCH_TOOL = {
    "name": "search_library",
    "description": (
        "Search the library of existing prompts, skills, and workflows for items that match "
        "a colleague's idea. Call this before deciding anything. Returns up to 5 matches, each "
        "with a match_score (higher is a stronger match), an id, name, type, status, owner, and description. An empty list means nothing "
        "similar exists."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Short keywords describing the task, e.g. 'summarize long reports'",
            },
            "limit": {"type": "integer", "description": "Maximum number of results (default 5)"},
        },
        "required": ["query"],
    },
}


if __name__ == "__main__":
    for q in ["summarize long reports", "turn meeting notes into action items",
              "review contracts for unusual clauses", "automate nightly dashboard numbers into slides"]:
        print(q, "->", [(e["id"], e["name"], e["match_score"]) for e in search_library(q)])
