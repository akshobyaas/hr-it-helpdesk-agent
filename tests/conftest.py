import os

# Offline unit tests: no Gemini calls. Must be set before helpdesk.config is imported.
os.environ.setdefault("USE_LLM_GUARD", "false")
os.environ.setdefault("EMBEDDINGS_PROVIDER", "fake")
