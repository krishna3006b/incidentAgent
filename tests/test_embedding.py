from app.services.embedding import generate_embeddings, get_embedding_model


def test_embedding_generation():
    """Verify vector embeddings generation returns correct vector dimensions."""
    texts = ["Error in payment checkout", "Database deadlock"]
    embeddings = generate_embeddings(texts)
    assert len(embeddings) == 2
    assert len(embeddings[0]) == 384
    assert len(embeddings[1]) == 384
    assert isinstance(embeddings[0][0], float)


def test_get_embedding_model():
    """Verify model initialization or fallback."""
    model = get_embedding_model()
    assert model is not None
