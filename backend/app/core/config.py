from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv() -> None:
    candidates = [Path('.env'), Path(__file__).resolve().parents[3] / '.env']
    for path in candidates:
        if not path.exists():
            continue
        for raw in path.read_text(encoding='utf-8').splitlines():
            line = raw.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.lower() in {'1', 'true', 'yes', 'on'}


@dataclass(frozen=True)
class Settings:
    mock_mode: bool = _bool('MOCK_MODE', True)
    deepseek_api_key: str = os.getenv('DEEPSEEK_API_KEY', '')
    deepseek_base_url: str = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')
    deepseek_model: str = os.getenv('DEEPSEEK_MODEL', 'deepseek-v4-flash')
    deepseek_vision_model: str = os.getenv('DEEPSEEK_VISION_MODEL', 'deepseek-v4-flash-vision-exp')
    database_path: str = os.getenv('DATABASE_PATH', './data/finance_agent.db')
    upload_dir: str = os.getenv('UPLOAD_DIR', './data/uploads')
    api_host: str = os.getenv('API_HOST', '0.0.0.0')
    api_port: int = int(os.getenv('API_PORT', '8000'))
    cors_origins: tuple[str, ...] = tuple(
        item.strip() for item in os.getenv(
            'CORS_ORIGINS', 'http://localhost:5173,http://localhost:3000'
        ).split(',') if item.strip()
    )


settings = Settings()
