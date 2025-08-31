import fs from "node:fs";
const SYSTEM_PROMPT = fs.readFileSync("system_prompt_ru.txt", "utf8");

export async function callModel(payload: unknown): Promise<string> {
  const provider = (process.env.PROVIDER || "openai").toLowerCase();
  const jsonStr = JSON.stringify(payload);

  if (provider === "anthropic") {
    const { Anthropic } = await import("@anthropic-ai/sdk");
    const client = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY! });
    const resp = await client.messages.create({
      model: process.env.MODEL || "claude-3-opus-20240229",
      temperature: 0,
      max_tokens: 1200,
      system: SYSTEM_PROMPT,
      messages: [{ role: "user", content: jsonStr }],
    });
    const block: any = resp.content.find((b: any) => b.type === "text");
    return (block && block.text) || "{}";
  }

  const OpenAI = (await import("openai")).default;
  const client = new OpenAI({ apiKey: process.env.OPENAI_API_KEY! });
  const resp = await client.chat.completions.create({
    model: process.env.MODEL || "gpt-4o-mini",
    temperature: 0,
    messages: [
      { role: "system", content: SYSTEM_PROMPT },
      { role: "user", content: jsonStr },
    ],
  });
  return resp.choices[0].message?.content || "{}";
}
