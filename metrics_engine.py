"""
metrics_engine.py
Calculates:
  - Character-level Accuracy, Precision, Recall
  - Word-level Precision, Recall, F1
  - BLEU score  (nltk)
  - ROUGE-1, ROUGE-2, ROUGE-L  (rouge_score)
  - METEOR score  (nltk)
  - Final composite "% Correct" score
"""

import re
import math
from collections import Counter

import nltk
from nltk.translate.bleu_score import sentence_bleu, SmoothingFunction
from nltk.translate.meteor_score import meteor_score
from rouge_score import rouge_scorer

# Download required NLTK data (runs once, safe on all platforms)
def _ensure_nltk():
    packages = {
        "punkt":     "tokenizers/punkt",
        "punkt_tab": "tokenizers/punkt_tab",
        "wordnet":   "corpora/wordnet",
        "omw-1.4":   "corpora/omw-1.4",
    }
    for pkg, path in packages.items():
        try:
            nltk.data.find(path)
        except (LookupError, OSError):
            # OSError can occur on Windows when the path exists but in wrong format
            nltk.download(pkg, quiet=True)

_ensure_nltk()


# --------------------------------------------------------------------------- #
#  Text helpers
# --------------------------------------------------------------------------- #

def _normalize(text: str) -> str:
    """Lowercase + collapse whitespace."""
    text = text.lower()
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def _tokenize(text: str) -> list[str]:
    return nltk.word_tokenize(_normalize(text))


# --------------------------------------------------------------------------- #
#  Character-level metrics
# --------------------------------------------------------------------------- #

def _char_level_metrics(reference: str, hypothesis: str) -> dict:
    """
    Character-level precision / recall / accuracy using set intersection.
    Accuracy = fraction of ref chars present in hypothesis (recall-style).
    """
    ref_norm   = _normalize(reference).replace(' ', '')
    hyp_norm   = _normalize(hypothesis).replace(' ', '')

    ref_counter = Counter(ref_norm)
    hyp_counter = Counter(hyp_norm)

    # True positives = characters in common (min count)
    tp = sum((ref_counter & hyp_counter).values())
    fp = sum((hyp_counter - ref_counter).values())
    fn = sum((ref_counter - hyp_counter).values())

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    accuracy  = tp / len(ref_norm) if len(ref_norm) > 0 else 0.0

    return {
        "char_precision": round(precision * 100, 2),
        "char_recall":    round(recall    * 100, 2),
        "char_accuracy":  round(accuracy  * 100, 2),
    }


# --------------------------------------------------------------------------- #
#  Word-level metrics
# --------------------------------------------------------------------------- #

def _word_level_metrics(ref_tokens: list, hyp_tokens: list) -> dict:
    ref_counter = Counter(ref_tokens)
    hyp_counter = Counter(hyp_tokens)

    tp = sum((ref_counter & hyp_counter).values())
    fp = sum((hyp_counter - ref_counter).values())
    fn = sum((ref_counter - hyp_counter).values())

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        "word_precision": round(precision * 100, 2),
        "word_recall":    round(recall    * 100, 2),
        "word_f1":        round(f1        * 100, 2),
    }


# --------------------------------------------------------------------------- #
#  BLEU
# --------------------------------------------------------------------------- #

def _bleu_score(ref_tokens: list, hyp_tokens: list) -> float:
    smoother = SmoothingFunction().method4
    score = sentence_bleu(
        [ref_tokens],
        hyp_tokens,
        weights=(0.25, 0.25, 0.25, 0.25),
        smoothing_function=smoother,
    )
    return round(score * 100, 2)


# --------------------------------------------------------------------------- #
#  ROUGE
# --------------------------------------------------------------------------- #

def _rouge_scores(reference: str, hypothesis: str) -> dict:
    scorer = rouge_scorer.RougeScorer(['rouge1', 'rouge2', 'rougeL'], use_stemmer=True)
    scores = scorer.score(_normalize(reference), _normalize(hypothesis))
    return {
        "rouge1_f": round(scores['rouge1'].fmeasure * 100, 2),
        "rouge2_f": round(scores['rouge2'].fmeasure * 100, 2),
        "rougeL_f": round(scores['rougeL'].fmeasure * 100, 2),
    }


# --------------------------------------------------------------------------- #
#  METEOR
# --------------------------------------------------------------------------- #

def _meteor(ref_tokens: list, hyp_tokens: list) -> float:
    score = meteor_score([ref_tokens], hyp_tokens)
    return round(score * 100, 2)


# --------------------------------------------------------------------------- #
#  Composite "% Correct" score
# --------------------------------------------------------------------------- #

def _composite_score(metrics: dict) -> float:
    """
    Weighted average of key metrics to produce a single '% correct' figure.
    Weights are tuned to balance exact-match and semantic similarity.
    """
    weights = {
        "char_accuracy":  0.25,   # exact character match
        "word_f1":        0.20,   # word-level overlap
        "bleu":           0.15,   # n-gram precision
        "rouge1_f":       0.15,   # unigram recall
        "rouge2_f":       0.10,   # bigram precision
        "rougeL_f":       0.05,   # longest common subsequence
        "meteor":         0.10,   # semantic + synonym aware
    }
    total_weight = sum(weights.values())
    composite = sum(metrics[k] * w for k, w in weights.items())
    composite /= total_weight   # normalise (should already equal 1.0)
    return round(composite, 2)


# --------------------------------------------------------------------------- #
#  Public API
# --------------------------------------------------------------------------- #

def evaluate(reference: str, hypothesis: str) -> dict:
    """
    Compare extracted text (hypothesis) against ground-truth (reference).
    Returns all individual metrics + a final composite score.
    """
    ref_tokens = _tokenize(reference)
    hyp_tokens = _tokenize(hypothesis)

    char_metrics = _char_level_metrics(reference, hypothesis)
    word_metrics = _word_level_metrics(ref_tokens, hyp_tokens)

    bleu    = _bleu_score(ref_tokens, hyp_tokens)
    rouge   = _rouge_scores(reference, hypothesis)
    meteor  = _meteor(ref_tokens, hyp_tokens)

    all_metrics = {
        **char_metrics,
        **word_metrics,
        "bleu":    bleu,
        **rouge,
        "meteor":  meteor,
    }

    composite = _composite_score(all_metrics)

    return {
        "metrics": all_metrics,
        "final_score": composite,
        "interpretation": _interpret(composite),
    }


def _interpret(score: float) -> str:
    if score >= 90:
        return "Excellent – extraction is highly accurate"
    elif score >= 75:
        return "Good – most content extracted correctly"
    elif score >= 55:
        return "Fair – significant content captured but errors present"
    elif score >= 35:
        return "Poor – major extraction issues detected"
    else:
        return "Very Poor – extraction largely failed"
