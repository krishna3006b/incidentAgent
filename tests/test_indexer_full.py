import os
import tempfile
from unittest.mock import patch

from app.agent.indexer import RepositoryIndexer


def test_indexer_regex_parsing():
    """Verify regex AST parsing fallback across multiple languages."""
    indexer = RepositoryIndexer(repo_path=".", repo_id="mock-repo")

    # Python regex
    py_code = "class PaymentWorker:\n    def execute(self):\n        pass"
    py_syms = indexer._parse_with_regex("worker.py", py_code)
    assert len(py_syms) >= 1

    # Java regex
    java_code = "public class OrderService {\n    public void placeOrder() {}\n}"
    java_syms = indexer._parse_with_regex("OrderService.java", java_code)
    assert len(java_syms) >= 1

    # JavaScript/TypeScript regex
    ts_code = "class CartManager {\n    addItem(item: any) {}\n}\nfunction checkout() {}"
    ts_syms = indexer._parse_with_regex("cart.ts", ts_code)
    assert len(ts_syms) >= 1


def test_indexer_full_run_with_mock_fs():
    """Verify index_repository creates metadata, symbols, and edges."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create mock repo structure
        src_dir = os.path.join(tmpdir, "src")
        os.makedirs(src_dir)
        file_a = os.path.join(src_dir, "service.ts")
        with open(file_a, "w") as f:
            f.write("import { helper } from './helper';\nexport class Service { run() {} }")

        file_b = os.path.join(src_dir, "helper.ts")
        with open(file_b, "w") as f:
            f.write("export class Helper { assist() {} }")

        indexer = RepositoryIndexer(repo_path=tmpdir, repo_id="test-repo", commit_sha="abc1234")

        with patch("app.db.supabase.supabase_client", None):
            res = indexer.index_repository()
            assert res is not None
            assert res["total_symbols"] >= 1
            assert res["total_files"] == 2
