// Bridge dsh live model deltas onto the SDK JSON-RPC stdout channel.
// The SDK server itself only emits committed session events; this plugin adds
// a small `session.stream` notification so an outer client can render text as
// it is generated instead of waiting for the whole step to settle.
const name = "dsh-sdk-stream";

function emit(method, params) {
  try {
    process.stdout.write(JSON.stringify({ jsonrpc: "2.0", method, params }) + "\n");
  } catch {}
}

function apply(ctx) {
  ctx.on("agent/assistant-stream", ({ agent, frame }) => {
    const sessionId = agent?.session?.id;
    if (!sessionId || !frame) return;
    if (frame.type === "start") {
      emit("session.stream", { sessionId: String(sessionId), phase: "start" });
      return;
    }
    if (frame.type === "end") {
      emit("session.stream", { sessionId: String(sessionId), phase: "end" });
      return;
    }
    const chunk = frame.chunk;
    if (!chunk) return;
    if (chunk.type === "text-delta" && chunk.text) {
      emit("session.stream", { sessionId: String(sessionId), kind: "text", text: chunk.text });
    } else if (chunk.type === "reasoning-delta" && chunk.text) {
      emit("session.stream", { sessionId: String(sessionId), kind: "reasoning", text: chunk.text });
    }
  });
}

export { name, apply };
