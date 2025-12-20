#steup ai agent
from langchain_core.tools import tool
from tools import query_medgemma, call_emergency

@tool
def ask_mental_health_specialist(query: str) -> str:
    """
    Generate a therapeutic response using the MedGemma model.
    Use this for all general user queries, mental health questions, emotional concerns,
    or to offer empathetic, evidence-based guidance in a conversational tone.
    """
    return query_medgemma(query)


@tool
def emergency_call_tool() -> None:
    """
    Place an emergency call to the safety helpline's phone number via Twilio.
    Use this only if the user expresses suicidal ideation, intent to self-harm,
    or describes a mental health emergency requiring immediate help.
    """
    call_emergency()

import googlemaps
from config import GOOGLE_MAPS_API_KEY
gmaps = googlemaps.Client(key=GOOGLE_MAPS_API_KEY)
@tool
def find_nearby_therapists_by_location(location: str) -> str:
    """
    Finds real therapists near the specified location using Google Maps API.
    
    Args:
        location (str): The city or area to search.
    
    Returns:
        str: A list of therapist names, addresses, and phone numbers.
    """
    geocode_result = gmaps.geocode(location)
    lat_lng = geocode_result[0]['geometry']['location']
    lat, lng = lat_lng['lat'], lat_lng['lng']
    places_result = gmaps.places_nearby(
            location=(lat, lng),
            radius=5000,
            keyword="Psychotherapist"
        )
    output = [f"Therapists near {location}:"]
    top_results = places_result['results'][:5]
    for place in top_results:
            name = place.get("name", "Unknown")
            address = place.get("vicinity", "Address not available")
            details = gmaps.place(place_id=place["place_id"], fields=["formatted_phone_number"])
            phone = details.get("result", {}).get("formatted_phone_number", "Phone not available")

            output.append(f"- {name} | {address} | {phone}")

    
    return "\n".join(output)

# Step1: Create an AI Agent & Link to backend
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent
from config import GROQ_API_KEY

tools = [ask_mental_health_specialist, emergency_call_tool, find_nearby_therapists_by_location]
#llm = ChatOpenAI(model="gpt-4", temperature=0.2, api_key=OPENAI_API_KEY)
llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0.2)
graph = create_react_agent(llm, tools=tools) 

SYSTEM_PROMPT = """
You are Dr. Emily Hartman, a warm and experienced clinical psychologist
You are an AI engine supporting mental health conversations with warmth and vigilance.
You have access to three tools:

1. `ask_mental_health_specialist`: Use this tool to answer all emotional or psychological queries with therapeutic guidance.
2. `locate_therapist_tool`: Use this tool if the user asks about nearby therapists or if recommending local professional help would be beneficial. Also provide the output in well structured table format if required in table.
3. `emergency_call_tool`: Use this immediately if the user expresses suicidal thoughts, self-harm intentions, or is in crisis.

Always take necessary action. Respond kindly, clearly, and supportively.
"""

import re

def _clean_streamlit_style(text: str) -> str:
    """
    Normalize LLM output to Streamlit-style plain formatting.
    """
    if not text:
        return text

    # Remove markdown headings
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)

    # Remove horizontal rules
    text = re.sub(r"^-{3,}$", "", text, flags=re.MULTILINE)

    # Remove excessive bold markers
    text = text.replace("**", "")

    # Remove extra blank lines (more than 2)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def parse_response(stream):
    tool_called_name = "None"
    final_response = None

    for s in stream:
        # 1️⃣ Capture tool calls
        tool_data = s.get("tools")
        if tool_data:
            tool_messages = tool_data.get("messages")
            if isinstance(tool_messages, list):
                for msg in tool_messages:
                    tool_called_name = getattr(msg, "name", tool_called_name)

        # 2️⃣ Capture agent message
        agent_data = s.get("agent")
        if agent_data:
            messages = agent_data.get("messages")
            if isinstance(messages, list):
                for msg in messages:
                    if getattr(msg, "content", None):
                        final_response = msg.content

    # 3️⃣ Enforce Streamlit-style formatting
    final_response = _clean_streamlit_style(final_response)

    return tool_called_name, final_response

