import json
import os

from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from openai import AsyncOpenAI

load_dotenv()

MCP_URL = "http://127.0.0.1:8001/mcp"
MAX_ROUNDS = 5
MODEL = "gemini-3.1-flash-lite" # LLM MODEL


async def start_agent_get_result(request: str) -> str:
    messages = [
        {
            "role": "system",
            "content": (
                "Nutze das Preis-Tool (predict_price) für Preisschätzungen. "
                "Fehlen Pflichtangaben, frage gesammelt nach und rate keine Werte. "
                "Nutze das Such-Tool (search_knowlegde) für Fragen zu den Dokumenten "
                "und nenne die Quellen aus den Treffern."
            ),
        },
        {"role": "user", "content": request},
    ]

    async with AsyncOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ["OPENAI_API_KEY"],
        timeout=30.0,
    ) as llm, streamable_http_client(MCP_URL) as (read, write, *_):
        async with ClientSession(read, write) as mcp:
            await mcp.initialize()

            # Toolnamen und Pflichtfelder kommen vom MCP-Server.
            available_tools = (await mcp.list_tools()).tools

            allowed_names = {tool.name for tool in available_tools}

            # anmerkung: es muss tool.input_schema lauten, nicht tool.inputSchema obwohl
            # der json-string das eindeutig so ausgibt. Es liegt wohl an pydantic welches camelCase
            # offenbar in camel_case umwandelt. Klingt komisch, is aber so. (Peace Peter Lustig)
            
            tools = [
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description or "",
                        "parameters": tool.input_schema,
                    },
                }
                for tool in available_tools
            ]

            if not tools:
                return "Der MCP-Server hat keine Tools bereitgestellt."
            
            
            # agent beginnt sein desaster
            for round_number in range(MAX_ROUNDS):
                last_round = round_number == MAX_ROUNDS - 1
                if last_round: 
                    tool_choice = "none" 
                else: 
                    tool_choice = "auto"

                reply = await llm.chat.completions.create(
                    model=MODEL,
                    messages=messages,
                    tools=tools,
                    tool_choice=tool_choice, 
                )
                message = reply.choices[0].message

                if not message.tool_calls:
                    return message.content or "Das Modell hat keinen Antworttext geliefert."
                if last_round:
                    break

                # Den Tool-Aufruf zur Unterhaltung hinzufügen.
                messages.append(message.model_dump(mode="json", exclude_none=True))

                for call in message.tool_calls:
                    name = call.function.name
                    try:
                        arguments = json.loads(call.function.arguments)
                    except (TypeError, ValueError):
                        arguments = None

                    if name in allowed_names and isinstance(arguments, dict):
                        result = await mcp.call_tool(name, arguments=arguments)
                        content = result.model_dump_json(
                            include={"content", "structuredContent", "is_error"}
                        )
                    else:
                        content = "Unbekanntes Tool oder ungültige Argumente."

                    # Die ID ordnet das Ergebnis dem richtigen Aufruf zu.
                    messages.append({
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": content,
                    })

    return "Die Anfrage konnte in fünf Modellrunden nicht beantwortet werden."