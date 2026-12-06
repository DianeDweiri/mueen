from database import init_db
from tools import facility_nearest_find

init_db()
print(facility_nearest_find(32.55, 35.85))
print(facility_nearest_find(32.55, 35.85, agency="الدفاع المدني"))