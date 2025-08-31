export function extractLargestJsonBlock(text: string): string {
  const matches = text.match(/\{[\s\S]*\}/g);
  if (!matches) throw new Error("No JSON found");
  return matches.sort((a,b)=>b.length-a.length)[0];
}
