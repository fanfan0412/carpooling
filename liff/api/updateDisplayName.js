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

  const { userId, newDisplayName } = req.body;

  if (!userId || !newDisplayName) {
    return res.status(400).send("缺少 userId 或 newDisplayName");
  }

  try {
    await db.collection("users").doc(userId).set({
      displayName: newDisplayName
    }, { merge: true });

    res.status(200).send("更新成功");
  } catch (err) {
    console.error("更新 displayName 失敗", err);
    res.status(500).send("更新失敗");
  }
}
