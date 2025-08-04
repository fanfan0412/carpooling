// api/summit.js
import admin from "firebase-admin";
import { getApps } from "firebase-admin/app";
import { getFirestore } from "firebase-admin/firestore";
import fetch from "node-fetch";
import { config } from "dotenv";

config();

if (!getApps().length) {
  admin.initializeApp({
  credential: admin.credential.cert({
    projectId: process.env.FIREBASE_PROJECT_ID,
    clientEmail: process.env.FIREBASE_CLIENT_EMAIL,
    privateKey: process.env.FIREBASE_PRIVATE_KEY?.replace(/\\n/g, '\n'),
  }),
});

}

const db = getFirestore();

export default async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, x-vercel-key");
  res.setHeader("Access-Control-Allow-Methods", "POST, OPTIONS");

  if (req.method === "OPTIONS") return res.status(200).end();
  if (req.method !== "POST") return res.status(405).send("Only POST allowed");
  if (req.headers['x-vercel-key'] !== process.env.APP_SECRET_KEY) {
    return res.status(403).send("Forbidden");
  }

  const payload = req.body;
  const formattedTime = payload.出發時間.replace("T", " ").slice(0, 16);


  try {
    //儲存至 Firestore + 配對 group
    const tripRef = db.collection("trips").doc();
    const tripData = {
      origin: payload.起點地址,
      destination: payload.終點地址,
      originName: payload.起點地名,
      destinationName: payload.終點地名,
      originCity: payload.起點縣市,
      destinationCity: payload.終點縣市,
      departureTime: formattedTime,
      passengerLimit: parseInt(payload.剩餘乘客數),
      createdAt: admin.firestore.FieldValue.serverTimestamp(),
      creatorUserId: payload.userId,
       status: "pending"
    };


    const groupSnap = await db.collection("groups")
      .where("status", "==", "available") // ✅ 查 status 欄位
      .orderBy("createdAt")
      .limit(1)
      .get(); 

    if (!groupSnap.empty) {
      const groupDoc = groupSnap.docs[0];
      const groupData = groupDoc.data();
      const sheetPayload = {
        起點縣市: payload.起點縣市,
        終點縣市: payload.終點縣市,
        起點地址: payload.起點地址,
        終點地址: payload.終點地址,
        起點地名: payload.起點地名,
        終點地名: payload.終點地名,
        出發時間: payload.出發時間,
        剩餘乘客數: payload.剩餘乘客數,
        userId: payload.userId || "",
        tripId: tripRef.id,
        groupLink: groupData?.inviteLink || "",
        status: "linked"
      };


      await fetch("https://script.google.com/macros/s/AKfycbxdP6Mtbf7KVYRQtjCCAOy9lgy2VBBL3SPhjTUrPFIyklaHi6OViky3-rXEnU_-l2pevA/exec", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(sheetPayload),
      });

      const groupId = groupDoc.id;
      tripData.groupId = groupId;
      await db.runTransaction(async tx => {
        tx.set(tripRef, tripData);
        tx.update(groupDoc.ref, { status: "linked" }); // ✅ 代表群組被配對了
        tx.update(tripRef, { status: "linked" }); // ✅ 代表行程已配對了
      });

      await db.collection("users").doc(payload.userId).set({
        orders: {
          creator: admin.firestore.FieldValue.arrayUnion(tripRef.id)
        }
      }, { merge: true });

      // Step 3: 發送 Line 訊息通知
    if (payload.userId) {
      const groupData = groupDoc.data();
      const msg = `🚗 車程已建立！
        出發時間：${tripData.departureTime}
        乘客數：${tripData.passengerLimit}
        起點：${tripData.origin}
        終點：${tripData.destination}
        群組連結：${groupData.inviteLink}`;
      await fetch("https://api.line.me/v2/bot/message/push", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${process.env.LINE_CHANNEL_ACCESS_TOKEN}`
        },
        body: JSON.stringify({
          to: payload.userId,
          messages: [{ type: "text", text: msg }]
        })
      });
    }
    } else {
      await tripRef.set(tripData);

      await db.collection("users").doc(payload.userId).set({
        orders: {
          creator: admin.firestore.FieldValue.arrayUnion(tripRef.id)
        }
      }, { merge: true });

      const sheetPayload = {
        起點縣市: payload.起點縣市,
        終點縣市: payload.終點縣市,
        起點地址: payload.起點地址,
        終點地址: payload.終點地址,
        起點地名: payload.起點地名,
        終點地名: payload.終點地名,
        出發時間: payload.出發時間,
        剩餘乘客數: payload.剩餘乘客數,
        userId: payload.userId || "",
        tripId: tripRef.id,
        groupLink: "",
        status: "pending",   // 預設尚未配對
        groupId: null 
      };

      const SHEET_WEBHOOK_URL = process.env.SHEET_WEBHOOK_URL;
      await fetch(SHEET_WEBHOOK_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(sheetPayload),
      });

      if (payload.userId) {
        const msg = `🚗 車程已建立！
          出發時間：${tripData.departureTime}
          乘客數：${tripData.passengerLimit}
          起點：${tripData.origin}
          終點：${tripData.destination}
          ⚠️ 目前沒有可用群組，請稍候等待配對。`;

        await fetch("https://api.line.me/v2/bot/message/push", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${process.env.LINE_CHANNEL_ACCESS_TOKEN}`
          },
          body: JSON.stringify({
            to: payload.userId,
            messages: [{ type: "text", text: msg }]
          })
        });
      }
}

    

    res.status(200).send("成功儲存到 Sheet + Firestore + 發送 Line 訊息");
  } catch (err) {
    console.error("處理錯誤：", err);
    res.status(500).send("儲存或通知過程發生錯誤");
  }
}
