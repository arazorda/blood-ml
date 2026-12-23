# blood-ml

Colours, errors as you type, definitions on hover, go to definition and formatting for `.mbl` files. Put [blood-ml](https://github.com/arazorda/blood-ml) and [Blood](https://github.com/anomalyco/blood) on your `PATH`, or set `blood-ml.path` for the first.

## In a file

* **Show Generated Blood** opens the result of the last check beside the source.
* **Convert Blood File to blood-ml** saves the open `.blood` file and writes a new `.mbl` beside it. Move one out of the package before checking. They define the same names.
* **Run Test** lets you pick a test in this file. Click **Run Test** above a test to run it directly. This saves the file first.

Type `def` and choose **Function** from the suggestions. Tab takes you through the parts to fill in. There are also snippets for `record`, `data`, `newtype`, `trait`, `impl`, `service`, `layer`, `test`, `case`, `loop`, `provide` and `try`.

## In a package or workspace

Open its root folder. **Tasks: Run Task** offers `blood-ml: check` and `blood-ml: test`. Check errors appear in **Problems**. To make checking the default build, put this in `.vscode/tasks.json`.

```json
{
  "version": "2.0.0",
  "tasks": [{
    "type": "blood-ml",
    "command": "check",
    "group": { "kind": "build", "isDefault": true },
    "problemMatcher": "$blood-ml"
  }]
}
```

The same `$blood-ml` matcher works with a process task of your own.
