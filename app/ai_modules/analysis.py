from collections import Counter
from datetime import timedelta


def trends(items, today):
    days=Counter(i.created_at.date() for i in items)
    result={"categories":Counter(i.category for i in items),
            "areas":Counter(i.address for i in items).most_common(5),
            "hours":Counter((i.created_at+timedelta(hours=5,minutes=30)).hour for i in items),
            "weekdays":Counter(i.created_at.strftime("%A") for i in items)}
    if len(days)>=30 and len(items)>=100:
        try:
            from sklearn.ensemble import RandomForestRegressor
            dates=[today-timedelta(days=i) for i in range(min(365,(today-min(days)).days),0,-1)]
            model=RandomForestRegressor(n_estimators=40,random_state=12)
            model.fit([[day.weekday(),i] for i,day in enumerate(dates)],[days[day] for day in dates])
            result["forecast"]=round(float(model.predict([[(today.weekday()+1)%7,len(dates)+1]])[0]),1)
        except ImportError:
            pass
    return result
