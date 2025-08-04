import admin from "firebase-admin";
import { getApps } from "firebase-admin/app";
import { getFirestore } from "firebase-admin/firestore";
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

  const { startTime, passengerCount, origin, destination, userId } = req.body;

  try {
    // 確保使用者 document 存在
    await db.collection("users").doc(userId).set({}, { merge: true });

    // 改用子集合存放尋找中行程
    const seekingRef = db.collection("users").doc(userId).collection("seekingTrips");
    await seekingRef.add({
      origin,
      destination,
      startTime: startTime.replace("T", " ").slice(0, 16),
      passengerCount: parseInt(passengerCount),
      createdAt: admin.firestore.FieldValue.serverTimestamp() // 正確紀錄伺服器時間
    });

    res.status(200).send("成功新增到乘客行程子集合");
  } catch (err) {
    console.error("儲存乘客搜尋資料失敗", err);
    res.status(500).send("儲存失敗");
  }
}
