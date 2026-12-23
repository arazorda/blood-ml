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
    name: $ => prec.right(seq(choice($.identifier, $.type), repeat(seq(token.immediate('.'), choice($.identifier, $.type))))),
    path: $ => prec.right(seq(choice($.identifier, $.type), repeat(seq(token.immediate('.'), choice($.identifier, $.type))))),

    parameters: $ => seq(token.immediate('('), repeat(choice($.parameter, $._token)), ')'),
    parameter: $ => prec(1, seq($._word, choice(',', ':'))),

    // Words that open a definition are ordinary names everywhere else.
    contextual: $ => choice('def', 'type', 'record', 'data', 'newtype', 'trait', 'service', 'layer', 'bundle', 'const', 'test', 'module', 'import'),
    _word: $ => choice($.identifier, alias($.contextual, $.identifier)),

    _token: $ => choice(
      $.keyword, $.call, $.member, $.variant, $.group, $.list, $.braces,
      $.string, $.text, $.raw, $.attribute, $.character, $.number, $.boolean, $.self,
      $.type, $._word, $.operator, $.punctuation, $.stray,
    ),
    group: $ => seq(choice('(', token.immediate('(')), repeat($._token), ')'),
    list: $ => seq(choice('[', token.immediate('[')), repeat($._token), ']'),
    braces: $ => seq('{', repeat($._token), '}'),

    call: $ => prec(2, seq(field('function', $._word), alias(token.immediate('('), '('), repeat($._token), ')')),
    member: $ => prec.right(1, seq(token.immediate('.'), choice(
      seq(field('function', $._word), alias(token.immediate('('), '('), repeat($._token), ')'),
      field('name', choice($._word, $.type, $.number, alias($.keyword, $.identifier))),
    ))),
    variant: $ => prec(1, seq('.', $.type)),

    keyword: $ => choice(
      'let', 'if', 'then', 'else', 'case', 'of', 'for', 'in', 'while', 'loop', 'try', 'catch', 'provide', 'defer', 'errdefer',
      'assert', 'fail', 'return', 'break', 'continue', 'rethrow', 'mut', 'move', 'where', 'pub', 'and', 'or', 'not', 'is',
      'do', 'all', 'race', 'race_ok', 'scope', 'fork', 'with_timeout',
      'needs', 'fails', 'given', 'forall', 'allows', 'linear', 'requires', 'ensures', 'deriving', 'provides', 'default', 'shareable',
      'impl', 'extern', 'view', 'as',
    ),
    boolean: $ => choice('true', 'false'),
    self: $ => choice('self', 'result'),

    type: $ => /[A-Z][A-Za-z0-9_]*/,
    identifier: $ => /[a-z_][A-Za-z0-9_]*/,
    number: $ => /[0-9][A-Za-z0-9_]*(\.[0-9][A-Za-z0-9_]*)?/,
    character: $ => /'(\\u\{[0-9a-fA-F]+\}|\\x[0-9a-fA-F]{2}|\\.|[^'\\\n])'/,

    // These win over a comment, which `"--all"` would otherwise start.
    string: $ => seq('"', repeat(choice($.escape, $.hole, $.variable, $._text)), choice(token.immediate('"'), token.immediate(/\n/))),
    _text: $ => token.immediate(prec(3, /[^"\\$\n]+|\$/)),
    // `"""` with holes, over several lines; and `r".."`, `r#".."#`, `b".."` and `c".."` without.
    text: $ => seq('"""', repeat(choice($.escape, $.hole, $.variable, $._lines)), token.immediate(prec(5, '"""'))),
    _lines: $ => token.immediate(prec(3, /[^"\\$]+|\$|"/)),
    raw: $ => token(choice(/r"[^"]*"/, /r#"([^"]|"[^#])*"#/, /[bc]"([^"\\\n]|\\.)*"/)),
    // `@inline`, and the type in `f @u64(x)`: the queries tell them apart.
    attribute: $ => /@[a-z_][A-Za-z0-9_.]*/,
    escape: $ => token.immediate(prec(4, choice(/\\./, '$$'))),
    variable: $ => token.immediate(prec(4, /\$[A-Za-z_][A-Za-z0-9_]*/)),
    hole: $ => seq(token.immediate(prec(4, '${')), repeat($._token), '}'),

    operator: $ => choice('->', '|>', '??', '==', '!=', '<=', '>=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '<<=', '>>=', '@', '..=', '..', '<<', '>>',
      '=', '|', '+', '-', '*', '/', '%', '<', '>', '&', '^', '~', '\\', '?'),
    punctuation: $ => choice(',', ':', ';', '.'),
    stray: $ => choice('&&', '||', '!', '#', '`'),

    doc: $ => token(prec(2, /---([^-\n][^\n]*)?/)),
    comment: $ => token(prec(1, /--[^\n]*/)),
  },
});
