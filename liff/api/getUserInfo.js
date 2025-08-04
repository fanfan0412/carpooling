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

  const { userId } = req.body;
  if (!userId) return res.status(400).send("Missing userId");

  try {
    // 讀取使用者主文件
    const userDoc = await db.collection("users").doc(userId).get();
    if (!userDoc.exists) return res.status(404).send("User not found");

    const userData = userDoc.data();
    const displayName = userData.displayName || "";
    const orderIds = userData.orders?.history || { creator: [], passenger: [] };

    // 讀取 seekingTrips 子集合
    const seekingTripsSnapshot = await db
      .collection("users")
      .doc(userId)
      .collection("seekingTrips")
      .orderBy("createdAt", "desc")
      .get();

    const seekingTrips = seekingTripsSnapshot.docs.map(doc => ({
      id: doc.id,
      ...doc.data()
    }));

    // 讀取歷史訂單（trips 資料）
    const allTripIds = [...(orderIds.creator || []), ...(orderIds.passenger || [])];
    const tripSnapshots = await Promise.all(
      allTripIds.map(id => db.collection("trips").doc(id).get())
    );

    const tripMap = {};
    tripSnapshots.forEach(snap => {
      if (snap.exists) tripMap[snap.id] = snap.data();
    });

    const history = {
      creator: (orderIds.creator || []).map(id => ({ id, ...tripMap[id] })).filter(t => t.id),
      passenger: (orderIds.passenger || []).map(id => ({ id, ...tripMap[id] })).filter(t => t.id)
    };

    // upcoming trips
    const upcomingIds = userData.orders?.upcoming || { creator: [], passenger: [] };
    const upcomingTripIds = [...(upcomingIds.creator || []), ...(upcomingIds.passenger || [])];
    const upcomingSnapshots = await Promise.all(
      upcomingTripIds.map(id => db.collection("trips").doc(id).get())
    );

    const upcomingMap = {};
    upcomingSnapshots.forEach(snap => {
      if (snap.exists) upcomingMap[snap.id] = snap.data();
    });

    const upcoming = {
      creator: (upcomingIds.creator || []).map(id => ({ id, ...upcomingMap[id] })).filter(t => t.id),
      passenger: (upcomingIds.passenger || []).map(id => ({ id, ...upcomingMap[id] })).filter(t => t.id)
    };

    res.status(200).json({ 
      displayName, 
      seekingTrips, 
      upcoming,
      history: userData.orders || { creator: [], passenger: [] } 
    });
  } catch (err) {
    console.error("getUserInfo error:", err);
    res.status(500).send("Internal error");
  }
}
