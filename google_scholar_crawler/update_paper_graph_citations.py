import json
import os
import re
from pathlib import Path



def normalize_title(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def load_author_publications(author_id: str) -> dict[str, int]:
    results = Path(__file__).resolve().parent / "results"
    status = json.loads((results / "gs_update_status.json").read_text(encoding="utf-8"))
    author = json.loads((results / "gs_data.json").read_text(encoding="utf-8"))
    if (status.get("status") != "ok" or author.get("scholar_id") != author_id
            or status.get("last_success") != author.get("updated")):
        raise RuntimeError("No fresh, matching Scholar profile is available.")
    pubs = author.get("publications") or {}
    by_title = {}
    for pub in pubs.values():
        key = normalize_title((pub.get("bib") or {}).get("title") or "")
        if key:
            by_title[key] = max(by_title.get(key, 0), int(pub.get("num_citations", 0)))
    return by_title


def main() -> None:
    author_id = os.environ.get("GOOGLE_SCHOLAR_ID") or "SBZ_9bAAAAAJ"
    if not author_id:
        raise RuntimeError("GOOGLE_SCHOLAR_ID is required.")

    repo_root = Path(__file__).resolve().parents[1]
    papers_path = repo_root / "paper-graph-viz" / "src" / "data" / "papers.json"
    out_dir = Path(__file__).resolve().parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    with papers_path.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    result_path = out_dir / "gs_publication_citations.json"
    try:
        scholar_map = load_author_publications(author_id)
    except Exception as exc:
        if result_path.is_file():
            print(
                f"::warning::Google Scholar publication data is temporarily "
                f"unavailable; keeping the last successful paper citation data. ({exc})"
            )
            return
        raise
    updated = []
    unmatched = []

    for node in payload.get("nodes", []):
        if node.get("role") != "paper":
            continue
        scholar_title = node.get("scholarTitle")
        if not scholar_title:
            continue
        key = normalize_title(scholar_title)
        if key in scholar_map:
            old_val = int(node.get("citations", 0))
            node["citations"] = int(scholar_map[key])
            updated.append(
                {
                    "id": node.get("id"),
                    "title": scholar_title,
                    "old": old_val,
                    "new": node["citations"],
                }
            )
        else:
            unmatched.append({"id": node.get("id"), "title": scholar_title})

    with result_path.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "updated_at": json.loads((out_dir / "gs_data.json").read_text(encoding="utf-8"))["updated"],
                "updated_count": len(updated),
                "updated": updated,
                "unmatched": unmatched,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(f"Fetched citations for {len(updated)} papers.")


if __name__ == "__main__":
    main()
