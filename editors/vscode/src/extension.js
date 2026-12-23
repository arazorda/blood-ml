// Starts `blood-ml lsp` for `.mbl` files.
const { commands, window, workspace } = require("vscode");
const { LanguageClient } = require("vscode-languageclient/node");

let client;

async function start() {
  const command = workspace.getConfiguration("blood-ml").get("path") || "blood-ml";
  client = new LanguageClient(
    "blood-ml",
    "blood-ml",
    { command, args: ["lsp"] },
    { documentSelector: [{ scheme: "file", language: "mbl" }] },
  );
  try {
    await client.start();
  } catch (e) {
    client = undefined;
    window.showErrorMessage(
      `blood-ml can't start \`${command}\`. Build it with \`blood build -o ~/.blood/bin/blood-ml\` in its folder, or set "blood-ml.path". (${e.message ?? e})`,
    );
  }
}

async function stop() {
  const old = client;
  client = undefined;
  await old?.stop();
}

exports.activate = async (context) => {
  const again = async () => {
    await stop();
    await start();
  };
  context.subscriptions.push(
    commands.registerCommand("blood-ml.restart", again),
    workspace.onDidChangeConfiguration((e) => e.affectsConfiguration("blood-ml.path") && again()),
  );
  await start();
};
exports.deactivate = stop;
