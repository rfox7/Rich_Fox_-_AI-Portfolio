"""
Semantic embeddings and search - NEW for the final project.

Course module: 10. Guidance notebook class: SemanticSearchEngine.
Requirement: "Semantic Search: Find similar articles using embeddings"
and "Query Expansion: Improve search with related terms".

Every article becomes a 384-number vector (sentence-transformers/all-MiniLM-L6-v2).
Articles about the same thing get vectors that point the same way, so search is a
dot product between the query's vector and every article's vector. Vectors are
normalized, so the dot product is the cosine similarity (1 = same meaning).
"""

import hashlib
import re

import numpy as np
import pandas as pd

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

_WORD = re.compile(r"[a-z]{3,}")
_SNIPPET_WORDS = 25


class _LazyStemmer:
    def __init__(self):
        self._stemmer = None

    def stem(self, word):
        if self._stemmer is None:
            from nltk.stem import PorterStemmer
            self._stemmer = PorterStemmer()
        return self._stemmer.stem(word)


_STEMMER = _LazyStemmer()


def _fingerprint(model_name: str, texts) -> str:
    h = hashlib.md5(model_name.encode())
    for t in texts:
        h.update(str(t).encode("utf-8", "ignore"))
        h.update(b"\x00")
    return h.hexdigest()


class SemanticSearchEngine:
    """Finds articles by meaning, not just matching keywords.

    Example:
        >>> search = SemanticSearchEngine()
        >>> search.encode_documents(df["content"], documents=df, cache_name="bbc")
        >>> search.semantic_search("climate policy", top_k=5)
        >>> search.expand_query("economy")   # 'economy inflation growth gdp ...'
    """

    def __init__(self, model_name: str = settings.EMBEDDING_MODEL, model=None, device: str = None):
        self.device = device           # "cpu" / "cuda"; None = GPU if there is one
        self.model_name = model_name
        self.model = model             # sentence_transformers.SentenceTransformer (loaded on first use)
        self.doc_embeddings = None     # numpy array (n_docs x dim), rows have length 1
        self.documents = None          # DataFrame the embeddings belong to (same row order)
        self.texts = None              # the encoded texts
        self.vocab = None              # corpus words used for query expansion
        self.vocab_embeddings = None
        self.last_expansion = {}       # which words expand_query added, by method
        self._tfidf = None             # for keyword_search (the comparison baseline)
        self._tfidf_matrix = None

    # ------------------------------------------------------------------
    # Encoding
    # ------------------------------------------------------------------
    def _load_model(self):
        if self.model is None:
            from sentence_transformers import SentenceTransformer
            logger.info("Loading %s...", self.model_name)
            self.model = SentenceTransformer(self.model_name, device=self.device)
        return self.model

    def _encode(self, texts, batch_size: int = settings.EMBEDDING_BATCH_SIZE,
                show_progress_bar: bool = False) -> np.ndarray:
        emb = self._load_model().encode(list(texts), batch_size=batch_size,
                                        normalize_embeddings=True, convert_to_numpy=True,
                                        show_progress_bar=show_progress_bar)
        return np.asarray(emb, dtype=np.float32)

    def _cached_encode(self, texts, cache_name, show_progress_bar=False) -> np.ndarray:
        """Encode, or load from data/processed/embeddings_<cache_name>.npz if the
        same model already encoded the exact same texts."""
        if not cache_name:
            return self._encode(texts, show_progress_bar=show_progress_bar)
        path = settings.PROCESSED_DATA_DIR / f"embeddings_{cache_name}.npz"
        key = _fingerprint(self.model_name, texts)
        if path.exists():
            saved = np.load(path, allow_pickle=False)
            if str(saved["fingerprint"]) == key:
                logger.info("Loaded %d saved embeddings from %s", len(saved["embeddings"]), path)
                return saved["embeddings"]
            logger.info("%s was made from different texts or a different model - re-encoding", path)
        emb = self._encode(texts, show_progress_bar=show_progress_bar)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, embeddings=emb, fingerprint=np.array(key))
        logger.info("Saved %d embeddings to %s", len(emb), path)
        return emb

    def encode_documents(self, texts, documents=None, cache_name: str = None,
                         show_progress_bar: bool = True) -> np.ndarray:
        """Turn every article into a vector and keep them for searching.

        Args:
            texts: the article texts (list or Series).
            documents: optional DataFrame in the same order (titles, categories...) so
                results can show more than the text.
            cache_name: save the vectors to data/processed/embeddings_<name>.npz and
                reuse them next time (they're re-made automatically if the texts change).

        Returns:
            the (n_articles x 384) array.
        """
        self.texts = [str(t) if t is not None else "" for t in texts]
        if documents is None:
            documents = pd.DataFrame({"content": self.texts})
        self.documents = documents.reset_index(drop=True)
        if len(self.documents) != len(self.texts):
            raise ValueError("documents must have one row per text")
        self.doc_embeddings = self._cached_encode(self.texts, cache_name, show_progress_bar)
        self.vocab = self.vocab_embeddings = None
        self._tfidf = self._tfidf_matrix = None
        self._cache_name = cache_name
        return self.doc_embeddings

    def _require_index(self):
        if self.doc_embeddings is None:
            raise RuntimeError("Call encode_documents() first.")

    # ------------------------------------------------------------------
    # Results
    # ------------------------------------------------------------------
    def _result(self, rank: int, idx: int, score: float) -> dict:
        row = self.documents.iloc[idx]
        out = {"rank": rank, "index": int(idx), "score": round(float(score), 4)}
        for col in ("title", "category", "source", "date", "language"):
            if col in row.index and pd.notna(row[col]):
                out[col] = row[col]
        words = self.texts[idx].split()
        out["snippet"] = " ".join(words[:_SNIPPET_WORDS]) + ("..." if len(words) > _SNIPPET_WORDS else "")
        return out

    def _top_results(self, scores: np.ndarray, top_k: int, exclude=(),
                     skip_duplicates: bool = True) -> list:
        """Best-scoring rows, skipping excluded rows and near-copies of better results."""
        chosen = []
        for idx in np.argsort(-scores):
            if idx in exclude:
                continue
            if skip_duplicates and any(
                    float(self.doc_embeddings[idx] @ self.doc_embeddings[j]) > settings.DUPLICATE_SIMILARITY
                    for j in chosen):
                continue
            chosen.append(int(idx))
            if len(chosen) == top_k:
                break
        return [self._result(r + 1, i, scores[i]) for r, i in enumerate(chosen)]

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------
    def semantic_search(self, query: str, top_k: int = settings.MAX_SEARCH_RESULTS,
                        expand: bool = False, skip_duplicates: bool = True) -> list:
        """Articles closest in meaning to the query.

        Args:
            expand: add related words first (see expand_query). The query's own
                vector counts ORIGINAL_QUERY_WEIGHT times as much as the added words'.
            skip_duplicates: leave out near-identical copies of a higher result
                (BBC has some duplicate articles).

        Returns:
            list of dicts: rank, index (row position), score (cosine, -1..1),
            title/category/... when available, and a snippet.
        """
        self._require_index()
        q = self._encode([query])[0]
        if expand:
            added = self._added_terms(query)
            if added:
                q = settings.ORIGINAL_QUERY_WEIGHT * q + self._encode([" ".join(added)])[0]
                q = q / np.linalg.norm(q)
        return self._top_results(self.doc_embeddings @ q, top_k, skip_duplicates=skip_duplicates)

    def find_similar_articles(self, article_index: int, top_k: int = 5) -> list:
        """Articles most similar to an existing one (by row position).

        Leaves out the article itself and any exact/near copies of it.
        """
        self._require_index()
        if not 0 <= article_index < len(self.doc_embeddings):
            raise IndexError(f"article_index must be 0..{len(self.doc_embeddings) - 1}")
        scores = self.doc_embeddings @ self.doc_embeddings[article_index]
        copies = set(np.where(scores > settings.DUPLICATE_SIMILARITY)[0]) | {article_index}
        return self._top_results(scores, top_k, exclude=copies)

    def keyword_search(self, query: str, top_k: int = settings.MAX_SEARCH_RESULTS,
                       expand: bool = False) -> list:
        """Plain TF-IDF keyword search - the old way, used to show what embeddings and
        query expansion add. Only finds articles that contain the query's words.

        Args:
            expand: also search for related words (see expand_query); the query's own
                words count ORIGINAL_QUERY_WEIGHT times as much as the added ones.
        """
        self._require_index()
        if self._tfidf is None:
            from sklearn.feature_extraction.text import TfidfVectorizer
            self._tfidf = TfidfVectorizer(stop_words="english", sublinear_tf=True)
            self._tfidf_matrix = self._tfidf.fit_transform(self.texts)
        q = self._tfidf.transform([query]) * settings.ORIGINAL_QUERY_WEIGHT
        if expand:
            added = self._added_terms(query)
            if added:
                q = q + self._tfidf.transform([" ".join(added)])
        scores = (self._tfidf_matrix @ q.T).toarray().ravel()
        results = self._top_results(scores, top_k)
        return [r for r in results if r["score"] > 0]

    # ------------------------------------------------------------------
    # Query expansion
    # ------------------------------------------------------------------
    def _build_vocab(self):
        """The corpus's most common content words, encoded once for nearest-word lookups."""
        if self.vocab is not None:
            return
        from sklearn.feature_extraction.text import CountVectorizer

        cv = CountVectorizer(stop_words="english", token_pattern=r"(?u)\b[a-zA-Z]{3,}\b",
                             lowercase=True, max_features=settings.QUERY_EXPANSION_VOCAB_SIZE,
                             min_df=3 if len(self.texts) >= 200 else 1)  # skip rare words/typos
        cv.fit(self.texts)
        self.vocab = np.array(sorted(cv.vocabulary_))
        name = getattr(self, "_cache_name", None)
        self.vocab_embeddings = self._cached_encode(list(self.vocab),
                                                    f"{name}_vocab" if name else None)

    @staticmethod
    def _same_root(word: str, others) -> bool:
        """True for spelling variants: economy / economic / economies / economists."""
        stem = _STEMMER.stem(word)
        for other in others:
            o_stem = _STEMMER.stem(other)
            n = min(len(word), len(other), 5)
            if stem == o_stem or (n >= 4 and word[:n] == other[:n]):
                return True
        return False

    def _embedding_neighbours(self, term: str, n: int, avoid) -> list:
        self._build_vocab()
        scores = self.vocab_embeddings @ self._encode([term])[0]
        found = []
        for idx in np.argsort(-scores):
            word = str(self.vocab[idx])
            # skip variants of the query word AND of words already picked (movie/movies)
            if word not in found and not self._same_root(word, list(avoid) + found):
                found.append(word)
                if len(found) == n:
                    break
        return found

    def _wordnet_synonyms(self, term: str, n: int, avoid) -> list:
        try:
            from nltk.corpus import wordnet
            synsets = wordnet.synsets(term)
        except LookupError:
            import nltk
            nltk.download("wordnet", quiet=True)
            from nltk.corpus import wordnet
            synsets = wordnet.synsets(term)
        vocab = set(self.vocab) if self.vocab is not None else None
        found = []
        for syn in synsets:
            for lemma in syn.lemma_names():
                word = lemma.lower()
                if "_" in word or not word.isalpha() or word in found \
                        or self._same_root(word, list(avoid) + found):
                    continue
                if vocab is not None and word not in vocab:
                    continue  # a synonym the articles never use can't help the search
                found.append(word)
                if len(found) == n:
                    return found
        return found

    def expand_query(self, query: str, n_terms: int = 3,
                     method: str = settings.QUERY_EXPANSION_METHOD) -> str:
        """Add related words to a search query.

        Args:
            n_terms: words to add per query word from each method.
            method: "embedding" - the corpus words whose vectors are closest to the
                query word's vector ("economy" -> inflation, growth, gdp...);
                "wordnet" - dictionary synonyms that also appear in the articles
                (in testing these were often the wrong sense: "film" -> "shoot");
                "both". Default: settings.QUERY_EXPANSION_METHOD ("embedding").

        Returns:
            the query with the extra words on the end. The added words are in
            ``self.last_expansion``.
        """
        if method not in ("embedding", "wordnet", "both"):
            raise ValueError("method must be 'embedding', 'wordnet' or 'both'")
        from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

        terms = [w for w in _WORD.findall(query.lower()) if w not in ENGLISH_STOP_WORDS]
        added = {"embedding": [], "wordnet": []}
        for term in terms:
            avoid = terms + added["embedding"] + added["wordnet"]
            if method in ("embedding", "both") and self.doc_embeddings is not None:
                added["embedding"] += self._embedding_neighbours(term, n_terms, avoid)
            avoid = terms + added["embedding"] + added["wordnet"]
            if method in ("wordnet", "both"):
                added["wordnet"] += self._wordnet_synonyms(term, n_terms, avoid)
        self.last_expansion = added
        extra = [w for w in added["embedding"] + added["wordnet"]]
        return " ".join([query.strip()] + list(dict.fromkeys(extra)))

    def _added_terms(self, query: str) -> list:
        """Just the words expand_query would add."""
        self.expand_query(query)
        return list(dict.fromkeys(self.last_expansion["embedding"] + self.last_expansion["wordnet"]))

    def cluster_similar_content(self, n_clusters=8, n_words: int = 5, n_examples: int = 3) -> pd.DataFrame:
        """Group the encoded articles into clusters of similar stories (KMeans on the
        embeddings, which have length 1, so this groups by meaning).

        Args:
            n_clusters: how many groups, or a range/list of counts to try - then the
                count with the best silhouette score is used (``last_cluster_scores``
                holds every score).
            n_words: words that best describe each cluster (TF-IDF, cluster vs the rest).
            n_examples: titles of the articles closest to the cluster's center.

        Returns:
            one row per cluster, biggest first: cluster, articles, share, words,
            examples, and (when the documents have them) main_category with its share,
            avg_tone and date range. Each article's cluster is in ``cluster_labels``.
        """
        if self.doc_embeddings is None:
            raise RuntimeError("Call encode_documents() first")
        from sklearn.cluster import KMeans
        from sklearn.metrics import silhouette_score

        X = self.doc_embeddings
        counts = [n_clusters] if isinstance(n_clusters, int) else list(n_clusters)
        counts = [k for k in counts if 2 <= k < len(X)]
        if not counts:
            raise ValueError(f"Need between 2 and {len(X) - 1} clusters for {len(X)} articles")
        self.last_cluster_scores, best = {}, None
        for k in counts:
            km = KMeans(n_clusters=k, n_init=10, random_state=settings.RANDOM_STATE).fit(X)
            if len(counts) > 1:
                score = float(silhouette_score(X, km.labels_, metric="cosine",
                                               sample_size=min(len(X), 2000),
                                               random_state=settings.RANDOM_STATE))
                self.last_cluster_scores[k] = round(score, 4)
                if best is None or score > best[0]:
                    best = (score, km)
            else:
                best = (None, km)
        km = best[1]
        labels = km.labels_
        self.cluster_labels = labels

        from sklearn.feature_extraction.text import TfidfVectorizer
        tfidf = TfidfVectorizer(stop_words="english", max_df=0.5, min_df=2 if len(X) > 20 else 1,
                                token_pattern=r"(?u)\b[a-zA-Z]{3,}\b")
        M = tfidf.fit_transform(self.texts)
        vocab = np.array(tfidf.get_feature_names_out())
        docs = self.documents
        rows = []
        for c in range(km.n_clusters):
            members = np.where(labels == c)[0]
            if not len(members):
                continue
            inside = np.asarray(M[members].mean(axis=0)).ravel()
            outside = np.asarray(M[labels != c].mean(axis=0)).ravel() if (labels != c).any() else 0
            words = vocab[np.argsort(-(inside - outside))[:n_words]].tolist()
            center = km.cluster_centers_[c]
            closest = members[np.argsort(-(X[members] @ center))[:n_examples]]
            if docs is not None and "title" in docs.columns:
                examples = [str(docs.iloc[i]["title"]) for i in closest]
            else:
                examples = [" ".join(self.texts[i].split()[:12]) for i in closest]
            row = {"cluster": c, "articles": int(len(members)),
                   "share": round(len(members) / len(X), 3), "words": ", ".join(words),
                   "examples": examples}
            if docs is not None:
                part = docs.iloc[members]
                cat_col = next((col for col in ("category", "predicted_category")
                                if col in part.columns and part[col].notna().any()), None)
                if cat_col:
                    vc = part[cat_col].value_counts(normalize=True)
                    row["main_category"], row["category_share"] = vc.index[0], round(float(vc.iloc[0]), 3)
                if "compound" in part.columns:
                    row["avg_tone"] = round(float(part["compound"].mean()), 3)
                if "date" in part.columns:
                    d = pd.to_datetime(part["date"], errors="coerce", utc=True).dropna()
                    if len(d):
                        row["from"], row["to"] = f"{d.min():%Y-%m-%d}", f"{d.max():%Y-%m-%d}"
            rows.append(row)
        return pd.DataFrame(rows).sort_values("articles", ascending=False).reset_index(drop=True)
