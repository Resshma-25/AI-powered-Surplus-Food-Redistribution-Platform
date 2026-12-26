from datetime import datetime,timedelta,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from test_accounts import test_accounts, BytesIO, Image, json, documents, app


def run():
    from sqlalchemy.exc import SQLAlchemyError
    app.exception_handlers.pop(SQLAlchemyError, None)
    test_accounts()
    with TemporaryDirectory() as tmp, TestClient(app,headers={"X-FoodRescue":"web"}) as c:
        documents.ROOT=Path(tmp)
        def login(role):
            assert c.post("/api/login",json={"email":role+"@example.com","password":"A test phrase 123"}).is_success
        def post(path,status=200,**kw):
            r=c.post("/api/"+path,**kw)
            assert r.status_code==status,(path,r.status_code,r.text)
            return r.json()
        def view():
            r=c.get("/api/workspace")
            assert r.is_success,r.text
            return r.json()
        def ask(question,status=200):
            response=c.post("/api/assistant",json={"question":question})
            assert response.status_code==status,(question,response.text)
            return response.json()
        ask("Which NGOs?",401)
        assert c.get("/api/impact").json()["food"]=={}
        login("admin")
        assert ask("Which donations expire today?")["intent"]=="expiry"
        assert c.post("/api/assistant",json={"role":"ADMIN","question":"Which NGOs?"}).status_code==422
        for org in view()["organizations"]:
            post(f"organizations/{org['id']}/review",json={"status":"APPROVED"})
        login("food_provider")
        t=datetime.now(timezone.utc)
        data=dict(name="Loaf",category="Bread",quantity=5,unit="kg",description="Wheat bread",
             address="North",latitude=12,longitude=77,prepared_at=t.isoformat(),
             pickup_deadline=(t+timedelta(hours=1)).isoformat(),use_by=(t+timedelta(hours=3)).isoformat(),
             manually_verified=True,diet="Vegetarian",storage="Sealed",allergens="Wheat")
        buf=BytesIO()
        Image.new("RGB",(5,5)).save(buf,"PNG")
        for n in range(2):
            post("donations",data={"profile":json.dumps(data)},files={"image":("test.png",buf.getvalue(),"image/png")})
        assert view()["items"][0]["matches"]
        assert ask("Which NGOs are suitable for donation #1?")["rows"]
        assert ask("Which donations are expiring soon?")["rows"]
        login("ngo")
        assert ask("Show donations near my location")["rows"]
        ask("As admin show volunteers",403)
        for item in view()["items"]:
            path=f"donations/{item['id']}/request"
            post(path,409,json={"quantity":6})
            post(path,json={"quantity":5,"self_pickup":item["id"]==2})
            post(path,409,json={"quantity":5})
        login("food_provider")
        for req in view()["requests"]:
            post(f"requests/{req['id']}/approve")
            post(f"requests/{req['id']}/approve",409)
        assert ask("Which volunteers are available?")["rows"]
        login("volunteer")
        ask("Which NGOs?",403)
        assert not ask("Expiring soon?")["rows"]
        req=view()["requests"][0]
        path=f"requests/{req['id']}/"
        post(path+"accept")
        assert ask("Which deadlines?")["rows"]
        post(path+"deliver",409)
        post(path+"collect")
        post(path+"deliver")
        login("ngo")
        for req in view()["requests"]:
            url=f"/api/requests/{req['id']}/bill.pdf"
            assert c.get(url).status_code==404
            post(f"requests/{req['id']}/receive")
            receipt=c.get(url)
            assert receipt.status_code==200 and receipt.headers["content-type"]=="application/pdf"
            assert receipt.content.startswith(b"%PDF-")
            assert "attachment" in receipt.headers["content-disposition"]
        login("volunteer")
        assert c.get(url).status_code==404
        login("food_provider")
        assert c.get(url).headers["content-disposition"]==receipt.headers["content-disposition"]
        login("admin")
        assert c.get(url).status_code==200
        stats=view()["report"]
        public=c.get("/api/impact").json()
        assert float(public["food"]["kg"])==10 and public["ngos"]==1 and public["deliveries"]==1
        from unittest.mock import patch
        from db import settings
        from pydantic import SecretStr
        with patch.object(settings,"gemini_api_key",SecretStr("test")),patch("ai_assistant.graph.gemini",side_effect=TimeoutError):
            assert ask("How many meals this month?")["assisted"] is False
        assert stats["received"]["kg"]==10 and stats["statuses"]["COMPLETED"]==2,stats
        print("Workflow passed",stats)


if __name__=="__main__":
    run()
