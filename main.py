# Step 1: Setup FastAPI backend
from fastapi import FastAPI, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.responses import PlainTextResponse
from xml.etree.ElementTree import Element, tostring
import uvicorn

from ai_agent import graph, SYSTEM_PROMPT, parse_response


app = FastAPI(title="SukoonAI Backend")

# --------------------------------------------------
# ✅ CORS (IMPORTANT FOR NEXT.JS)
# --------------------------------------------------
import os

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:3000"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# Health Check Route
# --------------------------------------------------
@app.get("/")
def health_check():
    return {"status": "ok", "message": "SukoonAI backend is running 🚀"}

# --------------------------------------------------
# Request Model
# --------------------------------------------------
class Query(BaseModel):
    message: str

# --------------------------------------------------
# Web Chat Route (Next.js → FastAPI)
# --------------------------------------------------
import traceback

@app.post("/ask")
async def ask(query: Query):
    try:
        print("📩 USER MESSAGE:", query.message)

        inputs = {
            "messages": [
                ("system", SYSTEM_PROMPT),
                ("user", query.message),
            ]
        }

        stream = graph.stream(inputs, stream_mode="updates")
        tool_called_name, final_response = parse_response(stream)

        return {
            "response": final_response,
            "tool_called": tool_called_name,
        }

    except Exception as e:
        print("🔥 BACKEND ERROR 🔥")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# --------------------------------------------------
# Twilio WhatsApp Helpers
# --------------------------------------------------
def _twiml_message(body: str) -> PlainTextResponse:
    """
    Create minimal TwiML:
    <Response>
        <Message>...</Message>
    </Response>
    """
    response_el = Element("Response")
    message_el = Element("Message")
    message_el.text = body
    response_el.append(message_el)

    xml_bytes = tostring(response_el, encoding="utf-8")
    return PlainTextResponse(content=xml_bytes, media_type="application/xml")

# --------------------------------------------------
# WhatsApp Route (Twilio → FastAPI)
# --------------------------------------------------
@app.post("/whatsapp_ask")
async def whatsapp_ask(Body: str = Form(...)):
    try:
        user_text = Body.strip() if Body else ""

        inputs = {
            "messages": [
                ("system", SYSTEM_PROMPT),
                ("user", user_text)
            ]
        }

        stream = graph.stream(inputs, stream_mode="updates")
        tool_called_name, final_response = parse_response(stream)

        if not final_response:
            final_response = (
                "I'm here to support you, but I couldn't generate a response just now."
            )

        return _twiml_message(final_response)

    except Exception:
        return _twiml_message(
            "I'm here for you, but something went wrong. Please try again."
        )

# --------------------------------------------------
# Run Server
# --------------------------------------------------
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )

