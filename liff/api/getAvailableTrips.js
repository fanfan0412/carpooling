// api/getAvailableTrips.js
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
      privateKey: process.env.FIREBASE_PRIVATE_KEY?.replace(/\\n/g, '\n')
    })
  });
}

const db = getFirestore();

export default async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, x-vercel-key");
  res.setHeader("Access-Control-Allow-Methods", "GET, OPTIONS");

  if (req.method === "OPTIONS") return res.status(200).end();
  if (req.method !== "GET") return res.status(405).send("Only GET allowed");

  try {
    const querySnapshot = await db
      .collection("trips")
      .where("status", "==", "linked")
      .orderBy("departureTime")
      .limit(50)
      .get();

    const tripList = [];

    for (const doc of querySnapshot.docs) {
      const data = doc.data();
      const userSnap = await db.collection("users").doc(data.creatorUserId).get();
      const displayName = userSnap.exists ? userSnap.data().displayName || "匿名" : "未知";

      tripList.push({
        id: doc.id,
        departureTime: data.departureTime,
        origin: data.origin,
        originCity: data.originCity,
        destination: data.destination,
        destinationCity: data.destinationCity,
        passengerLimit: data.passengerLimit,
        creatorName: displayName
      });
    }

    res.status(200).json(tripList);
  } catch (err) {
    console.error("取得可加入行程失敗：", err);
    res.status(500).send("伺服器錯誤");
  }
}
