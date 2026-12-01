from app.engines.base import SubmitEngine
from app.engines.google_indexing import GoogleIndexingEngine
from app.engines.indexnow import IndexNowEngine

ENGINES: dict[str, SubmitEngine] = {
    e.name: e for e in (GoogleIndexingEngine(), IndexNowEngine())
}


def get_engine(name: str) -> SubmitEngine:
    try:
        return ENGINES[name]
    except KeyError:
        raise ValueError(f"Unknown engine: {name}") from None
