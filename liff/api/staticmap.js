export default async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type");

  const { snapshotUrl } = req.query;

  if (!snapshotUrl) {
    return res.status(400).send("Missing snapshot URL");
  }

  try {
    const response = await fetch(decodeURIComponent(snapshotUrl));
    if (!response.ok) {
      throw new Error("Fetch failed: " + response.statusText);
    }

    const arrayBuffer = await response.arrayBuffer();
    const buffer = Buffer.from(arrayBuffer);
    const base64 = buffer.toString("base64");

    res.setHeader("Content-Type", "application/json");
    res.status(200).json({
      base64: `data:image/png;base64,${base64}`
    });
  } catch (err) {
    console.error("StaticMap proxy error:", err);
    res.status(500).send("Proxy failed");
  }
}
