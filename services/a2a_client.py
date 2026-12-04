import requests
from config import Config

def consult_technical_specialist(proposal, evidence):
    """A2A JSON-RPC message/send call to the specialist's independent process."""
    message = {
        'messageId': 'proposal-review-technical',
        'role': 'user',
        'parts': [{'kind': 'text', 'text': 'Review this student proposal as a technical feasibility specialist. Return risks, missing evidence, and a recommendation. Do not invent rules.\nPROPOSAL:\n' + proposal + '\nRETRIEVED EVIDENCE:\n' + evidence}],
        'metadata': {'source': 'student-project-proposal-evaluator'}
    }
    payload = {'jsonrpc': '2.0', 'id': 'tech-review-1', 'method': 'message/send', 'params': {'message': message}}
    response = requests.post(Config.A2A_SPECIALIST_URL.rstrip('/') + '/', json=payload, timeout=120)
    response.raise_for_status()
    data = response.json()
    if 'error' in data:
        raise RuntimeError(f"A2A error: {data['error']}")
    return data.get('result', {})
