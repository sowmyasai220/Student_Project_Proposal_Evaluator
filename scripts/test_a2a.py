"""Send a real A2A JSON-RPC message/send request to the local specialist process."""
import json, requests
BASE='http://127.0.0.1:8001'
card=requests.get(BASE+'/.well-known/agent-card.json',timeout=10)
card.raise_for_status()
print('AGENT CARD')
print(json.dumps(card.json(),indent=2))
payload={'jsonrpc':'2.0','id':'manual-a2a-test-001','method':'message/send','params':{'message':{'messageId':'manual-test-message','role':'user','parts':[{'kind':'text','text':'Review a Flask and Python project using a public dataset. What technical feasibility checks should the team include?'}]}}}
response=requests.post(BASE+'/',json=payload,timeout=180)
response.raise_for_status()
print('\nA2A JSON-RPC RESPONSE')
print(json.dumps(response.json(),indent=2))
