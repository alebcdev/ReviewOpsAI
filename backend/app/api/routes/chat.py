from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from backend.app.agents.agent import build_review_agent
from backend.app.db.models import Dataset
from backend.app.db.session import get_db


router = APIRouter(
    prefix="/api/v1/datasets",
    tags=["Chat"],
)


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=4000,
        description="Question about the selected dataset.",
    )


class ChatResponse(BaseModel):
    dataset_id: str
    answer: str


def _extract_answer(content) -> str:
    """
    Normalize the LLM response content into a plain text string.
    """

    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        text_blocks = []

        for block in content:
            if isinstance(block, str):
                text_blocks.append(block)

            elif isinstance(block, dict) and block.get("type") == "text":
                text = block.get("text")

                if isinstance(text, str):
                    text_blocks.append(text)

        return "\n".join(text_blocks).strip()

    return ""


def _run_agent(dataset_id: str, message: str) -> str:
    """
    Build and execute the agent for one selected dataset.
    """

    agent = build_review_agent(dataset_id)

    result = agent.invoke({
        "messages": [
            {
                "role": "user",
                "content": message,
            }
        ]
    })

    messages = result.get("messages", [])

    if not messages:
        raise RuntimeError("The agent returned no messages.")

    answer = _extract_answer(messages[-1].content)

    if not answer:
        raise RuntimeError("The agent returned an empty response.")

    return answer


@router.post("/{dataset_id}/chat", response_model=ChatResponse)
async def chat_with_dataset(
    dataset_id: UUID,
    request: ChatRequest,
    db: Session = Depends(get_db),
):
    """
    Ask the AI agent a question about a confirmed dataset.
    """

    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=422,
            detail="The question cannot be empty.",
        )

    dataset = db.get(Dataset, dataset_id)

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found.",
        )

    if dataset.status != "completed":
        raise HTTPException(
            status_code=409,
            detail="Dataset is not available for analysis.",
        )

    try:
        answer = await run_in_threadpool(
            _run_agent,
            str(dataset_id),
            message,
        )

        return ChatResponse(
            dataset_id=str(dataset_id),
            answer=answer,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="The AI agent could not process the question.",
        ) from exc