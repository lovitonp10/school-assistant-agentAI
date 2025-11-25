The modular architecture (Gradio <-> FastAPI <-> Langchain <-> LLM) is designed to facilitate such future enhancements. Components can be upgraded or replaced independently. For example, the LLM could be swapped for a newer Mistral model, or the Langchain agent logic could be refined without overhauling the entire system.

for docker : (base) (.venv) lovitonp10@L-4W6JST3-FRA:~/perso/school_assistant$ sudo service docker start # For older systems using SysVinit
 * Starting Docker: docker 

 source .venv/bin/activate  

 uvicorn fastapi_app:app --reload --port 8000  

 docker compose up --build  