import re
from firebase_admin import firestore
from linebot.models import TextSendMessage

db = firestore.client()

def handle_admin_command(event, line_bot_api):
    text = event.message.text.strip()
    user_id = event.source.user_id
    group_id = event.source.group_id

    print(f"👮 [admin_handler] 收到訊息：{text}")
    print(f"🧾 來自使用者：{user_id}, 群組：{group_id}")

    # ✅ 測試指令
    if text == "管理員測試":
        user_ref = db.collection("users").document(user_id)
        user_doc = user_ref.get()
        role = user_doc.to_dict().get("role") if user_doc.exists else "none"
        print(f"🧑‍💼 使用者身分：{role}")
        if role == "admin":
            return event.reply_token, TextSendMessage(text="管理員你好 👋")
        else:
            return event.reply_token, TextSendMessage(text="你不是管理員 ❌")

    # ✅ 創建新房間(邀請連結)
    match = re.match(r"^創建新房間(?:\((https://[^)]+)\)|\s*(https://\S+))$", text)
    if not match:
        print("⛔ 無匹配到創建指令格式")
        return None  # 不是管理員指令格式，跳過

    invite_link = match.group(1) or match.group(2)
    print(f"✅ 擷取到連結：{invite_link}")

    try:
        # 🔒 查詢身分
        user_ref = db.collection("users").document(user_id)
        user_doc = user_ref.get()

        if not user_doc.exists or user_doc.to_dict().get("role") != "admin":
            print("⛔ 非管理員身分")
            return event.reply_token, TextSendMessage(text="❌ 你不是管理員，無法建立群組。")

        # 🔍 檢查 group 是否存在
        group_ref = db.collection("groups").document(group_id)
        if group_ref.get().exists:
            print("⚠️ 群組已存在於資料庫")
            return event.reply_token, TextSendMessage(text="⚠️ 此群組已存在，不需重複建立。")
        
        # 🔄 自動配對 pending trip
        trips_query = db.collection("trips").where("status", "==", "pending").limit(1)
        trips = list(trips_query.stream())
        # ✅ 建立新房間資料
        group_ref.set({
            "inviteLink": invite_link,
            "createdAt": firestore.SERVER_TIMESTAMP,
            "createdBy": user_id,
            "status": "available"
        })
        
        if trips:
            trip_doc = trips[0]
            trip_ref = trip_doc.reference
            trip_data = trip_doc.to_dict()
        
            # 更新 trip 狀態與 groupId
            trip_ref.update({
                "groupId": group_id,
                "status": "linked"
            })
            
            group_ref.update({
                "status": "linked"
            })
        
            creator_id = trip_data.get("creatorUserId")
            if creator_id:
                line_bot_api.push_message(
                    creator_id,
                    TextSendMessage(text=f"🎉 你的行程已成功配對到新群組：{invite_link}")
                )
        
            print(f"✅ 已自動配對 trip {trip_doc.id} 到 group {group_id}")
        

        print("✅ 群組資料已成功寫入 Firestore")
        return event.reply_token, TextSendMessage(text="✅ 已成功登記此群組為可用房間！")

    except Exception as e:
        print(f"🔥 錯誤發生：{e}")
        return event.reply_token, TextSendMessage(text=f"❌ 建立群組時發生錯誤：{str(e)}")
