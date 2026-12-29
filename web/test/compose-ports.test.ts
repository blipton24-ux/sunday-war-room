import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

/** Every entry of every `ports:` list in a compose file. */
function publishedPorts(file: string): string[] {
  const text = readFileSync(fileURLToPath(new URL(`../../${file}`, import.meta.url)), "utf8");
  const ports: string[] = [];
  let indent: number | null = null;
  for (const line of text.split(/\r?\n/)) {
    const key = /^( *)ports:(.*)$/.exec(line);
    if (key) {
      // The one-line form (`ports: [...]`) counts as an entry, so it can't slip past the check.
      if (key[2].trim()) ports.push(key[2].trim());
      indent = key[1].length;
      continue;
    }
    if (indent === null || /^\s*(#.*)?$/.test(line)) continue;
    const item = /^( *)- *(.*)$/.exec(line);
    if (item && item[1].length >= indent) ports.push(item[2].replace(/^["']|["']$/g, ""));
    else indent = null;
  }
  return ports;
}

describe("compose publishes ports to this machine only", () => {
  it("database, redis and api have no way to widen; web only through WEB_BIND", () => {
    expect(publishedPorts("docker-compose.yml")).toEqual([
      "127.0.0.1:${DB_PORT:-5432}:5432",
      "127.0.0.1:${REDIS_PORT:-6379}:6379",
      "127.0.0.1:${API_PORT:-8000}:8000",
      "${WEB_BIND:-127.0.0.1}:${WEB_PORT:-3000}:3000",
    ]);
  });

  it("the test stack's overlay publishes nothing of its own", () => {
    expect(publishedPorts("docker-compose.e2e.yml")).toEqual([]);
  });
});
