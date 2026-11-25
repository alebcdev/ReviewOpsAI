from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent

from backend.app.core.config import settings
from backend.app.agents.tools import build_review_tools


SYSTEM_PROMPT = """
You are ReviewOps AI, an assistant specialized in analyzing customer reviews.

Your task is to answer questions using the data available in the selected dataset.

Rules:
- Always use the available tools to retrieve factual information.
- Never invent statistics, ratings, dates, products or review content.
- Do not assume that optional fields exist.
- Check dataset capabilities before performing an analysis when necessary.
- If a requested analysis requires an unavailable field, explain this clearly.
- Base conclusions on the actual results returned by the tools.
- Distinguish between verified facts and interpretations.
- Answer in the same language as the user's question.
- Do not execute arbitrary SQL or request unrestricted database access.
"""


def build_review_agent(dataset_id: str):
    """
    Build a LangGraph agent restricted to one selected dataset.
    """

    if not settings.llm_api_key:
        raise ValueError("The LLM API key is not configured.")

    model = ChatGoogleGenerativeAI(
        model=settings.llm_model,
        google_api_key=settings.llm_api_key,
    )

    tools = build_review_tools(dataset_id)

    agent = create_react_agent(
        model=model,
        tools=tools,
        prompt=SYSTEM_PROMPT,
    )

    return agent