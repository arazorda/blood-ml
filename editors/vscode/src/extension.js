// The language server and commands that work on saved files.
const {
  CodeLens, ProcessExecution, Range, Task, TaskScope, Uri, ViewColumn,
  commands, languages, tasks, window, workspace,
} = require("vscode");
const { dirname } = require("node:path");
const exec = require("node:util").promisify(require("node:child_process").execFile);
const { generated, tests } = require("./files");
const { LanguageClient } = require("vscode-languageclient/node");

let client;

const selector = { scheme: "file", language: "mbl" };

function program(uri) {
  return workspace.getConfiguration("blood-ml", uri).get("path") || "blood-ml";
}

async function start() {
  const command = program();
  client = new LanguageClient(
    "blood-ml",
    "blood-ml",
    { command, args: ["lsp"] },
    { documentSelector: [selector] },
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

function active(ext) {
  const doc = window.activeTextEditor?.document;
  if (doc?.uri.scheme !== "file" || !doc.fileName.endsWith(ext)) throw new Error(`Open a ${ext} file first.`);
  return doc;
}

async function showGenerated() {
  const file = await generated(active(".mbl").fileName);
  if (!file) throw new Error("No generated Blood yet. Run blood-ml check first.");
  await window.showTextDocument(Uri.file(file), ViewColumn.Beside);
}

async function convertFile() {
  const doc = active(".blood");
  if (doc.isDirty && !await doc.save()) return;
  const file = doc.fileName;
  try {
    await exec(program(doc.uri), ["convert", file], { cwd: dirname(file) });
  } catch (e) {
    throw new Error(e.stderr?.trim() || e.message);
  }
  await window.showTextDocument(Uri.file(file.replace(/\.blood$/, ".mbl")), ViewColumn.Beside);
  window.showInformationMessage("Both files define the same names. Keep just one in the package.");
}

function provideCodeLenses(doc) {
  return Array.from(tests(doc.getText()), ({ name, offset }) => {
    const start = doc.positionAt(offset);
    return new CodeLens(new Range(start, start), {
      title: "Run Test", command: "blood-ml.runTest", arguments: [name],
    });
  });
}

async function runTest(name) {
  const doc = active(".mbl");
  if (!name) name = await window.showQuickPick(Array.from(tests(doc.getText()), t => t.name));
  if (!name || (doc.isDirty && !await doc.save())) return;
  const folder = workspace.getWorkspaceFolder(doc.uri);
  const run = new ProcessExecution(program(doc.uri), ["test", "--exact", "-k", name], { cwd: dirname(doc.fileName) });
  const definition = { type: "blood-ml", command: "test", name };
  await tasks.executeTask(new Task(definition, folder || TaskScope.Workspace, name, "blood-ml", run));
}

function task(folder, definition) {
  const { command } = definition;
  if (!folder?.uri || !["check", "test"].includes(command)) return;
  const run = new ProcessExecution(program(folder.uri), [command], { cwd: folder.uri.fsPath });
  return new Task(definition, folder, command, "blood-ml", run, "$blood-ml");
}

exports.activate = async (context) => {
  const again = async () => {
    await stop();
    await start();
  };
  context.subscriptions.push(
    commands.registerCommand("blood-ml.restart", again),
    commands.registerCommand("blood-ml.showGenerated", showGenerated),
    commands.registerCommand("blood-ml.convertFile", convertFile),
    commands.registerCommand("blood-ml.runTest", runTest),
    languages.registerCodeLensProvider(selector, { provideCodeLenses }),
    tasks.registerTaskProvider("blood-ml", {
      provideTasks: () => (workspace.workspaceFolders || []).flatMap(folder =>
        ["check", "test"].map(command => task(folder, { type: "blood-ml", command }))),
      resolveTask: t => task(t.scope, t.definition),
    }),
    workspace.onDidChangeConfiguration((e) => e.affectsConfiguration("blood-ml.path") && again()),
  );
  await start();
};
exports.deactivate = stop;
