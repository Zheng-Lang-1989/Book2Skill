import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings  # noqa: E402

print("LLM_PROVIDER=", settings.llm_provider)
print("LLM_BASE_URL=", settings.llm_base_url)
print("LLM_MODEL=", settings.llm_model)
print("LLM_API_KEY_SET=", bool((settings.llm_api_key or "").strip()))

