from linebot.models import MessageEvent, TextMessage, TextSendMessage, JoinEvent, LeaveEvent, MemberJoinedEvent, MemberLeftEvent
from utils.firestore import db, firestore
from getuserdata import save_user_profile
from datetime import datetime, timezone
from admin_handler import handle_admin_command

# 主入口，從 main 傳入 event + line_bot_api
def handle_group_message(event, line_bot_api):
    print(f"🔍 收到事件類型: {type(event)}")

    # ✅ 僅處理文字訊息
    if isinstance(event, MessageEvent) and isinstance(event.message, TextMessage):
        # 👉 先交給 admin handler 處理，若是管理員指令，直接回應
        admin_result = handle_admin_command(event, line_bot_api)
        if admin_result:
            return admin_result

        # 👉 不是管理員指令，轉交一般群組處理
        return handle_group_text(event, line_bot_api)

    return None

def handle_member_join(event):
    user_id = event.joined.members[0].user_id
    group_id = event.source.group_id
    trip_ref = db.collection("trips").where("groupId", "==", group_id).limit(1).get()
    if trip_ref:
        trip_doc = trip_ref[0].reference
        trip_doc.update({"groupMembers": firestore.ArrayUnion([user_id])})

def handle_member_leave(event):
    user_id = event.left.members[0].user_id
    group_id = event.source.group_id
    trip_ref = db.collection("trips").where("groupId", "==", group_id).limit(1).get()
    if trip_ref:
        trip_doc = trip_ref[0].reference
        trip_doc.update({"groupMembers": firestore.ArrayRemove([user_id])})

# 🔧 處理文字訊息的部分（主持人功能）
def handle_group_text(event, line_bot_api):
    group_id = event.source.group_id
    user_id = event.source.user_id
    message_text = event.message.text.strip()

    trip_docs = db.collection("trips").where("groupId", "==", group_id).limit(1).stream()
    trip_list = list(trip_docs)
    if not trip_list:
        return

    trip_ref = trip_list[0].reference
    trip_id = trip_ref.id
    trip_data = trip_list[0].to_dict()
    creator_id = trip_data.get("creatorUserId")
    pending_invites = trip_data.get("pendingPassengerInvites", [])
    selected_passengers = trip_data.get("selectedPassengers", [])

    # 🔹 主持人邀請乘客
    if user_id == creator_id and message_text.startswith("加入乘客名單"):
        if trip_data.get("status") == "departing":
            return event.reply_token, TextSendMessage(text="⛔ 準備發車中，乘客名單已鎖定")
        
        if trip_data.get("status") == "confirmed":
            return event.reply_token, TextSendMessage(text="🔒 此行程已鎖定，無法再修改乘客名單")
        
        if len(trip_data.get("selectedPassengers", [])) >= trip_data.get("passengerLimit", 99):
            return event.reply_token, TextSendMessage(text="⛔ 已達乘客人數上限，無法再邀請乘客")

        mention = getattr(event.message, "mention", None)
        if not mention or not mention.mentionees:
            return event.reply_token, TextSendMessage(text="請正確標註要邀請的對象")

        mentioned_user = mention.mentionees[0].user_id

        # 檢查是否已在已選乘客名單
        if mentioned_user in selected_passengers:
            name = get_display_name(mentioned_user)
            return event.reply_token, TextSendMessage(text=f"{name} 已經是乘客，無需再次邀請")
        
        # 檢查是否已在邀請中
        if any(entry["userId"] == mentioned_user for entry in pending_invites):
            name = get_display_name(mentioned_user)
            return event.reply_token, TextSendMessage(text=f"{name} 已在邀請中，請等待對方回覆")

        name = get_display_name(mentioned_user)

        trip_ref.update({
            "pendingPassengerInvites": firestore.ArrayUnion([{
                "userId": mentioned_user,
                "invitedAt": datetime.now(timezone.utc)
            }])
        })

        return event.reply_token, TextSendMessage(
            text=f"已邀請 {name} 加入乘客名單，輸入「確定」後即可進入，若不想進入請說「取消」"
        )

    # 🔹 被邀請者說「確定」
    if message_text == "確定":
        # 檢查人數上限（不允許新乘客進入名單）
        if len(trip_data.get("selectedPassengers", [])) >= trip_data.get("passengerLimit", 99):
            return event.reply_token, TextSendMessage(text="⚠️ 目前已達乘客上限，無法加入乘客名單")

        for entry in pending_invites:
            if entry["userId"] == user_id:
                if user_id not in selected_passengers:
                    trip_ref.update({
                        "selectedPassengers": firestore.ArrayUnion([user_id])
                    })
                trip_ref.update({
                    "pendingPassengerInvites": firestore.ArrayRemove([entry])
                })

                name = get_display_name(user_id)
                return event.reply_token, TextSendMessage(text=f"{name} 已確認加入乘客名單 ✅")

    # 🔹 被邀請者說「取消」
    if message_text == "取消":
        for entry in pending_invites:
            if entry["userId"] == user_id:
                trip_ref.update({
                    "pendingPassengerInvites": firestore.ArrayRemove([entry])
                })

                name = get_display_name(user_id)
                return event.reply_token, TextSendMessage(text=f"{name} 已取消加入乘客名單 ❌")

    # 🔹 主持人移除已選乘客
    if user_id == creator_id and message_text.startswith("移除乘客名單"):
        if trip_data.get("status") == "departing":
            return event.reply_token, TextSendMessage(text="⛔ 準備發車中，乘客名單已鎖定")
        
        if trip_data.get("status") == "confirmed":
            return event.reply_token, TextSendMessage(text="🔒 此行程已鎖定，無法再修改乘客名單")

        mention = getattr(event.message, "mention", None)
        if not mention or not mention.mentionees:
            return event.reply_token, TextSendMessage(text="請正確標註要移除的對象")

        mentioned_user = mention.mentionees[0].user_id

        if mentioned_user not in selected_passengers:
            return event.reply_token, TextSendMessage(text="該用戶尚未在乘客名單中")

        trip_ref.update({
            "selectedPassengers": firestore.ArrayRemove([mentioned_user])
        })

        name = get_display_name(mentioned_user)
        return event.reply_token, TextSendMessage(text=f"{name} 已被移出乘客名單 🚫")

    # 🔹 主持人取消邀請中乘客
    if user_id == creator_id and message_text.startswith("取消邀請乘客"):
        if trip_data.get("status") == "departing":
            return event.reply_token, TextSendMessage(text="⛔ 準備發車中，乘客名單已鎖定")
        
        if trip_data.get("status") == "confirmed":
            return event.reply_token, TextSendMessage(text="🔒 此行程已鎖定，無法再修改乘客名單")

        mention = getattr(event.message, "mention", None)
        if not mention or not mention.mentionees:
            return event.reply_token, TextSendMessage(text="請正確標註要取消邀請的對象")

        mentioned_user = mention.mentionees[0].user_id

        match = next((entry for entry in pending_invites if entry["userId"] == mentioned_user), None)
        if not match:
            return event.reply_token, TextSendMessage(text="該用戶不在邀請中名單內")

        trip_ref.update({
            "pendingPassengerInvites": firestore.ArrayRemove([match])
        })

        name = get_display_name(mentioned_user)
        return event.reply_token, TextSendMessage(text=f"{name} 的乘客邀請已取消 🛑")
    
    if user_id == creator_id and message_text == "準備發車":
        trip_ref.update({
            "status": "departing",
            "confirmedDeparture": [],
            "pendingPassengerInvites": []  # 清空邀請名單
        })
        return event.reply_token, TextSendMessage(text="🚐 進入準備發車狀態！請所有乘客輸入「確定發車」")

    if trip_data.get("status") == "departing" and message_text == "確定發車":
        if user_id in trip_data.get("selectedPassengers", []):
            if user_id in trip_data.get("confirmedDeparture", []):
                return event.reply_token, TextSendMessage(text="你已經確認過囉 ✅")
    
            trip_ref.update({
                "confirmedDeparture": firestore.ArrayUnion([user_id])
            })
    
            confirmed = set(trip_data.get("confirmedDeparture", [])) | {user_id}
            expected = set(trip_data.get("selectedPassengers", []))
            count_msg = f"{len(confirmed)} / {len(expected)} 位乘客已確認發車"
            
            if confirmed == expected:
                trip_ref.update({
                    "status": "confirmed"
                })
                
                group_docs = db.collection("groups").where("groupId", "==", group_id).limit(1).stream()
                group_list = list(group_docs)
                
                if group_list:
                    group_ref = group_list[0].reference
                    group_ref.update({"status": "locked"})
                
                for passenger_id in selected_passengers:
                    db.collection("users").document(passenger_id).update({
                        "orders.upcoming.passenger": firestore.ArrayUnion([trip_id])
                    })
                
                db.collection("users").document(creator_id).update({
                    "orders.upcoming.creator": firestore.ArrayUnion([trip_id])
                })
                        
                return event.reply_token, TextSendMessage(text=f"✅ 所有乘客都已確認！乘客名單已鎖定，可出發！\n{count_msg}")

    if user_id == creator_id and message_text == "取消發車":
        if trip_data.get("status") != "departing":
            return event.reply_token, TextSendMessage(text="⚠️ 目前並非準備發車狀態，無法取消")

        trip_ref.update({
            "status": "linked",
            "confirmedDeparture": firestore.DELETE_FIELD
        })
        return event.reply_token, TextSendMessage(text="🚫 已取消發車狀態，指令功能已解鎖")

    if message_text == "查詢行程資訊":
        trip_url = f"https://fanfan0412.github.io/liff-trip-page/trip.html?tripId={trip_id}"
        return event.reply_token, TextSendMessage(text=f"🔎 你的行程資訊：\n{trip_url}")
    
    if message_text == "指令清單":
        command_list = """
📋 指令清單：
    
👑【主持人限定】
・加入乘客名單 @對象
　→ 將指定乘客加入候選名單（待乘客回覆「確定」）
・移除乘客名單 @對象
　→ 從乘客名單或候選名單中移除對象
・準備發車
　→ 鎖定乘客名單，等待所有乘客「確定發車」
・取消發車
　→ 解除準備狀態，重新開放指令

🧍‍♂️【乘客使用】
・確定
　→ 回應主持人邀請，加入乘客名單（如未滿）
・取消
　→ 拒絕邀請或退出乘客名單
・確定發車
　→ 在主持人「準備發車」後，回覆此訊息完成確認

📦【所有人】
・查詢行程資訊
　→ 顯示行程網址
・指令清單
　→ 顯示這份說明
        """.strip()

    return event.reply_token, TextSendMessage(text=command_list)


    return None


def get_display_name(user_id):
    user_doc = db.collection("users").document(user_id).get()
    if user_doc.exists:
        return user_doc.to_dict().get("displayName", "使用者")
    else:
        save_user_profile(user_id)
        return db.collection("users").document(user_id).get().to_dict().get("displayName", "使用者")


# 處理主持人指令：加入乘客名單
def handle_add_passenger_command(event, line_bot_api):
    group_id = event.source.group_id
    user_id = event.source.user_id
    message_text = event.message.text.strip()

    # 找出 trip
    trip_docs = db.collection("trips").where("groupId", "==", group_id).limit(1).stream()
    trip_list = list(trip_docs)
    if not trip_list:
        return event.reply_token, TextSendMessage(text="❌ 查無對應行程")
    trip_doc = trip_list[0]
    trip = trip_doc.to_dict()

    # 確認是否主持人
    if user_id != trip.get("creatorUserId"):
        return

    # 解析標註對象
    if not event.message.mention or not event.message.mention.mentionees:
        return event.reply_token, TextSendMessage(text="❌ 請標註要邀請的乘客")

    mentioned_user = event.message.mention.mentionees[0].user_id
    try:
        profile = line_bot_api.get_group_member_profile(group_id, mentioned_user)
        name = profile.display_name
    except Exception as e:
        print("⚠️ 無法取得標註者資訊", e)
        name = "該用戶"

    # Firestore 中建立 pendingPassengerInvites 紀錄
    invite_doc = {
        "groupId": group_id,
        "tripId": trip_doc.id,
        "inviterId": user_id,
        "invitedId": mentioned_user,
        "status": "linked",
        "timestamp": firestore.SERVER_TIMESTAMP
    }
    db.collection("pendingPassengerInvites").add(invite_doc)

    # 回覆訊息
    reply_text = f"✅ 已邀請 {name} 加入乘客名單，輸入「確定」後即可進入。若不想進入請說「取消」"
    return event.reply_token, TextSendMessage(text=reply_text)