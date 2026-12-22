//! Starts `blood-ml lsp` for `.mbl` files.
use zed_extension_api::{self as zed, settings::LspSettings, Command, LanguageServerId, Result, Worktree};

struct BloodMl;

impl zed::Extension for BloodMl {
    fn new() -> Self {
        BloodMl
    }

    fn language_server_command(&mut self, id: &LanguageServerId, worktree: &Worktree) -> Result<Command> {
        let set = LspSettings::for_worktree(id.as_ref(), worktree).ok().and_then(|s| s.binary);
        let path = set.as_ref().and_then(|b| b.path.clone()).or_else(|| worktree.which("blood-ml"));
        let command = path.ok_or(
            "blood-ml isn't on your PATH. Build it with `blood build -o ~/.blood/bin/blood-ml` in its folder, \
             or set `lsp.blood-ml.binary.path` in Zed's settings.",
        )?;
        let args = set.and_then(|b| b.arguments).unwrap_or_else(|| vec!["lsp".into()]);
        // The server runs `blood`, so it needs the PATH of the user's shell.
        Ok(Command { command, args, env: worktree.shell_env() })
    }
}

zed::register_extension!(BloodMl);
