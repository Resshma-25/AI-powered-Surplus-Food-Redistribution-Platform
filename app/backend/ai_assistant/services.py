from fastapi import APIRouter, Depends
from auth import current, require_header
from db import Session
from .state import Question
from .tools import public_impact
from .graph import graph, identify, retrieve, respond

router=APIRouter(prefix="/api")


@router.get("/impact")
def impact():
    with Session() as db:
        return public_impact(db)


@router.post("/assistant", dependencies=[Depends(require_header)])
def assistant(body:Question,user=Depends(current)):
    state={"user":user,"query":body}
    if graph:
        state=graph.invoke(state)
    else:
        for node in (identify,retrieve,respond):
            state.update(node(state))
    return {key:state[key] for key in ("intent","answer","rows","assisted")}
