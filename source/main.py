from fastapi import FastAPI
from pydantic import BaseModel

from source.agent import start_agent_get_result

# http-server deklarieren
app = FastAPI()


# nur eine testfunktion, ruft das root des webservers auf
@app.get("/")
def read_root():
    return {"message": "Hello World"}


class AnyQuestion(BaseModel):
    message: str


@app.post("/v1/chat/")
async def question(msg: AnyQuestion):
    result = await start_agent_get_result(msg.message)
    return {"message des servers": result}
