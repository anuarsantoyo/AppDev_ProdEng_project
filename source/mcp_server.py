from pydantic import BaseModel
from pathlib import Path
from mcp.server import MCPServer
import functions

mcp = MCPServer("immo-knowledge")

@mcp.tool()
def search_knowledge(search:str) -> str:

    """
    Search the real estate (immo) knowledge base for relevant text passages.

    Call this tool BEFORE answering factual questions about real estate topics,
    properties, regulations, processes, or documents covered in the knowledge base.

    Do NOT call this tool for greetings, small talk, general world knowledge
    unrelated to the knowledge base, or live/transactional data.

    Args:
        search: Focused search terms or a concise query describing the needed
            real estate information (avoid filler words).

    Returns:
        A dictionary containing matching text passages under "answere" (up to 3
        results from the underlying search). Source document filenames are only
        included if they appear within the returned text itself.

    Grounding rule:
        Rely strictly on the returned passages. Do not invent facts, numbers,
        or prices, and state clearly if the knowledge base does not contain
        the answer.
    """
  
    answere = functions.search_knowledge(search)
    return {"answere": answere}


@mcp.tool()
def predict_price():
    return {""}


app = mcp.streamable_http_app(streamable_http_path="/mcp", host="127.0.0.1:8888")


