((definition kind: "def" name: (name) @run (parameters) @_args)
  (#eq? @run "main")
  (#eq? @_args "()")
  (#set! tag mbl-main))

; The string includes its quotes. Leave titles that need unescaping to the CLI.
((test "test" @run (string) @title)
  (#match? @title "^\"[^\"\\\\$\n]+\"$")
  (#set! tag mbl-test))
