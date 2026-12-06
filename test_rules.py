from rules import assess

print(assess({"type": "سرقة/اقتحام", "unsure": False}))
print(assess({"type": "سرقة/اقتحام", "in_danger": True, "unsure": False}))
print(assess({"type": "سرقة/اقتحام", "unsure": False}, previous_severity="حرجة"))
print(assess({"type": "مشاجرة", "unsure": True}))
print(assess({"type": "حريق", "in_danger": True, "unsure": False}))
print(assess({"type": "مشاجرة", "weapon": True, "unsure": False}))