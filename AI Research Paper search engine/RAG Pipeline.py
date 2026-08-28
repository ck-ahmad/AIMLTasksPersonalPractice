"""
========================================
PHASE 8: RAG PIPELINE
RETRIEVAL-AUGMENTED GENERATION
========================================

Purpose:
--------
This phase combines the existing semantic search system with a Large
Language Model (LLM) to answer user questions based on retrieved
research papers.

Workflow:
---------
1. Load research paper embeddings from JSONL.
2. Load the SBERT embedding model.
3. Accept a question from the user.
4. Generate an embedding for the question.
5. Calculate cosine similarity against stored paper embeddings.
6. Retrieve the Top-K most relevant papers.
7. Fetch complete paper details from PostgreSQL.
8. Build a context using the retrieved papers.
9. Send the context and user question to an LLM.
10. Generate a grounded answer.
11. Display the answer and source papers.

Input:
------
- research_paper_embeddings.jsonl
- PostgreSQL database: research_papers
- papers table

Output:
-------
- AI-generated answer based on retrieved research papers
- Source papers used for the answer
========================================
"""

import os
import numpy as np
import pandas as pd

from sqlalchemy import create_engine, text
from sentence_transformers import SentenceTransformer
from openai import OpenAI


# ==================================================
# 1. CONFIGURATION
# ==================================================

TOP_K = 5

EMBEDDINGS_FILE = "research_paper_embeddings.jsonl"

DB_URL = (
    "postgresql://scraper_user:newpassword@localhost:5432/research_papers"
)


# ==================================================
# 2. CONNECT TO POSTGRESQL
# ==================================================

print("Connecting to PostgreSQL...")

engine = create_engine(DB_URL)

print("PostgreSQL connected successfully.")


# ==================================================
# 3. LOAD EMBEDDINGS
# ==================================================

print("\nLoading paper embeddings...")

df = pd.read_json(
    EMBEDDINGS_FILE,
    lines=True
)

print(f"Loaded {len(df)} research paper embeddings.")


# ==================================================
# 4. CONVERT EMBEDDINGS TO NUMPY MATRIX
# ==================================================

print("\nPreparing embedding matrix...")

embeddings = np.vstack(df["embedding"].values).astype("float32")

# Normalize embeddings once
embedding_norms = np.linalg.norm(
    embeddings,
    axis=1,
    keepdims=True
)

embeddings = embeddings / np.clip(
    embedding_norms,
    1e-10,
    None
)

print("Embedding matrix ready.")


# ==================================================
# 5. LOAD SBERT MODEL
# ==================================================

print("\nLoading SBERT model...")

model = SentenceTransformer(
    "all-MiniLM-L6-v2"
)

print("SBERT model loaded successfully.")


# ==================================================
# 6. LOAD OPENAI CLIENT
# ==================================================

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

if not os.getenv("OPENAI_API_KEY"):
    raise ValueError(
        "OPENAI_API_KEY was not found. "
        "Set it as an environment variable before running the program."
    )


# ==================================================
# 7. SEMANTIC RETRIEVAL FUNCTION
# ==================================================

def search_papers(query, top_k=5):
    """
    Searches for the most semantically similar research papers.
    """

    # Generate query embedding
    query_embedding = model.encode(
        query,
        convert_to_numpy=True
    ).astype("float32")

    # Normalize query embedding
    query_embedding = (
        query_embedding /
        np.clip(np.linalg.norm(query_embedding), 1e-10, None)
    )

    # Cosine similarity
    similarities = embeddings @ query_embedding

    # Get indices of Top-K papers
    top_indices = np.argsort(similarities)[-top_k:][::-1]

    # Create results
    results = pd.DataFrame({
        "id": df.iloc[top_indices]["id"].values,
        "similarity": similarities[top_indices]
    })

    return results


# ==================================================
# 8. FETCH PAPER DETAILS FROM POSTGRESQL
# ==================================================

def get_paper_details(paper_ids):
    """
    Retrieves complete paper information from PostgreSQL.
    """

    query = text("""
        SELECT
            id,
            title,
            summary,
            text
        FROM papers
        WHERE id = ANY(:ids)
    """)

    with engine.connect() as connection:

        result = connection.execute(
            query,
            {"ids": paper_ids}
        )

        papers = pd.DataFrame(
            result.fetchall(),
            columns=result.keys()
        )

    return papers


# ==================================================
# 9. BUILD RAG CONTEXT
# ==================================================

def build_context(papers):
    """
    Creates a text context from the retrieved papers.
    """

    context_parts = []

    for _, row in papers.iterrows():

        paper_context = f"""
PAPER ID: {row["id"]}

TITLE: {row["title"]}

SUMMARY:
{row["summary"]}
"""

        context_parts.append(paper_context)

    return "\n\n".join(context_parts)


# ==================================================
# 10. GENERATE RAG ANSWER
# ==================================================

def generate_answer(question, context):
    """
    Sends retrieved research context and the user's question
    to the LLM.
    """

    prompt = f"""
You are an AI Research Paper Assistant.

Answer the user's question using ONLY the information provided
in the research paper context below.

Rules:
1. Do not use outside knowledge.
2. Do not invent information.
3. If the context does not contain enough information, clearly say:
   "I could not find sufficient information in the retrieved papers."
4. Provide a clear and concise answer.
5. Mention relevant paper titles when appropriate.

RESEARCH PAPER CONTEXT:
-----------------------
{context}

USER QUESTION:
--------------
{question}
"""

    response = client.responses.create(
        model="gpt-5.6-luna",
        input=prompt
    )

    return response.output_text


# ==================================================
# 11. MAIN RAG PIPELINE
# ==================================================

print("\n" + "=" * 70)
print("AI RESEARCH PAPER RAG SYSTEM")
print("=" * 70)

while True:

    question = input(
        "\nAsk a question about research papers "
        "(or type 'exit' to quit): "
    )

    if question.lower() == "exit":
        print("\nRAG system closed.")
        break

    if not question.strip():
        print("Please enter a valid question.")
        continue

    print("\nSearching relevant research papers...")

    # Step 1: Retrieve relevant papers
    search_results = search_papers(
        question,
        top_k=TOP_K
    )

    paper_ids = search_results["id"].tolist()

    print(f"Retrieved {len(paper_ids)} relevant papers.")

    # Step 2: Get details from PostgreSQL
    papers = get_paper_details(paper_ids)

    # Step 3: Add similarity scores
    papers = papers.merge(
        search_results,
        on="id",
        how="inner"
    )

    # Keep original similarity ranking
    papers = papers.sort_values(
        by="similarity",
        ascending=False
    )

    # Step 4: Build context
    context = build_context(papers)

    print("Building RAG context...")

    # Step 5: Generate answer
    print("Generating AI answer...\n")

    answer = generate_answer(
        question,
        context
    )

    # ==================================================
    # DISPLAY ANSWER
    # ==================================================

    print("=" * 70)
    print("AI ANSWER")
    print("=" * 70)

    print(answer)

    # ==================================================
    # DISPLAY SOURCES
    # ==================================================

    print("\n" + "=" * 70)
    print("RETRIEVED SOURCE PAPERS")
    print("=" * 70)

    for rank, (_, row) in enumerate(
        papers.iterrows(),
        start=1
    ):

        print(f"\n[{rank}] {row['title']}")
        print(f"Paper ID: {row['id']}")
        print(f"Similarity: {row['similarity']:.4f}")
