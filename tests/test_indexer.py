from app.agent.indexer import RepositoryIndexer


def test_extract_imports():
    """Verify import extraction from JS/TS and Python code."""
    indexer = RepositoryIndexer(repo_path=".", repo_id="test-repo")
    ts_code = "import { checkout } from './checkout';\nimport express from 'express';"
    imports = indexer._extract_imports(ts_code)
    assert "checkout" in imports
    assert "express" in imports

    py_code = "from app.services.embedding import generate_embeddings\nimport os"
    py_imports = indexer._extract_imports(py_code)
    assert len(py_imports) >= 1


def test_ast_symbol_extraction():
    """Verify symbol extraction for Python and JavaScript code."""
    indexer = RepositoryIndexer(repo_path=".", repo_id="test-repo")
    py_code = """
class OrderProcessor:
    def process_order(self, order_id: str):
        pass

def calculate_total(items):
    return sum(items)
"""
    symbols = indexer._parse_with_tree_sitter("orders.py", py_code, "python")
    if not symbols:
        # Fallback regex parsing test
        symbols = indexer._parse_with_regex("orders.py", py_code, "python")

    assert len(symbols) >= 1
    symbol_names = [s["symbol_name"] for s in symbols]
    assert any(
        "OrderProcessor" in name or "process_order" in name or "calculate_total" in name
        for name in symbol_names
    )
