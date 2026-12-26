from math import radians, sin, cos, asin, sqrt
from typing import TypedDict


def distance(a,b):
    coords=(a.latitude,a.longitude,b.latitude,b.longitude)
    if None in coords:
        return None
    x,y,u,v=map(lambda c:radians(float(c)),coords)
    return round(12742*asin(sqrt(min(1,sin((u-x)/2)**2+cos(x)*cos(u)*sin((v-y)/2)**2))),1)


class Ranking(TypedDict):
    candidates:list
    matches:list


def score(state):
    result=[]
    for entry in state["candidates"]:
        if not entry["available"]:
            continue
        km=entry["km"]
        reasons=[entry["detail"],"available"]
        points=0 if km is None else 50/(1+km/10)
        if km is not None:
            reasons.append(f"{km} km away")
        if entry["area"]:
            reasons.append("service area match")
            points+=20
        if entry.get("category"):
            reasons.append("category match")
            points+=30
        result.append(dict(name=entry["name"],score=points,reason=" · ".join(reasons)))
    return {"matches":result}


def sort_matches(state):
    return {"matches":sorted(state["matches"],key=lambda x:-x["score"])[:4]}


def recommend(candidates):
    state={"candidates":candidates}
    try:
        from langgraph.graph import StateGraph, START, END
        graph=StateGraph(Ranking)
        graph.add_node("score",score)
        graph.add_node("rank",sort_matches)
        graph.add_edge(START,"score")
        graph.add_edge("score","rank")
        graph.add_edge("rank",END)
        return graph.compile().invoke(state)["matches"]
    except ImportError:
        return sort_matches(score(state))["matches"]
