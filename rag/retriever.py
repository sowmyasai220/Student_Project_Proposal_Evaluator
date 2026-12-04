from pathlib import Path
import re
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

class RAGRetriever:
    """Small local RAG index. Markdown headings are retained as section citations."""
    def __init__(self, folder='documents'):
        self.folder = Path(folder)
        self.chunks = []
        self._load()

    def _load(self):
        for path in sorted(self.folder.glob('*')):
            if path.suffix.lower() == '.pdf':
                try:
                    reader = PdfReader(str(path))
                    for page_no, page in enumerate(reader.pages, 1):
                        text = page.extract_text() or ''
                        if text.strip(): self.chunks.append({'text': text.strip(), 'source': path.name, 'location': f'page {page_no}'})
                except Exception:
                    continue
            elif path.suffix.lower() in {'.md', '.txt'}:
                raw = path.read_text(encoding='utf-8', errors='ignore')
                current = 'Introduction'
                buffer = []
                for line in raw.splitlines():
                    if line.strip().startswith('#'):
                        if buffer:
                            self.chunks.append({'text': '\n'.join(buffer).strip(), 'source': path.name, 'location': current})
                        current = re.sub(r'^#+\s*', '', line.strip())
                        buffer = []
                    else:
                        buffer.append(line)
                if buffer:
                    self.chunks.append({'text': '\n'.join(buffer).strip(), 'source': path.name, 'location': current})
        if not self.chunks:
            self.chunks = [{'text': 'No reference documents were found. Do not invent departmental rules.', 'source': 'No documents', 'location': 'N/A'}]
        self.vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 2))
        self.matrix = self.vectorizer.fit_transform([c['text'] for c in self.chunks])

    def retrieve(self, query, k=5):
        q = self.vectorizer.transform([query])
        scores = cosine_similarity(q, self.matrix).ravel()
        indices = scores.argsort()[::-1][:k]
        results = []
        for i in indices:
            if scores[i] > 0:
                item = dict(self.chunks[i]); item['score'] = round(float(scores[i]), 3)
                results.append(item)
        return results
