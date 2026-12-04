from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from uuid import uuid4
from services.llm import crew_llm

app = FastAPI(title='Technical Feasibility Specialist (A2A)')

@app.get('/.well-known/agent-card.json')
def agent_card():
    return {
        'name': 'Technical Feasibility Specialist',
        'description': 'Independent specialist agent for technical feasibility review of student project proposals.',
        'url': 'http://127.0.0.1:8001/',
        'version': '1.0.0',
        'capabilities': {'streaming': False, 'pushNotifications': False},
        'defaultInputModes': ['text'], 'defaultOutputModes': ['text'],
        'skills': [{'id': 'technical-feasibility', 'name': 'Technical feasibility review', 'description': 'Checks implementation feasibility, resources, dependencies, and evaluation plans.', 'tags': ['technical-review', 'academic-project']}]
    }

@app.post('/')
async def json_rpc(request: Request):
    body = await request.json()
    if body.get('jsonrpc') != '2.0' or body.get('method') != 'message/send':
        return JSONResponse({'jsonrpc':'2.0','id':body.get('id'),'error':{'code':-32601,'message':'Only JSON-RPC method message/send is supported.'}}, status_code=400)
    params = body.get('params', {})
    msg = params.get('message', {})
    text = '\n'.join(p.get('text','') for p in msg.get('parts',[]) if p.get('kind') == 'text')
    if not text.strip():
        return {'jsonrpc':'2.0','id':body.get('id'),'error':{'code':-32602,'message':'A text message part is required.'}}
    try:
        from crewai import Agent, Task, Crew, Process
        agent = Agent(role='Independent Technical Feasibility Specialist', goal='Identify technical risks, missing evidence, and realistic implementation checks.', backstory='You are an independent technical reviewer. Be evidence-led and conservative.', llm=crew_llm(), verbose=False, allow_delegation=False)
        task = Task(description='Review the submitted project proposal and retrieved policy evidence. Identify technical strengths, feasibility risks, missing technical details, and a preliminary technical verdict. Do not invent requirements.\n' + text, expected_output='A concise technical review with risks, missing information, and verdict.', agent=agent)
        result = str(Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=False).kickoff())
    except Exception as exc:
        # Explicit fallback keeps the A2A service testable without an API key; README explains live LLM mode.
        result = ('OFFLINE SPECIALIST MODE: Check whether the proposal names an implementable architecture, accessible data, required hardware/software, '
                  'a semester-sized timeline, and measurable tests. Missing details must be confirmed by a mentor. '
                  f'LLM specialist unavailable: {type(exc).__name__}: {exc}')
    task_id = str(uuid4())
    task_obj = {'id':task_id,'contextId':msg.get('contextId', str(uuid4())), 'status':{'state':'completed'},
                'artifacts':[{'artifactId':str(uuid4()),'name':'technical-review','parts':[{'kind':'text','text':result}]}]}
    return {'jsonrpc':'2.0','id':body.get('id'),'result':task_obj}
