# PM_handler.py
from linebot.models import MessageEvent, TextMessage, TextSendMessage, QuickReply, QuickReplyButton, MessageAction
from utils.city import normalize_city_name
from utils.sheet import trip_sheet, weather_sheet
from utils.user_state import user_state
from linebot import LineBotApi
from config import LINE_CHANNEL_ACCESS_TOKEN
line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)

def handle_private_message(event, line_bot_api):
    user_id = event.source.user_id
    text = event.message.text.strip()

    if user_id not in user_state:
        user_state[user_id] = {}

    state = user_state[user_id]

    if text == "查詢現有行程":
        state['step'] = 'awaiting_start'
        line_bot_api.reply_message(
            event.reply_token,
            TextSendMessage(
                text="請輸入起點縣市(其他請直接輸入)：",
                quick_reply=QuickReply(items=[
                    QuickReplyButton(action=MessageAction(label="台北", text="台北")),
                    QuickReplyButton(action=MessageAction(label="桃園", text="桃園")),
                    QuickReplyButton(action=MessageAction(label="台中", text="台中")),
                    QuickReplyButton(action=MessageAction(label="任意", text="任意"))
                ])
            )
        )

    elif state.get('step') == 'awaiting_start':
        state['start_city'] = text
        state['step'] = 'awaiting_end'
        line_bot_api.reply_message(
            event.reply_token,
            TextSendMessage(
                text="請輸入終點縣市(其他請直接輸入)：",
                quick_reply=QuickReply(items=[
                    QuickReplyButton(action=MessageAction(label="台北", text="台北")),
                    QuickReplyButton(action=MessageAction(label="台中", text="台中")),
                    QuickReplyButton(action=MessageAction(label="桃園", text="桃園")),
                    QuickReplyButton(action=MessageAction(label="任意", text="任意"))
                ])
            )
        )

    elif state.get('step') == 'awaiting_end':
        state['end_city'] = text
        state['step'] = None

        start = normalize_city_name(state.get('start_city').strip())
        end = normalize_city_name(state.get('end_city').strip())

        if start == "任意" and end == "任意":
            line_bot_api.reply_message(
                event.reply_token,
                TextSendMessage(text="❌ 起點與終點不能同時為「任意」，請重新輸入「查詢現有行程」開始查詢。")
            )
            return

        records = trip_sheet.get_all_records()
        matched = []
        for r in records:
            start_ok = (start == "任意" or r.get("起點縣市") == start)
            end_ok = (end == "任意" or r.get("終點縣市") == end)
            if start_ok and end_ok:
                matched.append(r)

        if not matched:
            reply = "查無符合的行程，請重新輸入「查詢現有行程」開始查詢。"
        else:
            reply = "找到以下行程：\n"
            for i, r in enumerate(matched[:7]):
                reply += f"\n[{i+1}]\n起點：{r['起點地名']}\n終點：{r['終點地名']}\n乘客數量：{r.get('乘客數量') or r.get('剩餘乘客數', '-')}\n時間：{r['出發時間']}\n"
                if r.get("群組連結"):
                    reply += f"群組連結：{r['群組連結']}\n"

        line_bot_api.reply_message(
            event.reply_token,
            TextSendMessage(text=reply)
        )

    else:
        if "今天天氣" in text:
            import datetime
            today = datetime.date.today().isoformat()
            records = weather_sheet.get_all_records()
            weather = next((r['天氣'] for r in records if r['日期'] == today), "找不到今天的天氣資料喔")
            line_bot_api.reply_message(
                event.reply_token,
                TextSendMessage(text=f"今天的天氣：{weather}")
            )
        else:
            line_bot_api.reply_message(
                event.reply_token,
                TextSendMessage(text="請輸入「今天天氣」或「查詢現有行程」")
            )
