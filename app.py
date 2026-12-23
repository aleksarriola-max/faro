"""Entry point for Vercel. Only the public demo runs there: it has no keys, so it reads and sends no real mail."""
from faro.web import app  # noqa: F401
