// SDK JSON-RPC server with persisted-session resume.
//
// Upstream `@deepseek-ai/dsh-sdk-jsonrpc-server` always calls `agents.create`.
// That is fine for sessions minted by this runtime, but fails for a session
// that already exists in DSH_HOME (including every session created by the old
// one-shot headless path). Fall back to `agents.resume` on that specific
// collision so one long-lived runtime can reopen UI sessions after a restart.
import Schema from "@deepseek-ai/schemastery";
import { Context } from "@deepseek-ai/cordis";
import { JsonRpcLineTransport } from "@deepseek-ai/dsh-sdk-protocol";
import { HarnessSdkJsonRpcServer } from "@deepseek-ai/dsh-sdk-jsonrpc-server";

const name = "sdk-jsonrpc-server-lilune";
const inject = ["agents"];
const Config = Schema.object({ maxTokensAsSuccess: Schema.boolean().default(false) });

function alreadyExists(error) {
  const msg = String(error?.message || error || "").toLowerCase();
  return msg.includes("already exists") || msg.includes("duplicate") || msg.includes("already registered");
}

class ResumeServer extends HarnessSdkJsonRpcServer {
  async handleRequest(method, params) {
    if (method === "atelier/skill-list") {
      const skills = this.ctx.get("skills");
      if (!skills) throw new Error("skill registry is not available");
      return await skills.list();
    }
    if (method.startsWith("atelier/plugin-") || method.startsWith("atelier/bundle-")) {
      const pm = this.ctx.get("pluginManager");
      if (!pm) throw new Error("plugin manager is not available");
      if (method === "atelier/plugin-list") return await pm.listPlugins();
      if (method === "atelier/plugin-bundles") return await pm.listBundles();
      if (method === "atelier/plugin-set") {
        return await pm.setPluginEnabled(String(params?.entryId || ""), !!params?.enabled);
      }
      if (method === "atelier/bundle-set") {
        return await pm.setBundleEnabled(String(params?.name || ""), !!params?.enabled);
      }
      if (method === "atelier/bundle-install") {
        return await pm.installBundle(String(params?.spec || ""), {
          enabled: params?.enabled !== false,
          ...(params?.registry ? { registry: String(params.registry) } : {}),
        });
      }
      if (method === "atelier/bundle-remove") {
        return await pm.removeBundle(String(params?.name || ""));
      }
    }
    if (method === "session/cancel") {
      const sessionId = String(params?.sessionId || "");
      const rec = this.sessions.get(sessionId);
      if (!rec) throw new Error(`session is not live: ${sessionId}`);
      rec.handle.agent.cancel({ kind: "user" });
      return { cancelled: true };
    }
    return super.handleRequest(method, params);
  }

  async createSession(sessionId) {
    const agentOptions = {
      provider: this.provider,
      model: this.model,
      ...(this.reasoningEffort === undefined ? {} : { reasoningEffort: this.reasoningEffort }),
      ...(this.maxTokens === undefined ? {} : { maxTokens: this.maxTokens }),
    };
    try {
      const handle = await this.ctx.agents.create({
        sessionId,
        meta: { cwd: this.cwd },
        agentOptions,
      });
      const rec = { handle };
      this.sessions.set(sessionId, rec);
      return rec;
    } catch (error) {
      if (!alreadyExists(error)) throw error;
      const handle = await this.ctx.agents.resume({ resumeSessionId: sessionId, agentOptions });
      const rec = { handle };
      this.sessions.set(sessionId, rec);
      return rec;
    }
  }
}

function apply(ctx, config) {
  const resolved = config || {};
  const rootFiber = ctx[Context.root].fiber;
  const input = resolved.input ?? process.stdin;
  const output = resolved.output ?? process.stdout;
  const exit = resolved.exit ?? ((code) => process.exit(code));
  const transport = new JsonRpcLineTransport(input, output);
  const server = new ResumeServer(ctx, transport, { maxTokensAsSuccess: resolved.maxTokensAsSuccess });
  let exitTask;
  const disposeAndExit = () => {
    exitTask ??= (async () => {
      await Promise.allSettled([Promise.resolve().then(() => transport.flush())]);
      await Promise.allSettled([Promise.resolve().then(() => rootFiber.dispose())]);
      exit(0);
    })();
    return exitTask;
  };
  transport.onRequest(async (method, params) => {
    if (method === "initialize") await ctx.get("loader")?.await();
    const result = await server.handleRequest(method, params);
    if (method === "shutdown") setImmediate(() => {
      disposeAndExit();
    });
    return result;
  });
  ctx.effect(() => {
    transport.start();
    return async () => {
      await server.shutdown();
      transport.close();
    };
  }, "jsonrpc.serve");
}

export { Config, apply, inject, name };
