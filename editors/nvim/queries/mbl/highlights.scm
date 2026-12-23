(comment) @comment
(doc) @comment.documentation

(string) @string
(text) @string
(raw) @string
(attribute) @attribute
((attribute) @type.builtin
  (#any-of? @type.builtin "@u8" "@u16" "@u32" "@u64" "@i8" "@i16" "@i32" "@i64" "@f16" "@f32" "@f64" "@bool" "@str"))
(character) @string
(escape) @string.escape
(variable) @string.special
(splice) @string.special
(hole ["${" "}"] @punctuation.special)

(number) @number
(boolean) @boolean

(identifier) @variable
(type) @type
((type) @constant
  (#match? @constant "^[A-Z][A-Z0-9_]+$"))
(variant (type) @constructor)
(variant "." @constructor)

((identifier) @type.builtin
  (#any-of? @type.builtin "u8" "u16" "u32" "u64" "i8" "i16" "i32" "i64" "f16" "f32" "f64" "bool" "str"))

(call function: (identifier) @function)
(member function: (identifier) @function)
(member name: (identifier) @property)
(parameter (identifier) @variable.parameter)
(self) @variable.builtin

(keyword) @keyword
(definition kind: _ @keyword)
(module "module" @keyword)
(import "import" @keyword)
(import "as" @keyword)
(names "as" @keyword)
(lent "from" @keyword)
(test "test" @keyword)
(path) @type

(definition kind: "def" name: (name) @function)
(definition kind: "const" name: (name) @constant)

(operator) @operator
(punctuation) @punctuation.delimiter
["(" ")" "[" "]" "{" ".{" "}"] @punctuation.bracket
