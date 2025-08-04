# 🚗 卡噗共乘平台（LINE + Firebase + LIFF + Google Maps）

這是一個基於 LINE 官方帳號與 Firebase 架構的共乘媒合系統，使用者可以透過 LINE 進入 LIFF 頁面建立車程、查詢行程與管理個人資料，支援乘客/發起者角色切換、自動配對群組、靜態地圖路線圖生成等功能。

---

## 🧰 技術棧

- 🔧 前端：
  - LIFF (LINE Front-end Framework)
  - Google Maps JavaScript API + Places API
  - Vanilla JS + HTML + CSS

- ☁️ 後端：
  - Firebase Firestore（資料儲存）
  - Vercel Serverless Functions（API routes）
  - Google Apps Script（同步寫入行程到 Google Sheet）
  - LINE Messaging API（推播訊息）

---

## 🚀 功能特色

- 🧭 地圖選點建立車程：使用 Google Maps 拖曳方式定位起訖點
- 👥 角色切換支援：乘客與發起者可選擇不同流程送出資料
- 🧠 自動配對群組：發起者建立車程後可自動媒合到空群組
- 📷 靜態地圖快照：自動擷取 Google Maps 路線圖並顯示預覽
- 🧾 個人化管理介面：查看自己的尋找中行程、即將出發與歷史記錄
- 🔐 環境變數保護敏感金鑰：不將 API Key、Token 暴露於原始碼中

---

## 📂 專案結構
├── api/ # Vercel Serverless Functions
│ ├── getAvailableTrips.js
│ ├── getUserInfo.js
│ ├── seeker.js
│ ├── summit.js
│ ├── updateDisplayName.js
│ └── staticmap.js
├── public/
│ ├── map.html
│ ├── profile.html
│ ├── available-trips.html
│ ├── home.html
│ └── env.js # 儲存前端注入的環境變數（不要放真實值在 Git）
├── .gitignore
└── README.md
