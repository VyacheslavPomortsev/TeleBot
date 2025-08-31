import express from "express";
import { Verdict } from "./schema";
import { callModel } from "./ai";
import { extractLargestJsonBlock } from "./parse";

const app = express();
app.use(express.json({ limit: "20mb" }));

app.post("/validate", async (req, res) => {
  try {
    const raw = await callModel(req.body);
    let jsonStr = raw;
    try { JSON.parse(jsonStr); } catch { jsonStr = extractLargestJsonBlock(raw); }
    const parsed = Verdict.parse(JSON.parse(jsonStr));
    if (parsed.decision === "approve" && parsed.score < 0.75) {
      parsed.decision = "reject"; (parsed as any).pass = false;
    }
    if ((parsed as any).pass !== (parsed.decision === "approve")) {
      return res.status(422).json({ error: "pass and decision mismatch" });
    }
    res.json(parsed);
  } catch (e:any) {
    res.status(500).json({ error: e.message || String(e) });
  }
});

app.listen(process.env.PORT || 3000, () => console.log("AI validator up"));
