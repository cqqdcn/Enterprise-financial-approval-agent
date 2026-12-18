from __future__ import annotations

import math
import re
from collections import Counter
from hashlib import sha256

from app.db.database import fetch_all, loads


def _tokens(text: str) -> list[str]:
    zh = re.findall(r'[\u4e00-\u9fff]', text)
    en = re.findall(r'[A-Za-z0-9_.-]+', text.lower())
    bigrams = [text[i:i+2] for i in range(max(0, len(text)-1)) if re.search(r'[\u4e00-\u9fff]', text[i:i+2])]
    return zh + en + bigrams


def _hash_vector(text: str, dims: int = 128) -> list[float]:
    vec = [0.0] * dims
    for token in _tokens(text):
        digest = sha256(token.encode('utf-8')).digest()
        idx = int.from_bytes(digest[:4], 'big') % dims
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v*v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _cosine(a: list[float], b: list[float]) -> float:
    return sum(x*y for x, y in zip(a, b))


def _lexical_score(query: str, text: str) -> float:
    q = Counter(_tokens(query))
    d = Counter(_tokens(text))
    return sum(min(count, d[token]) for token, count in q.items()) / max(1, sum(q.values()))


def search_policy(query: str, tenant_id: str, expense_type: str, top_k: int = 3) -> list[dict]:
    rows = fetch_all(
        'SELECT * FROM policies WHERE tenant_id=? AND status=? AND expense_type=? ORDER BY effective_from DESC',
        (tenant_id, 'active', expense_type),
    )
    qv = _hash_vector(query)
    scored = []
    for row in rows:
        text = f"{row['title']} {row['content']}"
        semantic = _cosine(qv, _hash_vector(text))
        lexical = _lexical_score(query, text)
        score = 0.6 * lexical + 0.4 * semantic
        row['metadata'] = loads(row.pop('metadata_json', '{}'), {})
        row['score'] = round(score, 4)
        scored.append(row)
    return sorted(scored, key=lambda x: x['score'], reverse=True)[:top_k]
