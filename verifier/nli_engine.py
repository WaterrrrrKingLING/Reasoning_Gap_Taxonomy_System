"""Load an NLI model and run inference on (premise, hypothesis) pairs."""

from typing import List, Dict


class NLIEngine:
    """Wraps a HuggingFace zero-shot-classification pipeline for NLI."""

    def __init__(self, model_name: str = "roberta-large-mnli", device: int = -1):
        from transformers import pipeline

        self.model_name = model_name
        self._pipe = pipeline(
            "text-classification",
            model=model_name,
            device=device,
        )

    def run(self, pairs: List[Dict], batch_size: int = 32) -> List[Dict]:
        """Run NLI on a list of pairs, attaching label and score.

        Each pair must have 'premise' and 'hypothesis' keys.
        Returns the pairs list with 'nli_label' and 'nli_score' added.
        """
        texts = [f"{p['premise']}</s></s>{p['hypothesis']}" for p in pairs]
        results = self._pipe(texts, batch_size=batch_size, truncation=True)

        for pair, result in zip(pairs, results):
            pair["nli_label"] = result["label"]
            pair["nli_score"] = result["score"]

        return pairs
