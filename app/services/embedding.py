import logging
import os

logger = logging.getLogger(__name__)

_model = None


def get_embedding_model():
    global _model
    if _model is None:
        if (
            os.getenv("TESTING", "").lower() == "true"
            or os.getenv("OFFLINE_MODE", "").lower() == "true"
        ):
            _model = "pseudo"
            return _model

        try:
            from fastembed import TextEmbedding

            # Using bge-small-en-v1.5 (384-dimensional vectors, 100% free & fast)
            _model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
            logger.info("FastEmbed model initialized successfully.")
        except Exception as e:
            logger.warning(
                f"FastEmbed initialization failed: {e}. Falling back to pseudo-embeddings for testing."
            )
            _model = "pseudo"
    return _model


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Generates 384-dimensional vector embeddings for a list of strings."""
    model = get_embedding_model()
    if model == "pseudo" or model is None:
        # Fallback deterministic pseudo-embedding of 384 floats for offline tests
        return [[0.01 * (i % 10) for i in range(384)] for _ in texts]

    try:
        embeddings = list(model.embed(texts))
        return [e.tolist() for e in embeddings]
    except Exception as e:
        logger.warning(f"Embedding computation failed: {e}. Falling back to pseudo-embeddings.")
        return [[0.01 * (i % 10) for i in range(384)] for _ in texts]
