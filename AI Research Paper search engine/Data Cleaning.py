"""
========================================
DATA CLEANING - Phase 1
========================================

Purpose:
--------
This script cleans the raw arXiv scientific research paper dataset to improve
data quality before preprocessing and embedding generation.

Cleaning Steps:
---------------
1. Load the raw dataset from CSV.
2. Remove rows with missing values in the 'title' or 'summary' columns.
3. Remove duplicate research papers based on:
   - Title and Summary
   - Paper ID
4. Clean the 'summary' text by:
   - Converting all text to lowercase.
   - Removing HTML tags.
   - Removing URLs and hyperlinks.
   - Removing email addresses.
   - Removing unnecessary special characters.
   - Preserving letters, numbers, and whitespace.
   - Removing extra spaces and line breaks.
5. Save the cleaned dataset as a new CSV file.

Output:
-------
arXiv_cleaned_dataset.csv

The cleaned dataset serves as the input for the data preprocessing stage.
"""

import pandas as pd
import re


def clean_content(text):
    # Handle missing or non-string values
    if not isinstance(text, str):
        return ""

    # Convert to lowercase
    text = text.lower()

    # Remove HTML tags
    text = re.sub(r"<[^>]+>", "", text)

    # Remove URLs
    text = re.sub(r"https?://\S+|www\.\S+", "", text)

    # Remove email addresses
    text = re.sub(r"\S+@\S+", "", text)

    # Keep letters, numbers and spaces only
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)

    # Remove extra whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text


# ===========================
# Load Dataset
# ===========================
print("Loading dataset...")

df = pd.read_csv(
    "./arXiv_scientific_dataset.csv",
    usecols=["id", "title", "summary"],
    low_memory=False
)

print(f"Dataset loaded successfully.")
print(f"Original rows: {len(df)}")
print(df.head())

# ===========================
# Remove Missing Values
# ===========================
print("\nRemoving missing values...")

df = df.dropna(subset=["title", "summary"])

print(f"Rows after dropna: {len(df)}")

# ===========================
# Remove Duplicates
# ===========================
print("\nRemoving duplicate title + summary...")

df = df.drop_duplicates(subset=["title", "summary"])

print(f"Rows after duplicate removal: {len(df)}")

print("\nRemoving duplicate IDs...")

df = df.drop_duplicates(subset=["id"])

print(f"Rows after ID duplicate removal: {len(df)}")

# ===========================
# Clean Summary
# ===========================
print("\nCleaning summaries...")

df["summary"] = df["summary"].apply(clean_content)

print("Summary cleaning completed.")

# ===========================
# Save CSV
# ===========================
print("\nSaving cleaned CSV...")

df.to_csv(
    "./arXiv_cleaned_dataset.csv",
    index=False,
    encoding="utf-8"
)

print("CSV saved successfully.")

# ===========================
# Save JSON
# ===========================
print("\nSaving cleaned JSON...")

# Remove indent=4 for much faster saving on large datasets
df.to_json(
    "./arXiv_cleaned_dataset.json",
    orient="records"
)

print("JSON saved successfully.")

# ===========================
# Final Report
# ===========================
print("\n========== DONE ==========")
print(f"Final dataset size: {len(df)} rows")
print("CSV  : arXiv_cleaned_dataset.csv")
print("JSON : arXiv_cleaned_dataset.json")
print("Data Cleaning is Success Full & now Phase 1 is Complete !")