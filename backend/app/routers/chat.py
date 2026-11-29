from fastapi import APIRouter, HTTPException
from app.schemas import ChatRequest
from app.agent import generate_reply

router = APIRouter(tags=["assistant"])

@router.post("/chat")
async def chat(request: ChatRequest):
    try:
        reply, language = await generate_reply(
            request.message, request.history, request.language
        )
        return {"reply": reply, "language": language, "mode": "local"}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Local AI error: {exc}")
