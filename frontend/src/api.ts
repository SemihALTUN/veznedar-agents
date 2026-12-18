import type { ServerEvent } from "./types";

/** POST to the API and read its Server-Sent Events as they arrive. */
export async function streamEvents(path: string, body: unknown, onEvent: (event: ServerEvent) => void): Promise<void> {
  const response = await fetch(`/api${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok || !response.body) {
    throw new Error("Asistana ulaşılamadı. API, Ollama ve veritabanının çalıştığından emin olun.");
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let end = buffer.indexOf("\n\n");
    while (end >= 0) {
      const line = buffer.slice(0, end).trim();
      buffer = buffer.slice(end + 2);
      if (line.startsWith("data: ")) onEvent(JSON.parse(line.slice(6)) as ServerEvent);
      end = buffer.indexOf("\n\n");
    }
  }
}

export async function health(): Promise<boolean> {
  try {
    return (await fetch("/api/health")).ok;
  } catch {
    return false;
  }
}
