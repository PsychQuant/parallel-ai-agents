// 測試用的虛構檔，不是官方原始碼。
const EXTERNAL_AGENT_IMPORT_COMPLETED = "externalAgentConfig/import/completed";

/** @returns {ThreadStartParams} */
function buildThreadParams(cwd, options = {}) {
  return {
    cwd,
    model: options.model ?? null,
    sandbox: options.sandbox ?? "read-only"
  };
}

function applyTurnNotification(state, message) {
  switch (message.method) {
    case "thread/started":
    case "thread/name/updated":
      registerThread(state, message.params.threadId);
      break;
    case "error":
      emitProgress(state.onProgress, `Codex error: ${message.params.error.message}`, "failed");
      break;
    case "turn/completed": {
      completeTurn(state, message.params.turn);
      break;
    }
    default:
      break;
  }
}

async function run(client, cwd, options = {}) {
  client.setNotificationHandler((message) => {
    if (message.method === EXTERNAL_AGENT_IMPORT_COMPLETED) {
      return;
    }
    applyTurnNotification(options.state, message);
  });
  const { thread } = await client.request("thread/start", buildThreadParams(cwd, options));
  return client.request("turn/start", {
    threadId: thread.id,
    input: [{ type: "text", text: options.prompt }],
    effort: options.effort ?? null,
    outputSchema: options.outputSchema ?? null
  });
}
