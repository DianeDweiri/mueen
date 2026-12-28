"""Builds the agency alert email (HTML + plain text) from a report row."""
import html as _html

_SEV = {
    "حرجة": "#8E1B14",
    "عالية": "#A63F00",
    "متوسطة": "#1F5F8F",
    "منخفضة": "#1E6B49",
}
_FONT = "Tahoma,Arial,Helvetica,sans-serif"


def _g(r, key, default=None):
    try:
        v = r[key]
    except (KeyError, IndexError):
        return default
    return default if v is None else v


def _e(v):
    return _html.escape(str(v), quote=True)


def _yn(v):
    if v is None or v == "":
        return "غير معروف"
    s = str(v).strip().lower()
    if s in ("1", "true"):
        return "نعم"
    if s in ("0", "false"):
        return "لا"
    return str(v)


def _coords(r):
    try:
        return float(r["latitude"]), float(r["longitude"])
    except Exception:
        return None, None


def _row(label, value_html):
    return (
        '<tr>'
        '<td style="padding:9px 14px;background:#F4F5FA;border-bottom:1px solid #DDE0EC;'
        'width:38%;font-size:14px;color:#4A5068;">' + label + '</td>'
        '<td style="padding:9px 14px;border-bottom:1px solid #DDE0EC;font-size:15px;'
        'font-weight:bold;color:#14172B;">' + value_html + '</td>'
        '</tr>'
    )


def _section(title):
    return (
        '<tr><td style="padding:18px 20px 6px;font-size:16px;font-weight:bold;'
        'color:#27234D;">' + title + '</td></tr>'
    )


def render(r, agency, update=False):
    rid = _g(r, "id", "")
    typ = _g(r, "incident_type", "غير محدد")
    sev = _g(r, "severity", "غير محددة")
    summary = _g(r, "summary", "") or "لا يوجد ملخص"
    text = _g(r, "text", "") or ""
    injuries = _yn(_g(r, "injuries"))
    weapon = _yn(_g(r, "weapon"))
    in_danger = _yn(_g(r, "in_danger"))
    lat, lon = _coords(r)
    color = _SEV.get(sev, "#4A5068")
    kind = "تحديث على بلاغ سابق" if update else "بلاغ جديد، أُرسل بعد موافقة المشغّل"
    prefix = "[تجريبي] تحديث" if update else "[تجريبي]"
    subject = f"{prefix} {sev} | {typ} | بلاغ #{rid} | {agency}"

    if lat is None:
        loc_html = '<tr><td style="padding:6px 20px 14px;font-size:15px;">الموقع غير متوفر</td></tr>'
        loc_text = "الموقع: غير متوفر"
    else:
        osm = f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}"
        gmaps = f"https://www.google.com/maps?q={lat},{lon}"
        btn = ('display:inline-block;padding:10px 16px;margin:0 0 8px 8px;background:#1747B8;'
               'color:#FFFFFF;text-decoration:none;border-radius:8px;font-size:14px;font-weight:bold;')
        loc_html = (
            '<tr><td style="padding:6px 20px 4px;font-size:15px;">الإحداثيات: '
            f'<span dir="ltr" style="unicode-bidi:isolate;font-weight:bold;">{lat:.5f}, {lon:.5f}</span></td></tr>'
            '<tr><td style="padding:8px 20px 14px;">'
            f'<a href="{_e(osm)}" style="{btn}">فتح الموقع على OpenStreetMap</a>'
            f'<a href="{_e(gmaps)}" style="{btn}">فتح في Google Maps</a>'
            '</td></tr>'
        )
        loc_text = f"الموقع: {lat:.5f}, {lon:.5f}\nالخريطة: {osm}\nGoogle Maps: {gmaps}"

    quote = _e(text) if text.strip() else "لم يكتب المبلّغ نصاً (بلاغ صامت)"

    html = (
        '<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{_e(subject)}</title></head>'
        '<body style="margin:0;padding:0;background:#EEF0F5;">'
        f'<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{_e(sev)} | {_e(typ)} | {_e(summary)[:90]}</div>'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#EEF0F5;padding:16px 8px;">'
        '<tr><td align="center">'
        f'<table role="presentation" width="640" cellpadding="0" cellspacing="0" dir="rtl" '
        f'style="max-width:640px;width:100%;background:#FFFFFF;border-radius:12px;overflow:hidden;'
        f'font-family:{_FONT};color:#14172B;text-align:right;">'
        '<tr><td style="background:#27234D;color:#FFFFFF;padding:14px 20px;font-size:15px;">'
        'معين &middot; نظام فرز بلاغات الطوارئ (نسخة تجريبية)</td></tr>'
        f'<tr><td style="background:{color};color:#FFFFFF;padding:18px 20px;">'
        f'<div style="font-size:13px;">{_e(kind)}</div>'
        f'<div style="font-size:26px;font-weight:bold;margin-top:2px;">الخطورة: {_e(sev)}</div>'
        f'<div style="font-size:16px;margin-top:4px;">{_e(typ)} &middot; بلاغ رقم {_e(rid)}</div>'
        f'<div style="font-size:13px;margin-top:6px;">إلى: {_e(agency)}</div>'
        '</td></tr>'
        + _section("ملخص الحالة") +
        f'<tr><td style="padding:4px 20px 14px;font-size:16px;line-height:1.8;">{_e(summary)}</td></tr>'
        + _section("الحقائق المؤكدة") +
        '<tr><td style="padding:0 20px 8px;"><table role="presentation" width="100%" cellpadding="0" '
        'cellspacing="0" style="border:1px solid #DDE0EC;border-radius:8px;border-collapse:separate;overflow:hidden;">'
        + _row("إصابات", _e(injuries)) + _row("سلاح", _e(weapon)) + _row("المبلّغ في خطر", _e(in_danger)) +
        '</table></td></tr>'
        + _section("الموقع") + loc_html
        + _section("ما كتبه المبلّغ") +
        f'<tr><td style="padding:4px 20px 18px;font-size:15px;line-height:1.8;color:#4A5068;">{quote}</td></tr>'
        '<tr><td style="background:#F4F5FA;padding:14px 20px;font-size:12px;line-height:1.7;color:#4A5068;'
        'border-top:1px solid #DDE0EC;">'
        'رسالة تجريبية لصندوق اختبار، ولا توجد جهة حقيقية. أُرسلت بعد موافقة مشغّل بشري، '
        'ولا تغني عن الاتصال بأرقام الطوارئ الرسمية.</td></tr>'
        '</table></td></tr></table></body></html>'
    )

    lines = [
        "رسالة تجريبية من نظام معين (لا توجد جهة حقيقية)",
        kind, "",
        f"الجهة: {agency}",
        f"رقم البلاغ: {rid}",
        f"النوع: {typ}",
        f"الخطورة: {sev}", "",
        f"الملخص: {summary}", "",
        f"إصابات: {injuries}",
        f"سلاح: {weapon}",
        f"المبلّغ في خطر: {in_danger}", "",
        loc_text, "",
        "ما كتبه المبلّغ: " + (text.strip() or "لم يكتب المبلّغ نصاً (بلاغ صامت)"),
    ]
    return subject, html, "\n".join(lines)
