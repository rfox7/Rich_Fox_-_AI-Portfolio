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
    # NEW for the final project: relationships and knowledge graph
    # ------------------------------------------------------------------
    SUBJECT_DEPS = ("nsubj", "nsubjpass")
    OBJECT_DEPS = ("dobj", "attr", "oprd", "dative")

    @staticmethod
    def clean_name(text: str) -> str:
        """Tidy an entity name: drop a leading "the", a trailing "'s" and extra spaces."""
        name = " ".join(str(text).split())
        if name.lower().startswith("the "):
            name = name[4:]
        for suffix in ("'s", "’s", "'", "’"):
            if name.endswith(suffix):
                name = name[: -len(suffix)]
        return name.strip(" ,.-")

    JUNK_MARKS = ("/", "@", "©", "|", "http", "www.")

    @classmethod
    def canonical_name(cls, text: str) -> str:
        """``clean_name`` plus: map spelling variants to one name ("U.S." and "America"
        -> "United States", see settings.ENTITY_ALIASES) and return "" for page
        clutter such as photo credits ("Brendan McDermid / Reuters") or links."""
        name = cls.clean_name(text)
        if any(mark in name for mark in cls.JUNK_MARKS):
            return ""
        return settings.ENTITY_ALIASES.get(name, name)

    @staticmethod
    def _site_key(source) -> str:
        """'automotiveworld.com' -> 'automotiveworld' (used to spot a site's own name)."""
        if not source or not isinstance(source, str):
            return ""
        parts = source.lower().split(":")[0].split(".")
        main = parts[-2] if len(parts) >= 2 else parts[0]
        return "".join(ch for ch in main if ch.isalnum())

    @staticmethod
    def _is_own_site(name: str, site_key: str) -> bool:
        """True if an entity is just the article's own website ("Automotive World" on
        automotiveworld.com), which sites repeat on every page."""
        if not site_key:
            return False
        key = "".join(ch for ch in name.lower() if ch.isalnum())
        return key == site_key or (len(key) >= 5 and key in site_key)

    @staticmethod
    def _entity_index(doc, labels):
        """Map each token position to the entity span it belongs to."""
        index = {}
        for ent in doc.ents:
            if ent.label_ in labels:
                for tok in ent:
                    index[tok.i] = ent
        return index

    @staticmethod
    def _entity_for(token, index):
        """The entity a noun refers to: the token itself, or its apposition/compound."""
        if token.i in index:
            return index[token.i]
        for child in token.children:
            if child.dep_ in ("appos", "compound", "flat") and child.i in index:
                return index[child.i]
        return None

    @staticmethod
    def _with_conjuncts(token):
        """A token plus anything joined to it with "and"/"or" ("Apple and Google")."""
        return [token] + [t for t in token.conjuncts]

    def _relations_in_sentence(self, sent, index):
        """(source entity, relation text, target entity) triples found in one sentence."""
        found = []

        def add(src, rel, tgt):
            if src is not None and tgt is not None and src.start != tgt.start:
                found.append((src, rel, tgt))

        for verb in sent:
            if verb.pos_ not in ("VERB", "AUX"):
                continue
            subjects = [c for c in verb.children if c.dep_ in self.SUBJECT_DEPS]
            if not subjects and verb.dep_ in ("xcomp", "conj") and verb.head.pos_ in ("VERB", "AUX"):
                # "Musk agreed to buy Twitter": the subject of "agreed" also does "buy"
                subjects = [c for c in verb.head.children if c.dep_ in self.SUBJECT_DEPS]
            passive = any(c.dep_ == "nsubjpass" for c in verb.children)
            lemma = verb.lemma_.lower()

            for subj in [s for tok in subjects for s in self._with_conjuncts(tok)]:
                src = self._entity_for(subj, index)
                for child in verb.children:
                    if child.dep_ in self.OBJECT_DEPS:                       # "X acquired Y"
                        for obj in self._with_conjuncts(child):
                            add(src, lemma, self._entity_for(obj, index))
                    elif child.dep_ == "agent" and passive:                  # "Y was acquired by X"
                        for pobj in [p for p in child.children if p.dep_ == "pobj"]:
                            for obj in self._with_conjuncts(pobj):
                                add(self._entity_for(obj, index), lemma, src)
                    elif child.dep_ == "prep":                                # "X met with Y"
                        for pobj in [p for p in child.children if p.dep_ == "pobj"]:
                            for obj in self._with_conjuncts(pobj):
                                add(src, f"{lemma} {child.text.lower()}",
                                    self._entity_for(obj, index))

        # Titles: "Tim Cook, chief executive of Apple" and "Apple CEO Tim Cook"
        for ent in {id(e): e for e in index.values()}.values():
            if ent.label_ != "PERSON" or ent.sent != sent:
                continue
            for title in ent.root.children:
                if title.i in index:
                    continue
                if title.dep_ == "appos":
                    words = [t.text for t in title.lefts if t.dep_ in ("amod", "compound")
                             and t.i not in index] + [title.text]
                    for prep in [c for c in title.children if c.dep_ == "prep"]:
                        for pobj in [p for p in prep.children if p.dep_ == "pobj"]:
                            add(ent, f"{' '.join(words)} {prep.text}".lower(),
                                self._entity_for(pobj, index))
                elif title.dep_ == "compound" and title.pos_ in ("NOUN", "PROPN"):
                    for org_tok in title.children:
                        if org_tok.dep_ in ("compound", "poss") and org_tok.i in index:
                            add(ent, f"{title.text} of".lower(), index[org_tok.i])
        return found

    def extract_relationships(self, text, labels=None) -> list:
        """Who did what to whom: (entity, relation, entity) triples from the dependency parse.

        For each sentence, an entity that is the subject of a verb is linked to an
        entity that is its object, e.g. "Microsoft acquired LinkedIn" ->
        (Microsoft, acquire, LinkedIn). Also handles "by" in the passive
        ("LinkedIn was acquired by Microsoft"), prepositions ("met with"),
        "agreed to buy", and job titles ("Tim Cook, chief executive of Apple" ->
        (Tim Cook, chief executive of, Apple)).

        Args:
            text: Article text with normal capitalization (lowercase text hides names).
            labels: Entity types to keep, default settings.GRAPH_ENTITY_LABELS.

        Returns:
            list of dicts: source, source_label, relation, target, target_label, sentence.
        """
        if not text or not str(text).strip():
            return []
        return self._relations_from_doc(self.nlp(str(text)), labels)

    def _relations_from_doc(self, doc, labels=None):
        labels = set(labels or settings.GRAPH_ENTITY_LABELS)
        index = self._entity_index(doc, labels)
        results, seen = [], set()
        for sent in doc.sents:
            for src, rel, tgt in self._relations_in_sentence(sent, index):
                row = (self.canonical_name(src.text), rel, self.canonical_name(tgt.text))
                if row in seen or not row[0] or not row[2] or row[0] == row[2]:
                    continue
                seen.add(row)
                results.append({"source": row[0], "source_label": src.label_,
                                "relation": rel,
                                "target": row[2], "target_label": tgt.label_,
                                "sentence": sent.text.strip()})
        return results

    def build_knowledge_graph(self, texts, article_ids=None, sources=None, labels=None,
                              max_entities_per_article: int = settings.GRAPH_MAX_ENTITIES_PER_ARTICLE,
                              min_mentions: int = settings.GRAPH_MIN_MENTIONS,
                              batch_size: int = 50):
        """Build a network of who/what appears with whom across many articles.

        - **Nodes** are entities (people, organizations, places, ...), with ``label``
          (entity type) and ``articles`` (how many articles mention them).
        - **Edges** join two entities that appear in the same article (``weight`` =
          number of such articles) and keep any relationships found between them
          (``relations``, e.g. ["acquire"]).
        - To keep the graph readable, each article links only its
          ``max_entities_per_article`` most-mentioned entities, and entities seen in
          fewer than ``min_mentions`` articles are dropped (relationship edges are
          kept either way).

        Args:
            texts: Article texts (normal capitalization).
            article_ids: Optional ids, stored on edges as ``article_ids``.
            sources: Optional website of each article (e.g. CC-News ``source``). An
                entity that is just the article's own site name ("Automotive World"
                on automotiveworld.com) is ignored for that article.

        Returns:
            networkx.Graph. Also sets ``self.relationships``: a DataFrame of every
            relationship found, with the article it came from.
        """
        from collections import Counter
        from itertools import combinations

        import networkx as nx
        import pandas as pd

        labels = set(labels or settings.GRAPH_ENTITY_LABELS)
        texts = [str(t) for t in texts]
        article_ids = list(article_ids) if article_ids is not None else list(range(len(texts)))
        sources = list(sources) if sources is not None else [None] * len(texts)

        graph = nx.Graph()
        all_relations = []
        mentioned_in, label_votes = {}, {}   # entity -> set of article ids / type votes

        docs = self.nlp.pipe(texts, batch_size=batch_size)
        for art_id, source, doc in zip(article_ids, sources, docs):
            site = self._site_key(source)
            counts = Counter()
            for ent in doc.ents:
                if ent.label_ in labels:
                    name = self.canonical_name(ent.text)
                    if len(name) > 1 and not self._is_own_site(name, site):
                        counts[name] += 1
                        label_votes.setdefault(name, Counter())[ent.label_] += 1
            for name in counts:
                mentioned_in.setdefault(name, set()).add(art_id)
            top = [name for name, _ in counts.most_common(max_entities_per_article)]
            for a, b in combinations(sorted(top), 2):
                if graph.has_edge(a, b):
                    graph[a][b]["weight"] += 1
                    graph[a][b]["article_ids"].append(art_id)
                else:
                    graph.add_edge(a, b, weight=1, relations=[], article_ids=[art_id])
            for rel in self._relations_from_doc(doc, labels):
                if self._is_own_site(rel["source"], site) or self._is_own_site(rel["target"], site):
                    continue
                rel["article_id"] = art_id
                all_relations.append(rel)
                a, b = rel["source"], rel["target"]
                if not graph.has_edge(a, b):
                    graph.add_edge(a, b, weight=0, relations=[], article_ids=[])
                if rel["relation"] not in graph[a][b]["relations"]:
                    graph[a][b]["relations"].append(rel["relation"])

        for name in graph.nodes:
            votes = label_votes.get(name)
            graph.nodes[name]["label"] = votes.most_common(1)[0][0] if votes else "UNKNOWN"
            graph.nodes[name]["_article_set"] = set(mentioned_in.get(name, set()))

        # "Trump" and "Donald Trump" are the same person: merge a one-word person name
        # into the only full name that ends with it
        renames = self._short_name_merges(graph)
        for short, full in renames.items():
            self._merge_nodes(graph, short, full)
        all_relations = [{**r, "source": renames.get(r["source"], r["source"]),
                          "target": renames.get(r["target"], r["target"])}
                         for r in all_relations]
        all_relations = [r for r in all_relations if r["source"] != r["target"]]
        for name, data in graph.nodes(data=True):
            data["articles"] = len(data.pop("_article_set"))

        # drop rarely-mentioned entities unless they take part in a relationship
        rare = [n for n, d in graph.nodes(data=True) if d["articles"] < min_mentions
                and not any(graph[n][m]["relations"] for m in graph.neighbors(n))]
        graph.remove_nodes_from(rare)
        graph.remove_nodes_from([n for n in list(graph.nodes) if graph.degree(n) == 0])

        self.relationships = pd.DataFrame(all_relations)
        logger.info("Knowledge graph: %d entities, %d connections, %d relationships from %d articles",
                    graph.number_of_nodes(), graph.number_of_edges(), len(all_relations), len(texts))
        return graph

    @staticmethod
    def _short_name_merges(graph) -> dict:
        """{"Trump": "Donald Trump", ...}: one-word names that match the last word of a
        longer PERSON name. If several people share the surname ("Trump": Donald,
        Ivanka, Eric), merge into the most-mentioned one only if it is mentioned at
        least settings.GRAPH_SURNAME_DOMINANCE times as often as the next; otherwise
        (e.g. two equally common Johnsons) leave it alone.

        The one-word name may be labelled PERSON or ORG, because the small spaCy
        model often tags a surname on its own as an organization ("Trump" -> ORG).
        Places are never merged ("Washington" stays separate from "George Washington").
        """
        full_names = [n for n, d in graph.nodes(data=True)
                      if d.get("label") == "PERSON" and len(n.split()) > 1]
        candidates = [n for n, d in graph.nodes(data=True)
                      if d.get("label") in ("PERSON", "ORG") and len(n.split()) == 1]
        merges = {}
        for short in candidates:
            matches = [f for f in full_names if f.split()[-1].lower() == short.lower()]
            if len(matches) == 1:
                merges[short] = matches[0]
            elif len(matches) > 1:
                ranked = sorted(matches, key=lambda f: len(graph.nodes[f]["_article_set"]),
                                reverse=True)
                top, second = (len(graph.nodes[f]["_article_set"]) for f in ranked[:2])
                if top >= settings.GRAPH_SURNAME_DOMINANCE * max(second, 1):
                    merges[short] = ranked[0]
        return merges

    @staticmethod
    def _merge_nodes(graph, old: str, new: str):
        """Move every edge of ``old`` onto ``new`` (adding weights and relations), then drop ``old``."""
        for nbr in list(graph.neighbors(old)):
            if nbr == new:
                continue
            data = graph[old][nbr]
            if graph.has_edge(new, nbr):
                edge = graph[new][nbr]
                edge["article_ids"] = sorted(set(edge["article_ids"]) | set(data["article_ids"]),
                                             key=str)
                edge["weight"] = len(edge["article_ids"])   # distinct articles, not a sum
                edge["relations"] += [r for r in data["relations"] if r not in edge["relations"]]
            else:
                graph.add_edge(new, nbr, **{k: (list(v) if isinstance(v, list) else v)
                                            for k, v in data.items()})
        graph.nodes[new]["_article_set"] |= graph.nodes[old]["_article_set"]
        graph.remove_node(old)

    @staticmethod
    def _resolve_name(graph, name: str) -> str:
        """Find a node by name, ignoring case; fall back to the most-mentioned node
        containing the name ("Trump" -> "Donald Trump")."""
        lookup = {n.lower(): n for n in graph.nodes}
        if name.lower() in lookup:
            return lookup[name.lower()]
        partial = [n for n in graph.nodes if name.lower() in n.lower()]
        if partial:
            return max(partial, key=lambda n: graph.nodes[n].get("articles", 0))
        import difflib
        close = difflib.get_close_matches(name, list(graph.nodes), n=5, cutoff=0.6)
        raise ValueError(f"'{name}' is not in the graph." +
                         (f" Did you mean: {', '.join(close)}?" if close else ""))

    def find_entity_connections(self, graph, entity1: str, entity2: str):
        """How are two entities connected? The shortest chain of links between them.

        Names are matched ignoring case, and a partial name picks the best match
        ("Trump" finds "Donald Trump"). Each step says how many articles mention
        both, and any relationship found between them.

        Returns:
            dict with source, target, hops and steps (list of {from, to,
            articles_together, relations}), or None if they are not connected.

        Raises:
            ValueError: if a name is not in the graph (with close suggestions).
        """
        import networkx as nx

        a, b = self._resolve_name(graph, entity1), self._resolve_name(graph, entity2)
        try:
            path = nx.shortest_path(graph, a, b)
        except nx.NetworkXNoPath:
            logger.info("No connection between %s and %s", a, b)
            return None
        steps = [{"from": x, "to": y,
                  "articles_together": graph[x][y]["weight"],
                  "relations": list(graph[x][y]["relations"])}
                 for x, y in zip(path, path[1:])]
        return {"source": a, "target": b, "hops": len(path) - 1, "path": path, "steps": steps}

    @staticmethod
    def top_entities(graph, n: int = 15, label: str = None):
        """The best-connected entities: number of articles and of distinct neighbours."""
        import pandas as pd

        rows = [{"entity": node, "type": d.get("label"), "articles": d.get("articles", 0),
                 "connections": graph.degree(node)}
                for node, d in graph.nodes(data=True) if label is None or d.get("label") == label]
        return pd.DataFrame(rows).sort_values(["articles", "connections"], ascending=False) \
                                 .head(n).reset_index(drop=True)
