# ###########################
# My Code Code Below
# Issue : Causing a memory error when loading the entire embeddings into memory
# Solution : similarity is broke down in 2 Parts PID & SIM
# ##########################
import numpy as np
import pandas as pd
from sqlalchemy import create_engine
print("Loading libraries (this can take 20-40s on CPU)...")
from sentence_transformers import SentenceTransformer
print("Libraries loaded.")

# Create a connection to the PostgreSQL database
engine = create_engine(
    "postgresql://scraper_user:newpassword@localhost:5432/research_papers"
)

# Load SBERT model
model = SentenceTransformer('all-MiniLM-L6-v2')

# Accept the query from the user
user_query = input("Enter your search query: ")

# Generate the embedding for the query
query_embedding = model.encode([user_query])[0]
query_embedding = query_embedding / np.linalg.norm(query_embedding)

# ---- FIX: read the JSONL file in chunks instead of loading it all at once ----
# This avoids the memory error while keeping only the top 5 results in memory.
CHUNKSIZE = 5000
top_results = None

reader = pd.read_json("research_paper_embeddings.jsonl", lines=True, chunksize=CHUNKSIZE)

total_loaded = 0
for chunk in reader:
    total_loaded += len(chunk)

    embeddings = np.vstack(chunk["embedding"].values)  # type: ignore
    embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)

    similarities = embeddings @ query_embedding
    chunk["similarity"] = similarities

    if top_results is None:
        top_results = chunk[["id", "similarity"]].sort_values(by="similarity", ascending=False).head(5)
    else:
        combined = pd.concat([top_results, chunk[["id", "similarity"]]])
        top_results = combined.sort_values(by="similarity", ascending=False).head(5)

print(f"Loaded {total_loaded} embeddings from research_paper_embeddings.jsonl")
print("Top 5 most similar research papers:")
print(top_results[["id", "similarity"]])

# Get ids of the top 5 results
paper_ids = top_results["id"].tolist()

# ---- FIX: use SELECT * since the "papers" table's exact column names weren't confirmed ----
sql_query = """
SELECT *
FROM papers
WHERE id = ANY(%(ids)s)
"""

papers = pd.read_sql(
    sql_query,
    engine,
    params={"ids": paper_ids},  # pyright: ignore[reportArgumentType]
)

print(f"Columns in papers table: {papers.columns.tolist()}")

# Merge the top results with the retrieved paper details
results = papers.merge(
    top_results[["id", "similarity"]],
    on="id"
)

results = results.sort_values(by="similarity", ascending=False)

# ---- FIX: safely handle title/summary columns that may not match exactly ----
def safe_get(row, *candidates):
    for col in candidates:
        if hasattr(row, col):
            val = getattr(row, col)
            if val is not None:
                return val
    return "(not available)"

for i, row in enumerate(results.itertuples(), start=1):
    print("=" * 80)
    print(f"Rank: {i}")
    print(f"ID: {row.id}")
    print(f"Similarity: {row.similarity:.4f}")
    title = safe_get(row, "title", "paper_title", "name", "heading")
    summary = safe_get(row, "summary", "abstract", "description")
    print(f"Title: {title}")
    print("\nSummary:")
    print(str(summary)[:500], "...")
    print("=" * 80)

# Save the search results to a JSON file
output_file = "search_results.json"

results.to_json(
    output_file,
    orient="records",
    indent=4,
    force_ascii=False
)

print(f"\nResults saved to '{output_file}'")
