"""
========================================
PHASE 7: BERT TOPIC CLASSIFICATION
========================================

Purpose:
--------
Train a BERT model to classify research papers into their respective
research categories using the paper title and summary.

Input:
------
arXiv_cleaned_dataset.csv

Columns Required:
-----------------
title
summary
category

Output:
-------
trained_bert_classifier/
"""

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

from datasets import Dataset

from transformers import (
    BertTokenizer,
    BertForSequenceClassification,
    TrainingArguments,
    Trainer
)

import numpy as np
import evaluate

# -----------------------------
# Load Dataset
# -----------------------------

df = pd.read_csv("arXiv_cleaned_dataset.csv")

# Combine title and summary
df["text"] = df["title"] + ". " + df["summary"]

# Keep required columns
df = df[["text", "category"]]

# Remove missing values
df = df.dropna()

# -----------------------------
# Encode Labels
# -----------------------------

encoder = LabelEncoder()

df["label"] = encoder.fit_transform(df["category"])

num_labels = len(encoder.classes_)

# -----------------------------
# Train/Test Split
# -----------------------------

train_df, test_df = train_test_split(
    df,
    test_size=0.2,
    random_state=42,
    stratify=df["label"]
)

train_dataset = Dataset.from_pandas(train_df)
test_dataset = Dataset.from_pandas(test_df)

# -----------------------------
# Load Tokenizer
# -----------------------------

tokenizer = BertTokenizer.from_pretrained("bert-base-uncased")

def tokenize(batch):
    return tokenizer(
        batch["text"],
        truncation=True,
        padding="max_length",
        max_length=256
    )

train_dataset = train_dataset.map(tokenize, batched=True)
test_dataset = test_dataset.map(tokenize, batched=True)

train_dataset.set_format(
    type="torch",
    columns=["input_ids", "attention_mask", "label"]
)

test_dataset.set_format(
    type="torch",
    columns=["input_ids", "attention_mask", "label"]
)

# -----------------------------
# Load Model
# -----------------------------

model = BertForSequenceClassification.from_pretrained(
    "bert-base-uncased",
    num_labels=num_labels
)

# -----------------------------
# Accuracy Metric
# -----------------------------

accuracy = evaluate.load("accuracy")

def compute_metrics(eval_pred):
    logits, labels = eval_pred

    predictions = np.argmax(logits, axis=-1)

    return accuracy.compute(
        predictions=predictions,
        references=labels
    )

# -----------------------------
# Training Arguments
# -----------------------------

training_args = TrainingArguments(
    output_dir="./trained_bert_classifier",
    eval_strategy="epoch",
    save_strategy="epoch",
    learning_rate=2e-5,
    per_device_train_batch_size=16,
    per_device_eval_batch_size=16,
    num_train_epochs=3,
    weight_decay=0.01,
    logging_dir="./logs",
)

# -----------------------------
# Trainer
# -----------------------------

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=test_dataset,
    compute_metrics=compute_metrics
)

# -----------------------------
# Train
# -----------------------------

trainer.train()

# -----------------------------
# Save Model
# -----------------------------

model.save_pretrained("trained_bert_classifier")
tokenizer.save_pretrained("trained_bert_classifier")

print("Training Complete!")