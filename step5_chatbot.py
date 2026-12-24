import os
import streamlit as st
from dotenv import load_dotenv
from langchain_neo4j import Neo4jGraph, GraphCypherQAChain
from langchain_openai import ChatOpenAI

load_dotenv()

st.set_page_config(page_title="TN Govt Schemes GraphRAG", page_icon="🏛️")
st.title("Tamil Nadu Govt Schemes Chatbot")
st.caption("Powered by Neo4j Knowledge Graph + LangChain GraphRAG")

@st.cache_resource
def load_chain():
    graph = Neo4jGraph(
        url=os.getenv("NEO4J_URI"),
        username=os.getenv("NEO4J_USERNAME"),
        password=os.getenv("NEO4J_PASSWORD"),
        database=os.getenv("NEO4J_DATABASE", "neo4j"),
    )
    graph.refresh_schema()

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    return GraphCypherQAChain.from_llm(
        llm=llm,
        graph=graph,
        verbose=True,
        allow_dangerous_requests=True,
        return_intermediate_steps=True,
    )

chain = load_chain()

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask about Tamil Nadu schemes (e.g., What grants are available for farmers?)"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Querying Knowledge Graph..."):
            try:
                res = chain.invoke({"query": prompt})
                answer = res["result"]
                st.markdown(answer)

                # Show the generated Cypher query so you can inspect the graph lookup
                if res.get("intermediate_steps"):
                    cypher = res["intermediate_steps"][0].get("query", "")
                    if cypher:
                        with st.expander("View generated Cypher query"):
                            st.code(cypher, language="cypher")

                st.session_state.messages.append({"role": "assistant", "content": answer})
            except Exception as e:
                st.error(f"Error: {e}")
