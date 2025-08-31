import { z } from "zod";
export const Check = z.object({ pass: z.boolean(), notes: z.string() });
export const Verdict = z.object({
  pass: z.boolean(),
  score: z.number().min(0).max(1),
  decision: z.enum(["approve", "reject"]),
  reasons: z.array(z.string()),
  checks: z.object({
    content_match: Check,
    context_match: Check,
    image_quality: Check,
    anti_cheat: Check,
  }),
  hints: z.array(z.string()),
  debug: z.object({
    task_key_elements: z.array(z.string()),
    detected_elements: z.array(z.string()),
    suspected_cheat_signals: z.array(z.string()),
  }),
});
export type VerdictT = z.infer<typeof Verdict>;
