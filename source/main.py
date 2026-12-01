from fastapi import FastAPI
from pydantic import BaseModel
import agent

# http-server deklarieren
app = FastAPI()

# nur eine testfunktion, ruft das root des webservers auf
@app.get("/")
def read_root():
  return {"message": "Hello World"}


class AnyQuestion(BaseModel):
  message:str

@app.post("/v1/chat/")
def question(msg:AnyQuestion):
  result = agent.start_agent_get_result(msg)
  return {"message des servers": result}



