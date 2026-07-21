"""
Convenience launcher: `python run.py`
Equivalent to: uvicorn app.main:app --reload --port 8000
"""
import uvicorn

from app.core.config import settings

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.APP_PORT, reload=True)
