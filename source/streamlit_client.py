import requests
import streamlit as st

CHAT_URL = "http://127.0.0.1:8000/v1/chat/"

st.title("House Hunt Agent")

if "chat" not in st.session_state:
    st.session_state["chat"] = []

for role, text in st.session_state["chat"]:
    st.chat_message(role).write(text)

question = st.chat_input("Frag nach einem Hauspreis oder einem Dokument")

if question and question.strip():
    st.session_state["chat"].append(("user", question))
    st.chat_message("user").write(question)

    with st.spinner("Der Agent arbeitet …"):
        try:
            response = requests.post(
                CHAT_URL,
                json={"message": question},
                timeout=60,
            )
            response.raise_for_status()
            answer = response.json()["message des servers"]
        except requests.HTTPError as error:
            st.error(f"FastAPI meldet HTTP {error.response.status_code}.")
        except requests.RequestException:
            st.error("FastAPI ist nicht erreichbar oder antwortet zu langsam.")
        except (KeyError, TypeError, ValueError):
            st.error("Die API hat kein gültiges Antwortfeld geliefert.")
        else:
            st.session_state["chat"].append(("assistant", answer))
            st.chat_message("assistant").write(answer)