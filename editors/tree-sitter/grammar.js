// Highlighting for blood-ml. It knows words, brackets and the first words of definitions, but not
// layout: blood-ml itself reports what is wrong, so this never has to refuse anything.
module.exports = grammar({
  name: 'mbl',
  extras: $ => [/\s/, $.doc, $.comment],
  word: $ => $.identifier,
  conflicts: $ => [],

  rules: {
    source: $ => repeat($._item),

    _item: $ => choice($.definition, $.module, $.import, $.test, $._token),

    module: $ => prec(2, seq('module', $.path)),
    import: $ => prec.right(2, seq('import', $.path, optional(choice(seq('as', $.identifier), $.names)))),
    names: $ => seq('(', repeat(choice($.identifier, $.type, 'as', ',')), ')'),
    test: $ => prec(2, seq('test', $.string)),

    definition: $ => prec.right(2, seq(
      field('kind', choice('def', 'type', 'record', 'data', 'newtype', 'trait', 'service', 'layer', 'bundle', 'const')),
      field('name', $.name),
      optional($.parameters),
    )),
    // Any word can name a member, before its brackets or after a dot.
    name: $ => prec.right(seq($._any, repeat(seq(token.immediate('.'), $._any)))),
    _any: $ => choice($._word, $.type, alias($.keyword, $.identifier)),
    path: $ => prec.right(seq(choice($.identifier, $.type), repeat(seq(token.immediate('.'), choice($.identifier, $.type))))),

    parameters: $ => seq(token.immediate('('), repeat(choice($.parameter, $._token)), ')'),
    parameter: $ => prec(1, seq($._word, choice(',', ':'))),

    // `from s`, `from (a, b)` and `from nothing`, after a type, which may be in brackets.
    lent: $ => prec.right(3, seq('from', choice($.identifier, alias($._apart, $.group)))),
    _apart: $ => seq('(', repeat($._token), ')'),

    // Words that open a definition are ordinary names everywhere else.
    contextual: $ => choice('from', 'def', 'type', 'record', 'data', 'newtype', 'trait', 'service', 'layer', 'bundle', 'const', 'test', 'module', 'import'),
    _word: $ => choice($.identifier, alias($.contextual, $.identifier)),

    _token: $ => choice(
      $.keyword, $.splice, $.call, $.member, $.variant, $.group, $.list, $.braces,
      $.string, $.text, $.raw, $.attribute, $.character, $.number, $.boolean, $.self,
      $.type, $._word, $.lent, $.operator, $.punctuation, $.stray,
    ),
    group: $ => seq(choice('(', token.immediate('(')), repeat($._token), ')'),
    list: $ => seq(choice('[', token.immediate('[')), repeat($._token), ']'),
    // `.{ x = 1 }` is a record named by what is wanted.
    braces: $ => seq(choice('{', '.{'), repeat($._token), '}'),

    call: $ => prec(2, seq(field('function', $._word), alias(token.immediate('('), '('), repeat($._token), ')')),
    member: $ => prec.right(1, seq(token.immediate('.'), choice(
      seq(field('function', choice($._word, alias($.keyword, $.identifier))), alias(token.immediate('('), '('), repeat($._token), ')'),
      field('name', choice($._word, $.type, $.number, alias($.keyword, $.identifier))),
      $.splice,
      seq('$', $.group),
    ))),
    variant: $ => prec(1, seq('.', $.type)),

    keyword: $ => choice(
      'let', 'if', 'then', 'else', 'case', 'of', 'for', 'in', 'while', 'loop', 'try', 'catch', 'provide', 'defer', 'errdefer',
      'assert', 'fail', 'return', 'break', 'continue', 'rethrow', 'mut', 'move', 'where', 'pub', 'and', 'or', 'not', 'is',
      'do', 'all', 'race', 'race_ok', 'scope', 'fork', 'with_timeout',
      'needs', 'fails', 'given', 'forall', 'allows', 'linear', 'requires', 'ensures', 'deriving', 'provides', 'default', 'shareable',
      'impl', 'extern', 'view', 'as', 'quote', 'priv', 'fn',
    ),
    // `$x` in a `quote`.
    splice: $ => /\$[A-Za-z_][A-Za-z0-9_]*/,
    boolean: $ => choice('true', 'false'),
    self: $ => choice('self', 'result'),

    type: $ => /[A-Z][A-Za-z0-9_]*/,
    identifier: $ => /[a-z_][A-Za-z0-9_]*/,
    number: $ => token(choice(
      /0x[A-Za-z0-9_]*/,
      /[0-9][A-Za-z0-9_]*(\.[0-9][A-Za-z0-9_]*)?/,
      /[0-9][0-9_]*(\.[0-9][0-9_]*)?[eE][+-][0-9][A-Za-z0-9_]*/,
    )),
    character: $ => /'(\\u\{[0-9a-fA-F]+\}|\\x[0-9a-fA-F]{2}|\\.|[^'\\\n])'/,

    // These win over a comment, which `"--all"` would otherwise start.
    string: $ => seq('"', repeat(choice($.escape, $.hole, $.variable, $._text)), choice(token.immediate('"'), token.immediate(/\n/))),
    _text: $ => token.immediate(prec(3, /[^"\\$\n]+|\$/)),
    // `"""` with holes, over several lines; and `r".."`, `r#".."#`, `b".."` and `c".."` without.
    text: $ => seq('"""', repeat(choice($.escape, $.hole, $.variable, $._lines)), token.immediate(prec(5, '"""'))),
    _lines: $ => token.immediate(prec(3, /[^"\\$]+|\$|"/)),
    raw: $ => token(choice(/r"[^"]*"/, /r#"([^"]|"+[^"#])*"+#/, /r##"([^"]|"+[^"#]|"+#[^"#])*"+##/, /r###"([^"]|"+[^"#]|"+#[^"#]|"+##[^"#])*"+###/, /[bc]"([^"\\\n]|\\.)*"/)),
    // `@inline`, and the type in `f @u64(x)`: the queries tell them apart.
    attribute: $ => /@[a-z_][A-Za-z0-9_.]*/,
    escape: $ => token.immediate(prec(4, choice(/\\./, '$$'))),
    variable: $ => token.immediate(prec(4, /\$[A-Za-z_][A-Za-z0-9_]*/)),
    hole: $ => seq(token.immediate(prec(4, '${')), repeat($._token), '}'),

    operator: $ => choice('->', '|>', '??', '==', '!=', '<=', '>=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '<<=', '>>=', '@', '..=', '...', '..', '$', '<<', '>>',
      '=', '|', '+', '-', '*', '/', '%', '<', '>', '&', '^', '~', '\\', '?'),
    punctuation: $ => choice(',', ':', ';', '.'),
    stray: $ => choice('&&', '||', '!', '#', '`'),

    doc: $ => token(prec(2, /---([^-\n][^\n]*)?/)),
    comment: $ => token(prec(1, /--[^\n]*/)),
  },
});
