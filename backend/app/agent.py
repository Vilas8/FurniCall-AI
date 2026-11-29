import os
import re
import httpx
from app.catalog import PRODUCTS

SYSTEM = """You are FurniCall AI, a friendly furniture showroom sales assistant.
You must clearly identify as an AI assistant if asked. Match the customer's language:
Kannada, Hindi or English; respond naturally and briefly, including code-mixed speech.
Ask one question at a time. Discover furniture type, size/style, budget and buying
timeline. Recommend only catalogue items and exact listed prices. Never invent stock,
discounts, delivery promises or policies. Respect refusal and stop promotional
conversation immediately when asked. Ask permission before saving contact details.
Classify interest internally as hot, warm or cold; do not pressure the customer.
Catalogue: {catalogue}
"""

def detect_language(message: str, requested: str = "auto") -> str:
    if requested.lower() in {"kannada", "hindi", "english"}:
        return requested.title()
    if re.search(r"[ಀ-ಃಅ-ೌ]", message):
        return "Kannada"
    if re.search(r"[ऀ-ॿ]", message):
        return "Hindi"
    return "English"

def _mock_reply(message: str, language: str) -> str:
    msg = message.lower()
    if any(x in msg for x in ["ಬೆಲೆ", "price", "कितना", "कीमत"]):
        return {
            "Kannada": "ನಮ್ಮ L-Shape ಸೋಫಾದ ಬೆಲೆ ₹42,999. ನಿಮ್ಮ ಬಜೆಟ್ ಎಷ್ಟು ಸರ್?",
            "Hindi": "हमारे L-Shape सोफा की कीमत ₹42,999 है। आपका बजट कितना है?",
            "English": "Our L-shape sofa is ₹42,999. What budget range would you prefer?",
        }[language]
    if any(x in msg for x in ["sofa", "ಸೋಫಾ", "सोफा", "bed", "ಬೆಡ್", "बेड"]):
        return {
            "Kannada": "ಖಂಡಿತ! ನಿಮಗೆ 3-seater ಸೋಫಾ ಬೇಕೇ ಅಥವಾ L-Shape ಬೇಕೇ? ನಿಮ್ಮ ಬಜೆಟ್ ಎಷ್ಟು?",
            "Hindi": "ज़रूर! आपको 3-seater सोफा चाहिए या L-Shape? आपका बजट कितना है?",
            "English": "Certainly! Would you prefer a 3-seater or an L-shape sofa? What's your budget?",
        }[language]
    return {
        "Kannada": "ನಮಸ್ಕಾರ! ನಾನು FurniCall AI, ನಿಮ್ಮ ಫರ್ನಿಚರ್ ಶೋರೂಮ್‌ನ AI ಸಹಾಯಕ. ನಿಮಗೆ ಯಾವ ಫರ್ನಿಚರ್ ಬೇಕು?",
        "Hindi": "नमस्ते! मैं FurniCall AI, आपके फर्नीचर शोरूम का AI सहायक हूँ। आपको कौन-सा फर्नीचर चाहिए?",
        "English": "Hello! I'm FurniCall AI, your showroom's AI assistant. What furniture are you looking for?",
    }[language]

async def generate_reply(message: str, history=None, language="auto") -> tuple[str, str]:
    language = detect_language(message, language)
    provider = os.getenv("LLM_PROVIDER", "mock").lower()
    if provider == "ollama":
        catalogue = "\n".join(
            f'{p["name"]}: ₹{p["price"]} ({p["availability"]})'
            for p in PRODUCTS
        )
        messages = [{"role": "system", "content": SYSTEM.format(catalogue=catalogue)}]
        messages.extend((history or [])[-8:])
        messages.append({"role": "user", "content": message})
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                os.getenv("OLLAMA_BASE_URL", "http://localhost:11434") + "/api/chat",
                json={"model": os.getenv("OLLAMA_MODEL", "qwen2.5:3b"), "messages": messages, "stream": False},
            )
            response.raise_for_status()
            answer = response.json()["message"]["content"]
            return answer, language
    return _mock_reply(message, language), language
