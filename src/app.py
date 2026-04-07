import streamlit as st
import requests

API_URL = "http://localhost:8000"

st.set_page_config(page_title="EDI Hub+ Resource Q&A", layout="wide", page_icon="🔍")

st.title("EDI Hub+ Resource Assistant")
st.markdown("Discover EDI resources via structured search and ask questions based on their content.")

# Sidebar for Filters
st.sidebar.header("Metadata Search Filters")
sector = st.sidebar.text_input("Sector (e.g. Higher Education)")
theme = st.sidebar.text_input("Theme (e.g. Athena Swan)")
resource_type = st.sidebar.text_input("Resource Type (e.g. Literature Review)")

# Mode Selection
st.sidebar.header("Query Mode")
mode = st.sidebar.radio("Select Mode", options=["Auto", "Metadata (Database Search)", "RAG (Content Search)"])
mode_map = {"Auto": "auto", "Metadata (Database Search)": "metadata", "RAG (Content Search)": "rag"}

# Session State for Chat
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display Chat Messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "citations" in msg and msg["citations"]:
            with st.expander("📚 Sources / Citations"):
                for cit in msg["citations"]:
                    st.markdown(f"**[{cit.get('title')}]({cit.get('url')})**")
                    st.caption(f"\"{cit.get('snippet')}\"")
        if "resources" in msg and msg["resources"]:
            with st.expander("📄 Matching Resources"):
                for res in msg["resources"]:
                    st.markdown(f"**[{res.get('title')}]({res.get('url')})**")
                    st.markdown(f"- Theme: {res.get('Theme and SubTheme', 'N/A')}")
                    st.markdown(f"- Type: {res.get('Resource Type', 'N/A')}")

# User Input
if prompt := st.chat_input("Ask a question about EDI resources..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    filters = {}
    if sector: filters["Sector"] = sector
    if theme: filters["Theme and SubTheme"] = theme
    if resource_type: filters["Resource Type"] = resource_type

    with st.chat_message("assistant"):
        with st.spinner("Generating answer..."):
            try:
                response = requests.post(f"{API_URL}/ask", json={
                    "query": prompt,
                    "metadata_filters": filters,
                    "mode": mode_map[mode]
                })
                response.raise_for_status()
                data = response.json()
                
                answer = data.get("answer", "No answer provided.")
                citations = data.get("citations", [])
                resources = data.get("resources", [])
                mode_used = data.get("mode_used", "unknown")
                
                # Display Answer
                full_answer = f"*{mode_used.upper()} MODE*\n\n{answer}"
                st.markdown(full_answer)
                
                # Display Citations
                if citations:
                    with st.expander("📚 Sources / Citations"):
                        for cit in citations:
                            st.markdown(f"**[{cit.get('title')}]({cit.get('url')})**")
                            st.caption(f"\"{cit.get('snippet')}\"")
                
                # Display Resources
                if resources:
                    with st.expander("📄 Matching Resources"):
                        for res in resources:
                            st.markdown(f"**[{res.get('title')}]({res.get('url')})**")
                            st.markdown(f"- Theme: {res.get('Theme and SubTheme', 'N/A')}")
                            st.markdown(f"- Type: {res.get('Resource Type', 'N/A')}")
                
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": full_answer,
                    "citations": citations,
                    "resources": resources
                })
            except requests.exceptions.HTTPError as e:
                # Try to extract the detailed JSON error message from FastAPI
                try:
                    error_detail = e.response.json().get("detail", str(e))
                except Exception:
                    error_detail = str(e)
                st.error(f"Error communicating with API: {error_detail}")
            except Exception as e:
                st.error(f"Error communicating with API: {str(e)}")
