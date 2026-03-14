from typing import List

from models import Document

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


def mock_search(query: str, params: dict, limit=10) -> List[Document]:
    import random

    texts = random.choices(_SAMPLE_TEXTS, k=limit)

    results = []
    for i, text in enumerate(texts):
        doc = Document()
        doc.id = random.randint(1000, 9999)
        doc.chunk = f"chunk_{i}"
        doc.text = text
        doc.author = random.choice(_SAMPLE_AUTHORS)
        results.append(doc)

    return results