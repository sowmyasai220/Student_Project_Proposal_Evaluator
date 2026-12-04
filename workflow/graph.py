from typing import TypedDict, Any
import re
from langgraph.graph import StateGraph, START, END
from rag.retriever import RAGRetriever
from services.a2a_client import consult_technical_specialist
from agents.crew_review import run_review
from agents.mock_review import run_mock_review
from services.llm import llm_ready

class ReviewState(TypedDict, total=False):
    proposal: str
    retrieved: list
    evidence_text: str
    a2a_report: str
    crew_report: str
    citations: list
    conflicts: list
    missing_evidence: list
    recommendation: str

retriever = RAGRetriever('documents')

def retrieve_node(state: ReviewState):
    passages = retriever.retrieve(state['proposal'], k=7)
    evidence = '\n\n'.join(f"[{p['source']} — {p['location']}] {p['text']}" for p in passages)
    citations = [{'source':p['source'], 'location':p['location'], 'score':p['score']} for p in passages]
    return {'retrieved':passages, 'evidence_text':evidence, 'citations':citations,
            'missing_evidence': [] if passages else ['No relevant passages found in supplied documents.']}

def a2a_node(state: ReviewState):
    try:
        result = consult_technical_specialist(state['proposal'], state.get('evidence_text',''))
        parts = result.get('artifacts', [{}])[0].get('parts', [])
        report = '\n'.join(p.get('text','') for p in parts)
        if not report: report = str(result)
    except Exception as exc:
        report = f'A2A specialist unavailable: {exc}. Human technical review is required.'
    return {'a2a_report':report}

def crew_node(state: ReviewState):
    if llm_ready():
        try: report = run_review(state['proposal'], state.get('evidence_text',''), state.get('a2a_report',''))
        except Exception as exc: report = run_mock_review(state['proposal'], state.get('evidence_text',''), state.get('a2a_report','')) + f'\n\nLLM fallback reason: {exc}'
    else:
        report = run_mock_review(state['proposal'], state.get('evidence_text',''), state.get('a2a_report',''))
    return {'crew_report':report}

def reconcile_node(state: ReviewState):
    combined = (state.get('crew_report','') + '\n' + state.get('a2a_report','')).lower()
    conflicts = []
    if any(term in combined for term in ['disagree', 'contradict', 'however, the', 'conflict']):
        conflicts.append('Agent reports contain a possible disagreement; mentor must reconcile it.')
    if 'unavailable' in combined or 'offline specialist mode' in combined:
        conflicts.append('Specialist could not provide a fully configured live LLM review; human technical verification is required.')
    if state.get('missing_evidence'):
        conflicts.extend(state['missing_evidence'])
    if not state.get('citations'):
        conflicts.append('No supporting RAG citations were retrieved.')
    proposal = state['proposal'].lower()
    required = ['problem statement', 'objectives', 'methodology', 'budget', 'evaluation']
    absent = [x for x in required if x not in proposal]
    if absent: conflicts.append('Proposal may be missing required labelled sections: ' + ', '.join(absent))
    budget_match = re.search(r'(?:total estimated cost|total budget|estimated budget|budget total)\s*[:=-]?\s*(?:INR|Rs\.?|₹)\s*([\d,]+)', state['proposal'], re.IGNORECASE)
    if budget_match and int(budget_match.group(1).replace(',', '')) > 5000:
        conflicts.append('Budget exceeds the standard INR 5,000 ceiling and requires written faculty approval.')
    recommendation = 'ESCALATE' if conflicts else 'REVIEW REQUIRED'
    return {'conflicts':conflicts, 'recommendation':recommendation}

def build_graph():
    graph = StateGraph(ReviewState)
    graph.add_node('retrieve', retrieve_node)
    graph.add_node('a2a_specialist', a2a_node)
    graph.add_node('crew_review', crew_node)
    graph.add_node('reconcile', reconcile_node)
    graph.add_edge(START, 'retrieve'); graph.add_edge('retrieve','a2a_specialist')
    graph.add_edge('a2a_specialist','crew_review'); graph.add_edge('crew_review','reconcile'); graph.add_edge('reconcile',END)
    return graph.compile()

def evaluate_proposal(proposal: str):
    return build_graph().invoke({'proposal':proposal})
