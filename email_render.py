"""Builds the agency alert email (HTML + plain text) from a report row.
Styled like the Mu'een web app: blue header, soft cards, rounded corners."""
import html as _html
import os

_SEV = {
    "حرجة": "#8E1B14",
    "عالية": "#A63F00",
    "متوسطة": "#1F5F8F",
    "منخفضة": "#1E6B49",
}
_FONT = "Tahoma,'Segoe UI',Arial,Helvetica,sans-serif"
_BLUE = "#1F2350"
_SOFT = "#E9EBF6"
_BG = "#F6F7FB"
_TEXT = "#14172B"
_MUTED = "#4A5068"
_LINE = "#D5DAEC"
_BASE = os.getenv("PUBLIC_BASE_URL", "https://mueen.luminodejo.com").rstrip("/")
_LOGO = _BASE + "/static/logo.png"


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


def _title(t):
    return (
        '<tr><td style="padding:20px 24px 8px;">'
        f'<div style="border-right:4px solid {_BLUE};padding-right:10px;font-size:16px;'
        f'font-weight:bold;color:{_TEXT};">{t}</div></td></tr>'
    )


def _chip(label, value):
    hot = value == "نعم"
    bg = "#FFF0D9" if hot else _BG
    fg = "#8A4B00" if hot else _TEXT
    br = "#E8C48F" if hot else _LINE
    return (
        f'<td width="33%" align="center" style="background:{bg};border:1px solid {br};'
        f'border-radius:12px;padding:10px 6px;">'
        f'<div style="font-size:12px;color:{_MUTED};">{label}</div>'
        f'<div style="font-size:17px;font-weight:bold;color:{fg};margin-top:2px;">{_e(value)}</div></td>'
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
    color = _SEV.get(sev, _MUTED)
    kind = "تحديث على بلاغ سابق" if update else "بلاغ جديد، أُرسل بعد موافقة المشغّل"
    prefix = "[تجريبي] تحديث" if update else "[تجريبي]"
    subject = f"{prefix} {sev} | {typ} | بلاغ #{rid} | {agency}"

    if lat is None:
        loc_html = (f'<tr><td style="padding:4px 24px 16px;font-size:15px;color:{_MUTED};">'
                    'الموقع غير متوفر</td></tr>')
        loc_text = "الموقع: غير متوفر"
    else:
        osm = f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}"
        gmaps = f"https://www.google.com/maps?q={lat},{lon}"
        b1 = (f'display:inline-block;padding:11px 18px;margin:0 0 8px 8px;background:{_BLUE};'
              'color:#FFFFFF;text-decoration:none;border-radius:10px;font-size:14px;font-weight:bold;')
        b2 = (f'display:inline-block;padding:10px 18px;margin:0 0 8px 8px;background:#FFFFFF;'
              f'color:{_BLUE};border:1px solid {_BLUE};text-decoration:none;border-radius:10px;'
              'font-size:14px;font-weight:bold;')
        loc_html = (
            f'<tr><td style="padding:4px 24px 2px;font-size:15px;color:{_MUTED};">الإحداثيات: '
            f'<span dir="ltr" style="unicode-bidi:isolate;font-weight:bold;color:{_TEXT};">'
            f'{lat:.5f}, {lon:.5f}</span></td></tr>'
            '<tr><td style="padding:10px 24px 16px;">'
            f'<a href="{_e(osm)}" style="{b1}">الموقع على OpenStreetMap</a>'
            f'<a href="{_e(gmaps)}" style="{b2}">فتح في Google Maps</a></td></tr>'
        )
        loc_text = f"الموقع: {lat:.5f}, {lon:.5f}\nالخريطة: {osm}\nGoogle Maps: {gmaps}"

    quote = _e(text) if text.strip() else "لم يكتب المبلّغ نصاً (بلاغ صامت)"

    html = (
        '<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{_e(subject)}</title></head>'
        f'<body style="margin:0;padding:0;background:{_BG};">'
        f'<div style="display:none;max-height:0;overflow:hidden;opacity:0;">'
        f'{_e(sev)} | {_e(typ)} | {_e(summary)[:90]}</div>'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{_BG};padding:18px 8px;">'
        '<tr><td align="center">'
        f'<table role="presentation" width="640" cellpadding="0" cellspacing="0" dir="rtl" '
        f'style="max-width:640px;width:100%;background:#FFFFFF;border:1px solid {_LINE};border-radius:18px;'
        f'overflow:hidden;font-family:{_FONT};color:{_TEXT};text-align:right;">'
        # header
        f'<tr><td style="background:{_BLUE};padding:16px 24px;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>'
        '<td width="64" style="vertical-align:middle;">'
        '<div style="background:#FFFFFF;border-radius:12px;padding:6px;width:44px;height:44px;text-align:center;">'
        f'<img src="{_e(_LOGO)}" alt="معين" height="44" style="height:44px;width:auto;max-width:44px;display:block;margin:0 auto;border:0;">'
        '</div></td>'
        '<td style="vertical-align:middle;color:#FFFFFF;">'
        '<div style="font-size:22px;font-weight:bold;line-height:1.2;">معين</div>'
        '<div style="font-size:13px;opacity:.9;margin-top:2px;">نظام فرز بلاغات الطوارئ &middot; نسخة تجريبية</div>'
        '</td></tr></table></td></tr>'
        # kind band
        f'<tr><td style="background:{_SOFT};padding:10px 24px;font-size:13px;font-weight:bold;color:{_BLUE};">'
        f'{_e(kind)}</td></tr>'
        # severity card
        '<tr><td style="padding:20px 24px 6px;">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid {_LINE};'
        f'border-right:6px solid {color};border-radius:14px;"><tr><td style="padding:16px 18px;">'
        f'<span style="display:inline-block;background:{color};color:#FFFFFF;border-radius:999px;'
        f'padding:5px 16px;font-size:15px;font-weight:bold;">الخطورة: {_e(sev)}</span>'
        f'<div style="font-size:24px;font-weight:bold;margin-top:10px;color:{_TEXT};">{_e(typ)}</div>'
        f'<div style="font-size:14px;color:{_MUTED};margin-top:4px;">بلاغ رقم {_e(rid)} &middot; إلى: {_e(agency)}</div>'
        '</td></tr></table></td></tr>'
        + _title("ملخص الحالة") +
        f'<tr><td style="padding:2px 24px 10px;font-size:16px;line-height:1.9;">{_e(summary)}</td></tr>'
        + _title("الحقائق المؤكدة") +
        '<tr><td style="padding:0 20px 10px;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="4"><tr>'
        + _chip("إصابات", injuries) + _chip("سلاح", weapon) + _chip("المبلّغ في خطر", in_danger) +
        '</tr></table></td></tr>'
        + _title("الموقع") + loc_html
        + _title("ما كتبه المبلّغ") +
        f'<tr><td style="padding:2px 24px 22px;"><div style="background:{_BG};border-right:4px solid #B9BED2;'
        f'border-radius:10px;padding:12px 16px;font-size:15px;line-height:1.9;color:{_MUTED};">{quote}</div></td></tr>'
        # footer
        f'<tr><td style="background:{_BG};padding:16px 24px;font-size:12px;line-height:1.8;color:{_MUTED};'
        f'border-top:1px solid {_LINE};">'
        'رسالة تجريبية لصندوق اختبار، ولا توجد جهة حقيقية. أُرسلت بعد موافقة مشغّل بشري، '
        'ولا تغني عن الاتصال بأرقام الطوارئ الرسمية.<br>'
        f'<span style="color:{_BLUE};font-weight:bold;">معين</span> &middot; فريق Luminode</td></tr>'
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
