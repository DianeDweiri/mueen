SEVERITY_ORDER = ["منخفضة", "متوسطة", "عالية", "حرجة"]

BASE_SEVERITY = {
    "شظايا صواريخ": "عالية",
    "إثارة الذعر والفتنة": "متوسطة",
    "أخرى": "منخفضة",
    "سرقة/اقتحام": "متوسطة",
    "مشاجرة": "متوسطة",
    "تعاطي مخدرات": "متوسطة",
    "حادث سير": "عالية",
    "حريق": "عالية",
    "تهديد": "عالية",
    "تعنيف": "عالية",
    "طبي": "حرجة",
    "خطر على النفس": "حرجة",
    "بلاغ صامت": "حرجة",
    "غير واضح": "متوسطة",
    "جريمة قتل": "حرجة",
    "تحرش": "عالية",
    "انهيار": "حرجة",
    "غرق": "حرجة",
    "تسرب غاز": "عالية",
    "فيضان": "عالية",
    "تسمم": "عالية",
    "خطر مسلح": "حرجة",
}

ROUTING = {
    "شظايا صواريخ": ["الدفاع المدني", "الأمن العام"],
    "إثارة الذعر والفتنة": ["الأمن العام"],
    "حريق": ["الدفاع المدني"],
    "طبي": ["الإسعاف"],
    "حادث سير": ["الأمن العام"],
    "سرقة/اقتحام": ["الأمن العام"],
    "تهديد": ["الأمن العام"],
    "تعنيف": ["الأمن العام"],
    "مشاجرة": ["الأمن العام"],
    "تعاطي مخدرات": ["الأمن العام"],
    "خطر على النفس": ["يحدده المشغّل"],
    "بلاغ صامت": ["يحدده المشغّل"],
    "غير واضح": ["يحدده المشغّل"],
    "جريمة قتل": ["الأمن العام", "الإسعاف"],
    "تحرش": ["الأمن العام"],
    "أخرى": ["يحدده المشغّل"],
    "انهيار": ["الدفاع المدني", "الإسعاف"],
    "غرق": ["الإسعاف", "الدفاع المدني"],
    "تسرب غاز": ["الدفاع المدني"],
    "فيضان": ["الدفاع المدني"],
    "تسمم": ["الإسعاف"],
    "خطر مسلح": ["الأمن العام"],
}

ALWAYS_HUMAN_TYPES = {"خطر على النفس", "بلاغ صامت", "غير واضح", "تعنيف", "أخرى", "جريمة قتل", "تحرش"}

def raise_to(current, minimum):
    """Return the higher of two severities. Never lowers."""
    if SEVERITY_ORDER.index(minimum) > SEVERITY_ORDER.index(current):
        return minimum
    return current

def assess(case, previous_severity=None):
    reasons = []
    incident_type = case.get("type")
    if incident_type not in BASE_SEVERITY:
        incident_type = "أخرى"

    if incident_type == "سرقة/اقتحام" and case.get("in_danger"):
        incident_type = "تهديد"
        reasons.append("شخص داخل مكان في خطر: أُعيد التصنيف إلى تهديد")

    severity = BASE_SEVERITY[incident_type]

    if case.get("weapon"):
        severity = raise_to(severity, "حرجة")
        reasons.append("سلاح")

    if case.get("in_danger"):
        if incident_type == "حريق":
            severity = raise_to(severity, "حرجة")
            reasons.append("شخص عالق في حريق")
        else:
            severity = raise_to(severity, "عالية")
            reasons.append("المبلّغ في خطر")

    if case.get("suicide_flag"):
        severity = raise_to(severity, "حرجة")
        reasons.append("خطر انتحار")

    if case.get("injuries"):
        severity = raise_to(severity, "عالية")
        reasons.append("إصابات")

    if previous_severity in SEVERITY_ORDER:
        severity = raise_to(severity, previous_severity)

    needs_human = False
    if incident_type in ALWAYS_HUMAN_TYPES:
        needs_human = True
        reasons.append("نوع يحتاج مراجعة بشرية دائمًا")
    if case.get("unsure"):
        needs_human = True
        reasons.append("ثقة منخفضة")
    if case.get("suicide_flag"):
        needs_human = True

    agencies = list(ROUTING[incident_type])
    if case.get("injuries") and "الإسعاف" not in agencies and agencies != ["يحدده المشغّل"]:
        agencies.append("الإسعاف")

    return {
        "type": incident_type,
        "severity": severity,
        "agencies": agencies,
        "needs_human": needs_human,
        "reasons": reasons,
    }