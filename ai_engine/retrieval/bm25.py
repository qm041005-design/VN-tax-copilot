import re
from heapq import nlargest
from unicodedata import combining, normalize
from collections import defaultdict

from rank_bm25 import BM25Okapi

TOKEN_PATTERN = re.compile(r"\w+(?:[./-]\w+)*")
IDENTIFIER_PATTERN = re.compile(
    r"(?<!\w)\d+\s*/\s*(?:\d{4}\s*/\s*[^\W\d_]+(?:\s*\d+)?(?:\s*-\s*[^\W_]+)*"
    r"|[^\W\d_]+(?:\s*-\s*[^\W_]+)+)(?!\w)", re.IGNORECASE,
)
ANCHOR_PATTERNS = {
    "article_number": re.compile(r"\b(?:điều|dieu)\s+(\d+[a-zđ]?)\b", re.IGNORECASE),
    "clause_number": re.compile(r"\b(?:khoản|khoan)\s+(\d+[a-zđ]?)\b", re.IGNORECASE),
    "point_letter": re.compile(
        r"\b(?:điểm|diem)\s+([a-zđ]\b(?:\s*(?:,|và|với|hoặc|va|voi|hoac)\s*"
        r"(?:(?:điểm|diem)\s+)?[a-zđ]\b)*)", re.IGNORECASE,
    ),
}
BROAD_PROVISION_QUERY = re.compile(
    r"\b(?:nhung dieu kien|cac dieu kien|dieu kien nao|hai khoan|cac khoan|nhung nhom|cac nhom|liet ke)\b"
)
_LEGAL_POINT_TERM = (
    r"(?<!thoi )(?<!dac )(?<!quan )(?<!dia )(?<!trong )(?<!uu )(?<!nhuoc )(?<!khuyet )diem"
)
MULTI_PROVISION_QUERY = re.compile(
    rf"\b(?:khoan|{_LEGAL_POINT_TERM})\b[^.?!]{{0,160}}\b(?:va|dong thoi|cung nhu)\b"
    rf"[^.?!]{{0,160}}\b(?:khoan|{_LEGAL_POINT_TERM})\b"
)
POINT_ORDER = {"": 0, "a": 1, "b": 2, "c": 3, "d": 4, "đ": 5, "e": 6, "f": 7,
               "g": 8, "h": 9, "i": 10, "k": 11, "l": 12, "m": 13, "n": 14,
               "o": 15, "p": 16, "q": 17}


def tokenize(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(normalize("NFC", text).casefold())


def canonical_identifier(identifier: str) -> str:
    # Only document identifiers: Vietnamese content and Điểm đ keep their accents.
    text = normalize("NFD", identifier.casefold().replace("đ", "d"))
    return "".join(char for char in text if not char.isspace() and not combining(char))


def plain_text(text: str) -> str:
    text = normalize("NFD", text.casefold().replace("đ", "d"))
    return "".join(char for char in text if not combining(char))


def recommend_limit(query: str) -> int:
    """Use a wider context only when the question asks for several provisions."""
    _, anchors = query_references(query)
    if anchors.get("clause_number") or anchors.get("point_letter"):
        return 5
    normalized = plain_text(query)
    return 10 if (BROAD_PROVISION_QUERY.search(normalized)
                  or MULTI_PROVISION_QUERY.search(normalized)) else 5



def query_references(query: str) -> tuple[set[str], dict[str, set[str]]]:
    query = normalize("NFC", query)
    identifiers = {canonical_identifier(match.group()) for match in IDENTIFIER_PATTERN.finditer(query)}
    anchors = {}
    # A query citing multiple instruments does not bind one article to all of them.
    if len(identifiers) <= 1:
        for field, pattern in ANCHOR_PATTERNS.items():
            values = {value.casefold() for value in pattern.findall(query)}
            if len(values) > 1:
                break
            if len(values) == 1:
                if field == "point_letter":
                    values = set(re.findall(r"\b[a-zđ]\b", values.pop()))
                anchors[field] = values
    if not identifiers and "article_number" not in anchors:
        anchors.clear()
    return identifiers, anchors


def matching_anchor_depth(reference: dict[str, str], anchors: dict[str, set[str]]) -> int:
    depth = 0
    for field, values in anchors.items():
        if reference[field] not in values:
            break
        depth += 1
    return depth


class BM25Retriever:
    def __init__(self, passages: list[dict], *, use_legal_references: bool = True):
        self.passages = [passage.copy() for passage in passages]
        self.use_legal_references = use_legal_references
        self.references = []
        self.tokenized_passages = []
        for passage in self.passages:
            identifier = passage.get("legal_identifier") or ""
            title = passage.get("article_title") or ""
            self.tokenized_passages.append(tokenize(f"{identifier} {title} {passage['text']}"))
            if use_legal_references:
                reference = {
                    field: normalize("NFC", str(passage.get(field) or "")).strip().casefold()
                    for field in ANCHOR_PATTERNS
                }
                reference["legal_identifier"] = canonical_identifier(identifier)
                try:
                    reference["hierarchy_level"] = int(passage.get("hierarchy_level") or 999)
                except (TypeError, ValueError):
                    reference["hierarchy_level"] = 999
                self.references.append(reference)

        self.index = (
            BM25Okapi(self.tokenized_passages) if any(self.tokenized_passages) else None
        )
        self.phrase_index = None
        if use_legal_references and any(len(tokens) > 1 for tokens in self.tokenized_passages):
            pairs = [list(zip(tokens, tokens[1:])) for tokens in self.tokenized_passages]
            self.phrase_index = BM25Okapi(pairs)

    def search(self, query: str, limit: int = 10) -> list[dict]:
        query_tokens = tokenize(query)
        if self.index is None or not query_tokens or limit <= 0:
            return []

        query_terms = set(query_tokens)
        identifiers, anchors = query_references(query) if self.use_legal_references else (set(), {})
        has_references = bool(identifiers or anchors)
        matched_identifiers = (
            {ref["legal_identifier"] for ref in self.references} & identifiers
            if has_references and identifiers else set()
        )
        allow_anchor_without_doc = not identifiers or not matched_identifiers
        scores = self.index.get_scores(query_tokens)
        ranking_scores = scores
        if self.phrase_index is not None and len(query_tokens) > 1:
            phrase_scores = self.phrase_index.get_scores(zip(query_tokens, query_tokens[1:]))
            # Give each field equal weight despite the different IDF ranges
            # for words and adjacent pairs, including in small filtered corpora.
            phrase_scale = abs(phrase_scores).max()
            if phrase_scale:
                word_scale = abs(scores).max() or 1.0
                ranking_scores = scores / word_scale + phrase_scores / phrase_scale
        hits = []
        for index, tokens in enumerate(self.tokenized_passages):
            document_match = False
            anchor_depth = 0
            if has_references:
                reference = self.references[index]
                document_match = reference["legal_identifier"] in identifiers
                if anchors and (document_match or allow_anchor_without_doc):
                    anchor_depth = matching_anchor_depth(reference, anchors)
            full_anchor_match = bool(anchors) and anchor_depth == len(anchors)
            if document_match or full_anchor_match or query_terms.intersection(tokens):
                hits.append(((document_match, anchor_depth, float(ranking_scores[index])), index))

        # Broad legal questions often need several clauses from one provision.
        # Expand the strongest authoritative article and interleave its clauses,
        # so a long first clause cannot hide later conditions and exceptions.
        if self._needs_provision_coverage(query):
            expanded = self._provision_coverage_hits(hits, scores, limit, query)
            if expanded:
                return expanded

        # Keep the original word-level score for API consumers and stable registry ties.
        top_hits = nlargest(limit, hits, key=lambda item: item[0])
        return [{**self.passages[index], "score": float(scores[index])} for _, index in top_hits]

    def _needs_provision_coverage(self, query: str) -> bool:
        if not self.use_legal_references:
            return False
        _, anchors = query_references(query)
        if anchors.get("clause_number") or anchors.get("point_letter"):
            return False
        normalized = plain_text(query)
        return bool(BROAD_PROVISION_QUERY.search(normalized)
                    or MULTI_PROVISION_QUERY.search(normalized))

    def _provision_coverage_hits(self, hits, scores, limit: int, query: str) -> list[dict]:
        if not hits:
            return []

        # Use a fixed window so the ordering is the same for limit=10 and for
        # diagnostic runs that request the full candidate list.
        window_size = min(50, len(hits))
        ranked_window = nlargest(window_size, hits, key=lambda item: item[0])
        identifiers, anchors = query_references(query)
        group_ranks = defaultdict(list)
        for rank, (_, index) in enumerate(ranked_window, start=1):
            reference = self.references[index]
            article = reference["article_number"]
            if identifiers and reference["legal_identifier"] not in identifiers:
                continue
            if anchors.get("article_number") and article not in anchors["article_number"]:
                continue
            if article:
                group_ranks[(reference["legal_identifier"], article)].append(rank)
        if not group_ranks:
            return []

        # Prefer a higher-authority source when it also appears in the strong
        # lexical candidate window; then select the article with the most support.
        ranked_groups = []
        for group, ranks in group_ranks.items():
            document_id, _ = group
            levels = [
                ref["hierarchy_level"]
                for ref in self.references
                if ref["legal_identifier"] == document_id
            ]
            authority = min(levels, default=999)
            ranked_groups.append((group, ranks, authority))
        authoritative = [
            item for item in ranked_groups
            if item[2] < 999 and min(item[1]) <= min(window_size, 20)
        ]
        if authoritative:
            best_authority = min(item[2] for item in authoritative)
            ranked_groups = [item for item in authoritative if item[2] == best_authority]
        else:
            ranked_groups = [
                item for item in ranked_groups
                if min(item[1]) <= min(window_size, 20)
            ]
        if not ranked_groups:
            return []
        selected_group, _, _ = max(
            ranked_groups,
            key=lambda item: (sum(1.0 / (rank ** 1.5) for rank in item[1]), -min(item[1])),
        )

        document_id, article = selected_group
        article_indices = [
            index for index, reference in enumerate(self.references)
            if reference["legal_identifier"] == document_id
            and reference["article_number"] == article
        ]
        if len(article_indices) < 2:
            return []

        clauses = defaultdict(list)
        for index in article_indices:
            clauses[self.references[index]["clause_number"]].append(index)

        condition_query = bool(re.search(r"\bdieu kien\b", plain_text(query)))
        article_index_set = set(article_indices)
        top_hits = nlargest(limit, hits, key=lambda item: item[0])
        covered_clauses = {
            self.references[idx]["clause_number"]
            for _, idx in top_hits
            if idx in article_index_set
        }
        if len(covered_clauses) >= min(len(clauses), limit):
            return []
        if (
            not condition_query
            and len(top_hits) >= 2
            and top_hits[0][1] in article_index_set
            and top_hits[1][1] in article_index_set
            and self.references[top_hits[0][1]]["clause_number"]
            != self.references[top_hits[1][1]]["clause_number"]
        ):
            return []

        hit_ranks = {index: rank for rank, (_, index) in enumerate(
            nlargest(len(hits), hits, key=lambda item: item[0]), start=1
        )}

        def clause_order(value):
            match = re.match(r"\s*(\d+)", value)
            return (int(match.group(1)) if match else 999, value)

        primary_condition_clause = None
        if condition_query:
            matching_clauses = [
                clause for clause, indices in clauses.items()
                if re.search(r"\bdieu kien\b", plain_text(" ".join(
                    self.passages[index].get("text", "") for index in indices
                )))
            ]
            if matching_clauses:
                primary_condition_clause = min(
                    matching_clauses,
                    key=lambda clause: min(hit_ranks.get(index, len(hits))
                                           for index in clauses[clause]),
                )

        for indices in clauses.values():
            if condition_query:
                indices.sort(key=lambda index: (
                    POINT_ORDER.get(self.references[index]["point_letter"], 99),
                    hit_ranks.get(index, len(hits) + index),
                    index,
                ))
            else:
                indices.sort(key=lambda index: (
                    hit_ranks.get(index, len(hits) + index),
                    POINT_ORDER.get(self.references[index]["point_letter"], 99),
                    index,
                ))

        ordered = []
        clause_ordering = sorted(clauses, key=clause_order)
        if primary_condition_clause is not None:
            clause_ordering.remove(primary_condition_clause)
            clause_ordering.insert(0, primary_condition_clause)
        for depth in range(max((len(clauses[clause]) for clause in clause_ordering), default=0)):
            for clause in clause_ordering:
                if depth < len(clauses[clause]):
                    ordered.append(clauses[clause][depth])
        selected = ordered[:limit]

        # Preserve other high-scoring sources after the provision's coverage set.
        if len(selected) < limit:
            selected_set = set(selected)
            for _, index in nlargest(len(hits), hits, key=lambda item: item[0]):
                if index not in selected_set:
                    selected.append(index)
                    selected_set.add(index)
                    if len(selected) >= limit:
                        break
        return [{**self.passages[index], "score": float(scores[index])} for index in selected]
