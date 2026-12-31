from __future__ import annotations


def classification_metrics(expected: list[str], predicted: list[str]) -> dict:
    if len(expected) != len(predicted):
        raise ValueError("expected and predicted must have the same length")
    if not expected:
        return {"samples": 0, "accuracy": 0.0, "macro_precision": 0.0, "macro_recall": 0.0, "macro_f1": 0.0, "per_class": {}}
    labels = sorted(set(expected) | set(predicted))
    correct = sum(a == b for a, b in zip(expected, predicted))
    classes = {}
    for label in labels:
        tp = sum(a == label and b == label for a, b in zip(expected, predicted))
        fp = sum(a != label and b == label for a, b in zip(expected, predicted))
        fn = sum(a == label and b != label for a, b in zip(expected, predicted))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        classes[label] = {"precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4), "support": sum(a == label for a in expected)}
    return {
        "samples": len(expected), "accuracy": round(correct / len(expected), 4),
        "macro_precision": round(sum(v["precision"] for v in classes.values()) / len(labels), 4),
        "macro_recall": round(sum(v["recall"] for v in classes.values()) / len(labels), 4),
        "macro_f1": round(sum(v["f1"] for v in classes.values()) / len(labels), 4),
        "per_class": classes,
    }
