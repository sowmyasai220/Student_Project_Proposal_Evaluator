from config import Config

def crew_llm():
    from crewai import LLM
    if Config.LLM_PROVIDER == 'ollama':
        return LLM(model=f'ollama/{Config.OLLAMA_MODEL}', base_url=Config.OLLAMA_BASE_URL, temperature=0.2)
    if not Config.GROQ_API_KEY:
        raise RuntimeError('GROQ_API_KEY is missing. Configure .env or set LLM_PROVIDER=ollama.')
    return LLM(model=f'groq/{Config.GROQ_MODEL}', api_key=Config.GROQ_API_KEY, temperature=0.2)

def llm_ready():
    if Config.LLM_PROVIDER == 'ollama':
        return True
    return bool(Config.GROQ_API_KEY)
