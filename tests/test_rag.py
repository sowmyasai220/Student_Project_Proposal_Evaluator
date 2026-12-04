from rag.retriever import RAGRetriever

def test_retriever_returns_section_citations():
    rag = RAGRetriever('documents')
    hits = rag.retrieve('budget ceiling and faculty approval', k=3)
    assert hits
    assert all('source' in h and 'location' in h for h in hits)
