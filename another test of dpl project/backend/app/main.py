from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.config import settings
from app.store.database import DatabaseStore
from app.agent.graph import build_agent

app = FastAPI(
    title="Central Enterprise Operations Hub",
    description="Unified intelligent core for enterprise data and operational records."
)

class QuestionRequest(BaseModel):
    question: str

# Pass the connection string to DatabaseStore
db = DatabaseStore(connection_string=settings.odbc_conn_str)
agent = build_agent(db)

@app.get("/")
def read_root():
    return {"status": "online", "message": "Central Enterprise Operations Hub is active."}

@app.post("/ask")
async def ask(request: QuestionRequest):
    # Check for AgentRouter API Key
    if not settings.AGENTROUTER_API_KEY:
        raise HTTPException(
            status_code=500, 
            detail="AGENTROUTER_API_KEY is not configured in settings."
        )
    
    try:
        initial_state = {
            "question": request.question,
            "plan": [],
            "raw_data": {},
            "warnings": [],
            "loop_count": 0,
            "answer": ""
        }
        
        result = await agent.ainvoke(initial_state)
        return {"answer": result.get("answer", "No response generated.")}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Operation failed: {str(e)}")