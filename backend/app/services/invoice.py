from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.db.database import fetch_all
from app.fixtures.mock_data import MOCK_INVOICES


def duplicate_check(tenant_id: str, invoice: dict[str, Any]) -> dict:
    rows = fetch_all(
        'SELECT id,invoice_code,file_hash,amount,created_at FROM invoices WHERE tenant_id=? AND (invoice_code=? OR (file_hash IS NOT NULL AND file_hash=?))',
        (tenant_id, invoice['invoice_code'], invoice.get('file_hash')),
    )
    return {
        'duplicate': bool(rows),
        'matches': rows,
        'reason': 'invoice_code_or_file_hash_exists' if rows else None,
    }


def extract_mock(case_key: str) -> dict:
    if case_key not in MOCK_INVOICES:
        raise KeyError(f'unknown mock invoice case: {case_key}')
    return dict(MOCK_INVOICES[case_key])


def extract_real_invoice(file_path: str) -> dict:
    if not settings.deepseek_api_key:
        raise RuntimeError('DEEPSEEK_API_KEY is required when MOCK_MODE=false')
    path = Path(file_path)
    mime = 'image/png' if path.suffix.lower() == '.png' else 'image/jpeg'
    encoded = base64.b64encode(path.read_bytes()).decode('ascii')
    from openai import OpenAI
    client = OpenAI(api_key=settings.deepseek_api_key, base_url=settings.deepseek_base_url)
    schema_hint = {
        'invoice_code': 'string', 'invoice_type': 'hotel|transport|entertainment|training|other',
        'seller_name': 'string', 'buyer_name': 'string', 'amount': 'number', 'tax_amount': 'number|null',
        'invoice_date': 'YYYY-MM-DD', 'city': 'string|null'
    }
    response = client.chat.completions.create(
        model=settings.deepseek_vision_model,
        messages=[
            {'role': 'system', 'content': '你是企业财务票据结构化助手。只返回JSON，不要解释。'},
            {'role': 'user', 'content': [
                {'type': 'text', 'text': f'请从票据图片中提取字段，JSON结构：{json.dumps(schema_hint, ensure_ascii=False)}'},
                {'type': 'image_url', 'image_url': {'url': f'data:{mime};base64,{encoded}'}},
            ]},
        ],
        response_format={'type': 'json_object'},
        temperature=0,
    )
    content = response.choices[0].message.content or '{}'
    data = json.loads(content)
    data['file_hash'] = hashlib.sha256(path.read_bytes()).hexdigest()
    data['source_file'] = path.name
    return data
