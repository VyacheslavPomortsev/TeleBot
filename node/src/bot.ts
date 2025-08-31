import { Telegraf, Markup } from "telegraf";
import fetch from "node-fetch";

const bot = new Telegraf(process.env.BOT_TOKEN!);
const STATE = new Map<number, { completed?: boolean; await_photo?: boolean }>();

const TASK_CARD = {
  task_card: { image: "<url_or_omit>", text: "Сделай фото зелёного яблока на столе в портретной ориентации" },
  context: {
    deadline_utc: "2025-08-31T18:00:00Z",
    geo_hint: "",
    extra_rules: ["портретная ориентация"],
    forbidden: ["скриншот", "фото экрана"],
    required: []
  }
};

bot.start(async (ctx) => {
  const uid = ctx.from!.id;
  if (STATE.get(uid)?.completed) return ctx.reply("Задание уже выполнено ✅");
  return ctx.reply("Нажми Start, чтобы получить задание",
    Markup.inlineKeyboard([Markup.button.callback("Start","start_task")]));
});

bot.action("start_task", async (ctx) => {
  const uid = ctx.from!.id;
  const st = STATE.get(uid) || {};
  if (st.completed) return ctx.answerCbQuery("Задание уже выполнено");
  st.await_photo = true; STATE.set(uid, st);
  await ctx.reply("Присылай фото: зелёное яблоко на столе (портрет)");
  await ctx.answerCbQuery();
});

bot.on("photo", async (ctx) => {
  const uid = ctx.from!.id;
  const st = STATE.get(uid) || {};
  if (!st.await_photo) return;
  const photos = ctx.message.photo;
  const file = photos[photos.length - 1];
  const fileLink = await ctx.telegram.getFileLink(file.file_id);

  const payload = { ...TASK_CARD, user_photo: String(fileLink) };
  const resp = await fetch(process.env.VALIDATOR_URL || "http://localhost:3000/validate", {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(payload)
  });
  const verdict = await resp.json();

  if (verdict.decision === "approve") {
    st.completed = true; st.await_photo = false; STATE.set(uid, st);
    await ctx.reply("Одобрено! Кнопка Start больше недоступна ✅");
  } else {
    const reasons = (verdict.reasons || []).slice(0,3).map((x:string)=>`• ${x}`).join("\n") || "Не соблюдены условия";
    const hints = (verdict.hints || []).slice(0,3).map((x:string)=>`→ ${x}`).join("\n");
    await ctx.reply(`❌ Не прошло.\n${reasons}\n${hints}`);
  }
});

bot.launch();
