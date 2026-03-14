import random
from typing import List

from models import Document
import db

_SAMPLE_TEXTS = [
    "Graph search algorithms traverse nodes and edges to find paths.",
    "Breadth-first search explores all neighbors before going deeper.",
    "Depth-first search follows a path as far as possible before backtracking.",
    "Dijkstra's algorithm finds the shortest path in a weighted graph.",
    "A* search uses heuristics to guide the pathfinding process.",
    "Knowledge graphs store entities and their relationships.",
    "Vector embeddings allow semantic similarity search.",
    "Graph databases like Neo4j store data as nodes and relationships.",
    "PageRank measures the importance of nodes in a graph.",
    "Community detection groups nodes with dense internal connections.",
]

_SAMPLE_AUTHORS = ["Alice Martin", "Bob Chen", "Carol Smith", "David Lee", "Eva Brown"]


def mock_search(
    query: str,
    params: dict,
    limit: int = 10,
    parent_id: int | None = None,
    root_id: int | None = None,
) -> tuple[int, List[Document]]:
    docs = []
    for i in range(limit):
        doc = Document()
        doc.author = random.choice(_SAMPLE_AUTHORS)
        doc.text = random.choice(_SAMPLE_TEXTS)
        doc.chunk = f"chunk_{i}"
        docs.append(doc)

    query_id = db.save_query(query, parent_id=parent_id, root_id=root_id)
    db.save_results(query_id, docs)  # sets doc.id = result_id on each doc
    return query_id, docs