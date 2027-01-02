"""One-day publication contract and honest presentation of historical records."""
from datetime import date,timedelta

def iso(value):
    try:return date.fromisoformat(value).isoformat()==value
    except (TypeError,ValueError):return False

def clean(journal,today):
    """Keep only picks actually issued for their own calendar day. Return rejects separately."""
    day=str(today); valid={}; rejected={}
    for key,items in (journal or {}).items():
        if not isinstance(items,list):continue
        for p in items:
            if not isinstance(p,dict):continue
            if iso(key) and key<=day and p.get("date")==key and p.get("issued",key)==key:
                valid.setdefault(key,[]).append(p)
            else:rejected.setdefault(key,[]).append(p)
    return valid,rejected

def public(journal,today):
    """Do not treat incomplete old stats as a loss or cancellation.
    Underlying pending records stay available for future settlement."""
    cutoff=str(today-timedelta(days=3))
    return {d:[{**p,"status":"unverified","pending_reason":p.get("pending_reason") or "Brak potwierdzonego wyniku lub statystyki. Aktualizacja nadal próbuje uzupełnić dane."}
               if p.get("status")=="pending" and d<=cutoff else p for p in xs]
            for d,xs in journal.items()}
