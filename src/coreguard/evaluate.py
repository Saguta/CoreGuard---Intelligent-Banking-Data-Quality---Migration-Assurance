"""Compare raised exceptions with the generator's ground truth."""

import csv


def read_truth(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return {(row["rule_code"], row["entity_key"]) for row in csv.DictReader(handle)}


def evaluate(found, truth):
    """Both arguments are sets of (rule_code, entity_key)."""
    hits = found & truth
    return {
        "expected": len(truth),
        "raised": len(found),
        "precision": len(hits) / len(found) if found else 1.0,
        "recall": len(hits) / len(truth) if truth else 1.0,
        "missed": sorted(truth - found),
        "unexpected": sorted(found - truth),
    }
