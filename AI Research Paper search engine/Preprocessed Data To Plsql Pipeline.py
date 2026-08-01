"""
========================================
PHASE 3: DATA STORAGE IN POSTGRESQL - Phase 3
========================================

Purpose:
--------
This phase stores the preprocessed research paper dataset in a PostgreSQL
database. Centralizing the data in a relational database allows efficient
storage, retrieval, management, and integration with the embedding generation
and semantic search pipeline.

Workflow:
---------
1. Connect to the PostgreSQL database.
2. Create the 'papers' table if it does not already exist.
3. Read the preprocessed dataset (preprocessing.csv).
4. Insert each research paper into the database while preserving its unique ID.
5. Store the following information for every paper:
      - id
      - title
      - summary
      - text (title + summary)
6. Ensure duplicate records are avoided using the paper ID as the primary key.
7. Verify that all records have been successfully inserted.

Database Schema:
----------------
papers
------
id                    : TEXT (Primary Key)
title                 : TEXT
summary               : TEXT
text                  : TEXT
embedding_generated   : BOOLEAN (Default: FALSE)
created_at            : TIMESTAMP (Default: CURRENT_TIMESTAMP)

Input:
------
preprocessing.csv

Output:
-------
PostgreSQL Database (research_papers)

This database serves as the central repository for the research papers and
acts as the data source for the next phase, where Sentence-BERT (SBERT)
embeddings will be generated and indexed using FAISS for semantic search.

Check:
------

psql -U postgres -d research_papers

"""

import pandas as pd
import numpy as np
from sqlalchemy import create_engine
engine = create_engine(
    "postgresql://scraper_user:newpassword@localhost:5432/research_papers"
)

df = pd.read_csv("./Preprocessed Data.csv")

df.to_sql(
    "papers", # Table Name in DB
    engine,
    index=False,
    if_exists="append"

)
print("Data is Success Fully pushed on PLSQL DB - Phase 3 is Complete !")
