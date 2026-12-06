import classifier

texts = [
    "رجعت ع البيت لقيت الباب مفتوح ومكسور وناقصين اغراض",
    "لقيت قفل باب المحل مكسور وكل اشي مبعثر جوا",
    "في حدا كاسر شباك السيارة وبسرق اشي منها",
    "اقتحموا المحل بالليل وسرقوا الصندوق",
]
for t in texts:
    p = classifier.predict(t)
    print(p["type"], round(p["confidence"], 2), "|", t)