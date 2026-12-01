"""
Named entity recognition - spaCy from the midterm, plus new relationship
extraction and knowledge graph.

Course modules: 5 (syntax parsing) and 8 (NER).
Guidance notebook class: EntityRelationshipMapper.
"""

from src.utils.logger import get_logger
from config import settings

logger = get_logger(__name__)


class EntityRelationshipMapper:
    """Finds people, organizations and places, and how they connect."""

    def __init__(self, model_name: str = settings.SPACY_MODEL):
        import spacy  # imported here so the rest of the package loads without spaCy
        try:
            self.nlp = spacy.load(model_name)
        except OSError as err:
            raise OSError(
                f"spaCy model '{model_name}' not found. Run: python -m spacy download {model_name}"
            ) from err
        self._spacy = spacy

    # ------------------------------------------------------------------
    # Midterm: extract_entities
    # ------------------------------------------------------------------
    def _doc_to_entities(self, doc) -> list:
        return [{
            "text": ent.text.strip(),
            "label": ent.label_,
            "start": ent.start_char,
            "end": ent.end_char,
            "description": self._spacy.explain(ent.label_),
        } for ent in doc.ents if len(ent.text.strip()) > 1]

    def extract_entities(self, text) -> list:
        """Entities in one article: text, label, character positions, description."""
        if not text or not str(text).strip():
            return []
        return self._doc_to_entities(self.nlp(str(text)))

    def extract_entities_batch(self, texts, batch_size: int = 50) -> list:
        """Faster batch version using nlp.pipe (Sergio's midterm speed-up)."""
        return [self._doc_to_entities(doc)
                for doc in self.nlp.pipe([str(t) for t in texts],
                                         batch_size=batch_size, disable=["parser"])]

    # ------------------------------------------------------------------
    # Midterm: extract_syntactic_features (useful for relationships)
    # ------------------------------------------------------------------
    def extract_syntactic_features(self, text) -> dict:
        """Sentence count, subjects, objects and noun phrases from the dependency parse."""
        if not text:
            return {}
        doc = self.nlp(str(text))
        n_sents = len(list(doc.sents))
        return {
            "num_sentences": n_sents,
            "num_tokens": len(doc),
            "avg_sentence_length": len(doc) / n_sents if n_sents else 0.0,
            "noun_phrases": [c.text.lower() for c in doc.noun_chunks],
            "subjects": [t.text.lower() for t in doc if t.dep_ in ("nsubj", "nsubjpass")],
            "objects": [t.text.lower() for t in doc if t.dep_ in ("dobj", "iobj", "pobj")],
        }

    # ------------------------------------------------------------------
    # NEW for the final project
    # ------------------------------------------------------------------
    def extract_relationships(self, text) -> list:
        """TODO: Find (entity, relation, entity) triples, e.g. ("Tim Cook", "CEO of", "Apple").

        Hint: for each sentence, take entities that are the subject (nsubj) and object
        (dobj/pobj) of the same verb; the verb lemma becomes the relation.
        Return a list of dicts: {"source", "relation", "target", "sentence"}.
        """
        raise NotImplementedError("TODO: relationship extraction")

    def build_knowledge_graph(self, texts):
        """TODO: Build a networkx graph - nodes are entities, edges are relationships
        or co-occurrence in the same article (weight = number of articles)."""
        raise NotImplementedError("TODO: knowledge graph")

    def find_entity_connections(self, graph, entity1: str, entity2: str):
        """TODO: Shortest path between two entities in the knowledge graph
        (networkx.shortest_path)."""
        raise NotImplementedError("TODO: entity connections")
