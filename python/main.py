from flask import Flask, request
from linebot import LineBotApi, WebhookHandler
from linebot.models import (
    MessageEvent, TextMessage,
    MemberJoinedEvent, MemberLeftEvent
)
from config import LINE_CHANNEL_ACCESS_TOKEN, LINE_CHANNEL_SECRET

from PM_handler import handle_private_message
from group_handler import (
    handle_group_message,
    handle_member_join,
    handle_member_leave
)

app = Flask(__name__)
line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)

# ✅ 處理群組與私訊文字訊息
@handler.add(MessageEvent, message=TextMessage)
def route_text_message(event):
    if event.source.type == "group":
        result = handle_group_message(event, line_bot_api)
        if result:
            reply_token, message = result
            line_bot_api.reply_message(reply_token, message)
    elif event.source.type == "user":
        handle_private_message(event, line_bot_api)

# ✅ 處理群組成員加入
@handler.add(MemberJoinedEvent)
def route_member_join(event):
    handle_member_join(event)

# ✅ 處理群組成員退出
@handler.add(MemberLeftEvent)
def route_member_leave(event):
    handle_member_leave(event)

# ✅ 接收 LINE webhook
@app.route("/callback", methods=["POST"])
def callback():
    signature = request.headers['X-Line-Signature']
    body = request.get_data(as_text=True)
    handler.handle(body, signature)
    return 'OK'

if __name__ == "__main__":
    app.run(port=5000)
