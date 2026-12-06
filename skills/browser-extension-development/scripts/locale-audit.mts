import { existsSync, readdirSync, readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

if (process.argv.includes("--help") || process.argv.includes("-h")) {
  console.log(`usage: node locale-audit.mts [KEY ...]

Run from the project root (Node 22.18+ strips the types; older Node: npx tsx).
Without keys, per locale: key count, keys missing against SOURCE, {placeholder}
mismatches, strings containing "...", and strings identical to SOURCE; then
every MESSAGES_DIR/*/messages.json must parse, and SOURCE strings over 100
characters are listed for a copy check. Exits 1 on missing keys, placeholder
mismatches or an invalid messages.json.
With keys: prints those keys across all locales, one line per locale.

Environment:
  I18N_MODULE   module exporting getMessages(code) (default src/shared/i18n.ts)
  LOCALES       comma-separated codes (default en-US,zh-CN,zh-TW,ja-JP,ko,fr-FR,de-DE,es-ES,pt-BR)
  SOURCE        the reference locale (default en-US)
  MESSAGES_DIR  the browser's locale folders (default public/_locales)`);
  process.exit(0);
}

const modulePath = resolve(process.env.I18N_MODULE || "src/shared/i18n.ts");
const { getMessages } = await import(pathToFileURL(modulePath).href);
const codes = (
  process.env.LOCALES || "en-US,zh-CN,zh-TW,ja-JP,ko,fr-FR,de-DE,es-ES,pt-BR"
).split(",");
const source = process.env.SOURCE || "en-US";

const flat = (value: unknown, prefix = ""): Record<string, string> =>
  Object.entries(value as Record<string, unknown>).reduce(
    (all, [key, item]) =>
      item && typeof item === "object"
        ? { ...all, ...flat(item, `${prefix}${key}.`) }
        : { ...all, [`${prefix}${key}`]: String(item) },
    {} as Record<string, string>,
  );
const placeholders = (text = "") =>
  (text.match(/\{[a-zA-Z]+\}/g) || []).sort().join(",");

const keys = process.argv.slice(2);
if (keys.length) {
  for (const code of codes) {
    const messages = flat(getMessages(code));
    console.log(code.padEnd(6), keys.map((key) => messages[key]).join(" | "));
  }
} else {
  const english = flat(getMessages(source));
  let problems = 0;
  for (const code of codes) {
    const messages = flat(getMessages(code));
    const missing = Object.keys(english).filter((key) => !(key in messages));
    const mismatched = Object.keys(english).filter(
      (key) => placeholders(messages[key]) !== placeholders(english[key]),
    );
    const dots = Object.keys(messages).filter((key) => messages[key].includes("..."));
    const same =
      code === source
        ? []
        : Object.keys(english).filter(
            (key) => messages[key] === english[key] && /[a-z]{4}/i.test(english[key]),
          );
    problems += missing.length + mismatched.length;
    console.log(
      `${code}: keys ${Object.keys(messages).length}, missing ${missing.length}, placeholder mismatch ${mismatched.length}, "..." ${dots.length}, same as ${source} ${same.length}`,
    );
    for (const key of [...missing, ...mismatched]) console.log("  ", key);
    if (same.length) console.log("   same:", same.join(" | "));
  }
  const messagesDir = resolve(process.env.MESSAGES_DIR || "public/_locales");
  for (const dir of existsSync(messagesDir) ? readdirSync(messagesDir).sort() : []) {
    const file = resolve(messagesDir, dir, "messages.json");
    if (!existsSync(file)) continue;
    try {
      JSON.parse(readFileSync(file, "utf8"));
    } catch (error) {
      problems += 1;
      console.log(`invalid ${file}: ${(error as Error).message}`);
    }
  }
  const long = Object.keys(english).filter((key) => english[key].length > 100);
  console.log(`${source} strings over 100 characters: ${long.length}`);
  for (const key of long) console.log("  ", key);
  console.log("problems", problems);
  process.exitCode = problems ? 1 : 0;
}
