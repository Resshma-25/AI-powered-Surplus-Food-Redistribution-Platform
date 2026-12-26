import logging
import re
from fastapi import HTTPException
from sqlalchemy import select
from db import Session, settings
from models import Organization
from . import tools
from .state import State
from .prompts import OPENINGS, prompt

logger = logging.getLogger("foodrescue.assistant")
TOOLS = {
    "matching": (tools.find_suitable_ngos, {"ADMIN","FOOD_PROVIDER"}),
    "nearby": (tools.get_nearby_donations, {"NGO"}),
    "expiry": (tools.get_expiring_donations, {"ADMIN","FOOD_PROVIDER","NGO","VOLUNTEER"}),
    "impact": (tools.get_monthly_impact, {"ADMIN","FOOD_PROVIDER","NGO","VOLUNTEER"}),
    "volunteers": (tools.get_available_volunteers, {"ADMIN","FOOD_PROVIDER"}),
}


def identify(state: State):
    query=state["query"]
    question=query.question.lower()
    match=re.search(r"(?:#|donation\s+)(\d+)",question)
    if match:
        value=int(match[1])
        if not 1 <= value <= 2147483647:
            raise HTTPException(422,"Use a valid donation number.")
        query=query.model_copy(update={"donation_id":value})
    for intent,pattern in [("volunteers","volunteer|driver"),("expiry","expir|deadline|due soon|urgent"),
                           ("nearby","near|location|around|local"),("matching","ngo|match|suitable"),
                           ("impact","meal|month|impact|distributed")]:
        if re.search(pattern,question):
            return {"intent":intent,"query":query}
    raise HTTPException(422,"Try a suggested question about donations, deadlines, volunteers or meals.")


def retrieve(state: State):
    user, intent = state["user"], state["intent"]
    function,roles=TOOLS[intent]
    if user.role not in roles:
        raise HTTPException(403,"That question is outside your account permissions.")
    with Session() as db:
        if user.role in ("FOOD_PROVIDER","NGO") and intent!="impact":
            status=db.scalar(select(Organization.status).where(Organization.owner_id==user.id))
            if status!="APPROVED":
                raise HTTPException(403,"Organization approval is required for this search.")
        summary,rows=function(db,user,state["query"].donation_id)
    logger.info("assistant tool=%s role=%s rows=%d",function.__name__,user.role,len(rows))
    return {"summary":summary,"rows":rows}


def gemini(intent,has_rows):
    from google import genai
    with genai.Client(api_key=settings.gemini_api_key.get_secret_value(),http_options={"timeout":8000}) as client:
        return client.models.generate_content(model=settings.gemini_model,
            contents=prompt(intent,has_rows)).text.strip()


def respond(state: State):
    intent=state["intent"]
    if settings.gemini_api_key.get_secret_value():
        try:
            template=gemini(intent,bool(state["rows"]))
            if template in [opening+" {result}" for opening in OPENINGS[intent]]:
                return {"answer":template.replace("{result}",state["summary"]),"assisted":True}
        except Exception:
            logger.warning("Assistant model unavailable. Using database summary.")
    return {"answer":state["summary"],"assisted":False}


try:
    from langgraph.graph import StateGraph, START, END
except ImportError:
    graph=None
else:
    builder=StateGraph(State)
    builder.add_node("identify",identify)
    builder.add_node("retrieve",retrieve)
    builder.add_node("respond",respond)
    builder.add_edge(START,"identify")
    builder.add_edge("identify","retrieve")
    builder.add_edge("retrieve","respond")
    builder.add_edge("respond",END)
    graph=builder.compile()
