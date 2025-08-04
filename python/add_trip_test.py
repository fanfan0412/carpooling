from utils.firestore import db
from firebase_admin import firestore

trip_data = {
    "groupId": "<GROUP_ID>",
    "creatorUserId": "<USER_ID>",
    "origin": "台北市",
    "destination": "新竹市",
    "originDetail": "台北車站",
    "destinationDetail": "新竹高鐵站",
    "departureTime": "2025-06-21 18:00",
    "passengerLimit": 2,
    "groupMembers": ["<USER_ID>"],
    "selectedPassengers": [],
    "status": "pending",
    "createdAt": firestore.SERVER_TIMESTAMP
}

doc_ref = db.collection("trips").add(trip_data)
print("✅ 測試 trip 建立成功：", doc_ref)
