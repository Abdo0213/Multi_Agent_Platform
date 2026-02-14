import streamlit as st
import requests
import uuid
import time
import json

# -------------------- Config --------------------
BASE_URL = "https://unjudiciable-herbaceously-alycia.ngrok-free.dev"

# Generate a session_id for the user
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
SESSION_ID = st.session_state.session_id

# -------------------- Session State --------------------
if "messages" not in st.session_state:
    st.session_state.messages = []  # chat history

if "mode" not in st.session_state:
    st.session_state.mode = "chat"

if "input_text" not in st.session_state:
    st.session_state.input_text = ""

# -------------------- UI --------------------
st.set_page_config(page_title="Multi-Agent System", layout="centered")
st.title("🚀 Multi-Step AI Agent System")

mode = st.selectbox("Select Mode", ["chat", "general", "startup"])
st.session_state.mode = mode

# -------------------- Input --------------------
if mode == "chat":
    for msg in st.session_state.messages:
        st.chat_message(msg["role"]).write(msg["content"])

    user_input = st.chat_input("Type your message...")
    process_input = user_input is not None and user_input.strip() != ""

else:
    user_input = st.text_area(
        "Enter your request",
        height=100,
        key="input_text",
        placeholder="Type your request here..."
    )
    send_button = st.button("Send")
    process_input = send_button and user_input.strip() != ""

# -------------------- Send / Run --------------------
if process_input:
    try:
        payload = {"mode": mode, "input": user_input}

        # ================= CHAT MODE =================
        if mode == "chat":
            endpoint = f"{BASE_URL}/run/chat"

            with st.spinner("Processing..."):
                response = requests.post(endpoint, json=payload, params={"session_id": SESSION_ID})

            if response.status_code != 200:
                st.error(f"Backend error: {response.status_code}")
                st.text(response.text)
            else:
                data = response.json()

                st.session_state.messages.append({"role": "user", "content": user_input})
                st.chat_message("user").write(user_input)

                bot_response = str(data.get("response", ""))
                st.session_state.messages.append({"role": "assistant", "content": bot_response})
                st.chat_message("assistant").write(bot_response)

        # ================= STARTUP MODE (ASYNC) =================
        elif mode == "startup":
            start_endpoint = f"{BASE_URL}/run/startup"

            start_res = requests.post(start_endpoint, json=payload, params={"session_id": SESSION_ID})

            if start_res.status_code != 200:
                st.error(f"Backend error: {start_res.status_code}")
                st.text(start_res.text)
            else:
                job_id = start_res.json()["job_id"]
                st.info(f"🧠 Job started: {job_id}")

                with st.spinner("Agents are working..."):
                    while True:
                        status_res = requests.get(f"{BASE_URL}/status/{job_id}")
                        data = status_res.json()

                        if data.get("status") == "done":
                            st.success("✅ Finished!")

                            # Show trace
                            st.subheader("📌 Agent Execution Trace")
                            trace = data.get("trace", [])
                            if trace:
                                for idx, step in enumerate(trace, 1):
                                    agent_name = step.get("agent_name", "Agent")
                                    task_name = step.get("task_name", f"Step {idx}")
                                    output = step.get("output", "")
                                    with st.expander(f"{agent_name} - {task_name}", expanded=True):
                                        st.text(output)

                            # Show structured startup output nicely
                            st.subheader("🚀 Startup Report")
                            report = data.get("response", {})
                            
                            def display_nested(data, level=0):
                                indent = "  " * level
                                if isinstance(data, dict):
                                    for key, value in data.items():
                                        with st.expander(f"{indent}{key}", expanded=level==0):
                                            display_nested(value, level + 1)
                                elif isinstance(data, list):
                                    for idx, item in enumerate(data, 1):
                                        # For dicts in a list, display key summaries if possible
                                        if isinstance(item, dict):
                                            title = item.get("Description") or item.get("RiskFlags") or f"Item {idx}"
                                            with st.expander(f"{indent}{title}", expanded=False):
                                                display_nested(item, level + 1)
                                        else:
                                            st.text(f"{indent}- {item}")
                                else:
                                    st.text(f"{indent}{data}")

                            display_nested(report)

                            break

                        time.sleep(3)

        # ================= GENERAL MODE =================
        else:
            endpoint = f"{BASE_URL}/run/general"

            with st.spinner("Processing..."):
                response = requests.post(endpoint, json=payload, params={"session_id": SESSION_ID})

            if response.status_code != 200:
                st.error(f"Backend error: {response.status_code}")
                st.text(response.text)
            else:
                data = response.json()

                st.subheader("📌 Agent Execution Trace")
                trace = data.get("trace", [])

                if trace:
                    for idx, step in enumerate(trace, 1):
                        agent_name = step.get("agent_name", "Agent")
                        task_name = step.get("task_name", f"Step {idx}")
                        output = step.get("output", "")
                        with st.expander(f"{agent_name} - {task_name}", expanded=True):
                            st.text(output)
                else:
                    st.write(data.get("response", "No output available"))

    except Exception as e:
        st.error("❌ Backend not running or error occurred.")
        st.text(str(e))