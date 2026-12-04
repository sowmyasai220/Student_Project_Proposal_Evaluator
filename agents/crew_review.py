from crewai import Agent, Task, Crew, Process
from services.llm import crew_llm

def run_review(proposal, evidence, technical_a2a):
    llm = crew_llm()
    analyst = Agent(role='Proposal Analyst', goal='Assess problem clarity, objectives, scope, and completeness using only supplied proposal and evidence.', backstory='You are a careful academic proposal analyst. You distinguish evidence from assumptions.', llm=llm, verbose=False, allow_delegation=False)
    technical = Agent(role='Technical Reviewer', goal='Assess feasibility, architecture, tools, data, timeline, and evaluation plan.', backstory='You are a practical computer science faculty reviewer. Flag unverified claims.', llm=llm, verbose=False, allow_delegation=False)
    budget = Agent(role='Budget Reviewer', goal='Check itemised costs against the department resource policy and identify approval requirements.', backstory='You are a precise project budget reviewer. Never assume paid resources are free.', llm=llm, verbose=False, allow_delegation=False)
    t1 = Task(description='Review this proposal. Cite supplied source/section labels. Identify strengths, gaps, and a preliminary verdict.\nPROPOSAL:\n{proposal}\nEVIDENCE:\n{evidence}', expected_output='Proposal analysis with evidence references and a preliminary verdict.', agent=analyst)
    t2 = Task(description='Review technical feasibility independently. Consider the separate A2A specialist report below, and state agreement or disagreement.\nPROPOSAL:\n{proposal}\nEVIDENCE:\n{evidence}\nA2A SPECIALIST REPORT:\n{a2a}', expected_output='Technical review with concrete feasibility risks and source references.', agent=technical)
    t3 = Task(description='Review costs and resource use. Apply INR 5,000 ceiling and approval rules from evidence. If costs are absent, say not provided.\nPROPOSAL:\n{proposal}\nEVIDENCE:\n{evidence}', expected_output='Budget review, arithmetic where possible, and constraint status.', agent=budget)
    crew = Crew(agents=[analyst, technical, budget], tasks=[t1,t2,t3], process=Process.sequential, verbose=False)
    output = crew.kickoff(inputs={'proposal': proposal, 'evidence': evidence, 'a2a': technical_a2a})
    return str(output)
