import os
import sys

# Ensure backend is in path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app.agent.indexer import RepositoryIndexer
from app.db.supabase import supabase_client


def run():
    target_app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "target_app"))
    print(f"Indexing repository at: {target_app_path}")

    # Fetch the actual UUID of the repository from DB
    res = (
        supabase_client.table("repository_metadata")
        .select("id")
        .eq("name", "ordering-system")
        .limit(1)
        .execute()
    )
    if not res.data:
        print("Repo ordering-system not found in DB!")
        return

    repo_uuid = res.data[0]["id"]
    print(f"Found repository UUID: {repo_uuid}")

    indexer = RepositoryIndexer(
        repo_path=target_app_path,
        repo_id=repo_uuid,  # Must be the UUID!
        commit_sha="HEAD",
    )

    result = indexer.index_repository()
    print("Indexing complete:", result)


if __name__ == "__main__":
    run()
