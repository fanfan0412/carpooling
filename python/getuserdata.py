from linebot import LineBotApi
from utils.firestore import db, firestore
import os
from config import LINE_CHANNEL_ACCESS_TOKEN, LINE_CHANNEL_SECRET

line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)


def save_user_profile(user_id: str, role = "user"):
    try:
        # 取得使用者個資
        profile = line_bot_api.get_profile(user_id)
        display_name = profile.display_name
        picture_url = profile.picture_url

        # 建立 Firestore 中的 users 文件
        user_doc = db.collection("users").document(user_id)
        user_doc.set({
            "displayName": display_name,
            "pictureUrl": picture_url,
            "role": role
        })

        print(f"✅ 已儲存：{display_name} ({user_id})")
        print(f"頭貼：{picture_url}")

    except Exception as e:
        print("❌ 無法取得使用者資訊或儲存：", e)

if __name__ == "__main__":
    # 🔽 測試用：請將這裡換成你想儲存的 userId
    test_user_id = "<USER_ID>"
    save_user_profile(test_user_id)
