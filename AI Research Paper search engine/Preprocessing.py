import pandas as pd
import numpy as np
"""
========================================
DATA PREPROCESSING - Phase 2
========================================

Purpose:
--------
This script prepares the cleaned research paper dataset for semantic embedding
using Sentence-BERT (SBERT).

Preprocessing Steps:
--------------------
1. Load the cleaned dataset.
2. Combine the 'title' and 'summary' columns into a single text field.
3. Preserve the unique paper ID for future retrieval.
4. Create a new dataset containing only:
      - id
      - text (title + summary)
5. Save the processed dataset as a CSV file.

Output:
-------
preprocessing.csv

Example Format:
---------------
id,text
cs-9308101v1,"Dynamic Backtracking. Because of their occasional need..."
cs-9308102v1,"A Market-Oriented Programming Environment. Market price systems..."

The resulting dataset is optimized for SBERT embedding generation, where each
paper is represented by a single textual document while retaining its unique ID.
The generated embeddings will later be indexed using FAISS to enable fast and
accurate semantic search over research papers.
"""

df = pd.read_csv("./arXiv_cleaned_dataset.csv")
print(df.head())

# Apply preprocessing 
df['Text'] = df["title"].fillna("") + " . " + df["summary"].fillna("")
preprocessed_data = df[["id","Text"]]

# Store Preprocessed Data on CSV File
preprocessed_data.to_csv(
    "Preprocessed Data.csv",
    index=False
)
print(preprocessed_data.head())

print("File Creation is Success Full Now Phase 2 is Complete !")