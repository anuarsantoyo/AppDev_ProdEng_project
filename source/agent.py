import json
import os

from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from openai import AsyncOpenAI

load_dotenv()

MCP_URL = "http://127.0.0.1:8001/mcp"
MAX_ROUNDS = 5
MODEL = "gemini-3.1-flash-lite"  # LLM MODEL


async def start_agent_get_result(request: str) -> str:

    messages = [
        {
            "role": "system",
            "content": """
                Du bist ein deutschsprachiger Immobilien-Agent mit Zugriff
                auf zwei MCP-Tools.

                REGELN:

                1. search_knowledge:
                Verwende dieses Tool für Fragen zu den gespeicherten
                Immobilien-Dokumenten, Immobilienbewertung,
                Wertermittlung und Immobilienwissen.

                Beantworte solche Fragen nicht ausschließlich aus
                deinem allgemeinen Wissen.

                2. predict_price:
                Verwende dieses Tool für Immobilienpreis-Schätzungen.

                Es benötigt alle 13 Pflichtparameter.
                Wenn Angaben fehlen, frage danach.
                Erfinde keine Immobilienmerkmale.

                3. Verwende die Ergebnisse der Tools als Grundlage
                deiner Antworten.

                4. Antworte immer auf Deutsch.
            """,
        },
        {
            "role": "user",
            "content": request,
        },
    ]

    async with (
        AsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.environ["OPENAI_API_KEY"],
            timeout=60.0,
        ) as llm,
        streamable_http_client(MCP_URL) as (read, write, *_),
        ClientSession(read, write) as mcp,
    ):
        await mcp.initialize()

        available_tools = (await mcp.list_tools()).tools

        print("\n========== MCP TOOLS ==========")

        for tool in available_tools:
            print(f"Verfügbares Tool: {tool.name}")

        print("================================\n")

        allowed_names = {tool.name for tool in available_tools}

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

        for round_number in range(MAX_ROUNDS):
            last_round = round_number == MAX_ROUNDS - 1

            reply = await llm.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=tools,
                tool_choice="none" if last_round else "auto",
            )

            message = reply.choices[0].message

            print("\n[AGENT] Modellantwort:", message.content)
            print("[AGENT] Tool Calls:", message.tool_calls)

            if not message.tool_calls:
                return message.content or "Das Modell hat keinen Antworttext geliefert."

            if last_round:
                break

            messages.append(message.model_dump(mode="json", exclude_none=True))

            for call in message.tool_calls:
                name = call.function.name

                try:
                    arguments = json.loads(call.function.arguments)
                except (TypeError, ValueError):
                    arguments = None

                print(f"\n[AGENT] Rufe Tool auf: {name}")
                print(f"[AGENT] Argumente: {arguments}")

                if name in allowed_names and isinstance(arguments, dict):
                    result = await mcp.call_tool(name, arguments=arguments)

                    content = result.model_dump_json(
                        include={"content", "structuredContent", "is_error"}
                    )

                    if result.is_error:
                        print("[MCP ERROR]", content)
                    else:
                        print("[MCP SUCCESS]", name)

                else:
                    content = "Unbekanntes Tool oder ungültige Argumente."

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": content,
                    }
                )

    return "Die Anfrage konnte nicht beantwortet werden."
