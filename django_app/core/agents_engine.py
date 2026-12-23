"""Rule engine for the agents. Pure Python, no database and no language model.
Every function takes plain rows and returns (findings, proposals).
A proposal is only a suggestion: nothing changes until a person approves it."""
from datetime import timedelta

# tool -> roles whose own data scope may feed it
TOOLS = {
    "guide": ("beneficiary", "reviewer", "org", "admin"),
    "my_requests": ("beneficiary",),
    "review_queue": ("reviewer", "admin"),
    "stock_check": ("org", "admin"),
    "delivery_watch": ("reviewer", "org", "admin"),
    "report": ("reviewer", "org", "admin"),
    "data_quality": ("reviewer", "admin"),
    "region_balance": ("reviewer", "admin"),
}

GUIDE = {
    "beneficiary": ["من صفحة «طلب مساعدة» اختر الصنف والكمية.", "اكتب وصف الحاجة ووسيلة تواصل.",
                    "تابع حالة طلبك في «الطلبات». يمكنك الاعتراض مرة واحدة إذا رُفض."],
    "reviewer": ["راجع الطلبات قيد المراجعة في منطقتك.", "الموافقة تحجز من مخزون منظمة موثقة.",
                 "أكّد التسليم أو سجّل تعذره."],
    "org": ["سجّل استلام المخزون.", "أرسل التخصيصات المحجوزة.", "اشطب التالف مع ذكر السبب."],
    "admin": ["سجّل المنظمات ووثّقها.", "أنشئ المستخدمين.", "حدّد مراكز المناطق للخريطة."],
}

NEXT = {"submitted": "ينتظر قرار المراجع.", "approved": "مقبول، وينتظر الإرسال أو تأكيد التسليم.",
        "rejected": "مرفوض. يمكنك الاعتراض مرة واحدة.", "cancelled": "ملغى.", "closed": "مغلق."}

def allowed(tools, role):
    """Permissions are the intersection of the agent's tools and the caller's role."""
    return [t for t in tools if role in TOOLS.get(t, ())]

def finding(level, text, **ref):
    return {"level": level, "text": text, **ref}

def proposal(action, target, region, reason):
    return {"action": action, "target": target, "region": region, "reason": reason}

def guide(role):
    return [finding("info", line) for line in GUIDE.get(role, [])], []

def my_requests(rows):
    return [finding("info", f"الطلب {r['id']}: {NEXT.get(r['status'], r['status'])}", request=r["id"]) for r in rows], []

def review_queue(rows, stock, today, may_propose):
    """rows: submitted requests, oldest first. stock: {(region, category): units}."""
    out, props, left = [], [], dict(stock)
    for r in rows:
        key, days = (r["region"], r["category"]), (today - r["created"]).days
        missing = [label for field, label in (("description", "وصف الحاجة"), ("contact", "وسيلة التواصل")) if not r[field]]
        if missing:
            out.append(finding("warn", f"الطلب {r['id']}: ينقصه {' و'.join(missing)}.", request=r["id"]))
        have = left.get(key, 0)
        if have < r["quantity"]:
            out.append(finding("warn", f"الطلب {r['id']} (منذ {days} يوم): المخزون {have} والمطلوب {r['quantity']}.", request=r["id"]))
        else:
            left[key] = have - r["quantity"]
            out.append(finding("info", f"الطلب {r['id']} (منذ {days} يوم): المخزون يكفيه.", request=r["id"]))
            if may_propose and not missing:
                props.append(proposal("approve", r["id"], r["region"],
                             f"قاعدة: البيانات مكتملة والمخزون يكفي. القرار لك. الانتظار {days} يوم."))
    return out, props

def stock_check(rows, today, horizon=14):
    out = []
    for r in rows:
        if not r["available"]:
            continue
        if r["expires"] and r["expires"] < today:
            out.append(finding("bad", f"المخزون {r['id']}: {r['available']} وحدة منتهية الصلاحية، راجع شطبها.", stock=r["id"]))
        elif r["expires"] and r["expires"] <= today + timedelta(days=horizon):
            out.append(finding("warn", f"المخزون {r['id']}: {r['available']} وحدة تنتهي في {r['expires']}.", stock=r["id"]))
    return out, []

def delivery_watch(rows, today, may_propose):
    out, props = [], []
    for r in rows:
        if r["status"] == "failed":
            out.append(finding("bad", f"التخصيص {r['id']}: تعذر التسليم وينتظر تأكيد الإرجاع.", allocation=r["id"]))
        elif r["status"] == "dispatched":
            out.append(finding("info", f"التخصيص {r['id']}: مُرسل وينتظر تأكيد التسليم.", allocation=r["id"]))
        elif r["status"] == "reserved" and r["expires"] and r["expires"] < today:
            out.append(finding("bad", f"التخصيص {r['id']}: محجوز من مخزون منتهي.", allocation=r["id"]))
            if may_propose:
                props.append(proposal("release", r["id"], r["region"], "قاعدة: لا يمكن إرسال مخزون منتهي الصلاحية."))
    return out, props

def report(requests, allocations):
    """requests/allocations: {status: count}."""
    return [finding("info", f"{title} - {status}: {n}") for title, counts in
            (("الطلبات", requests), ("التخصيصات", allocations)) for status, n in sorted(counts.items())], []

def data_quality(no_contact, unmapped, unverified):
    out = [finding("warn", f"الطلب {i}: بلا وسيلة تواصل.", request=i) for i in no_contact]
    out += [finding("warn", f"المنطقة «{n}»: بلا إحداثيات، فلن تظهر على الخريطة.") for n in unmapped]
    out += [finding("warn", f"المنظمة {i}: غير موثقة ولديها مخزون لا يمكن تخصيصه.") for i in unverified]
    return out, []

def region_balance(demand, supply, mapped):
    """demand/supply: {(region, category): units}. Advice only: nothing is moved."""
    out = []
    for region, category in sorted(set(demand) | set(supply)):
        gap = supply.get((region, category), 0) - demand.get((region, category), 0)
        if gap:
            where = "" if region in mapped else " (بلا موقع على الخريطة)"
            word = "فائض" if gap > 0 else "نقص"
            out.append(finding("info" if gap > 0 else "warn", f"{region}{where} - {category}: {word} {abs(gap)} وحدة.", region=region))
    for (region, category), units in sorted(demand.items()):
        if units > supply.get((region, category), 0):
            donors = sorted(r for (r, c), n in supply.items() if c == category and r != region and n > demand.get((r, c), 0))
            if donors:
                out.append(finding("info", f"للتنسيق: {category} متوفر بفائض في {'، '.join(donors)} وناقص في {region}. النقل قرار بشري.", region=region))
    return out, []
