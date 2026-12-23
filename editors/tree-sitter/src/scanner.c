// Raw strings with a fence of any length: `r#"..."#`, `r##"..."##` and so on. The closing fence has as
// many `#` as the opening one, which a grammar can't count.
#include "tree_sitter/parser.h"

enum { FENCED };

void *tree_sitter_mbl_external_scanner_create(void) { return NULL; }
void tree_sitter_mbl_external_scanner_destroy(void *payload) { (void)payload; }
unsigned tree_sitter_mbl_external_scanner_serialize(void *payload, char *buffer) {
  (void)payload; (void)buffer;
  return 0;
}
void tree_sitter_mbl_external_scanner_deserialize(void *payload, const char *buffer, unsigned length) {
  (void)payload; (void)buffer; (void)length;
}

bool tree_sitter_mbl_external_scanner_scan(void *payload, TSLexer *lexer, const bool *valid) {
  (void)payload;
  if (!valid[FENCED]) return false;
  while (lexer->lookahead == ' ' || lexer->lookahead == '\t' || lexer->lookahead == '\n' || lexer->lookahead == '\r')
    lexer->advance(lexer, true);
  if (lexer->lookahead != 'r') return false;
  lexer->advance(lexer, false);
  unsigned fence = 0;
  while (lexer->lookahead == '#') {
    lexer->advance(lexer, false);
    fence++;
  }
  // `r".."` has no fence, and the grammar reads it.
  if (fence == 0 || lexer->lookahead != '"') return false;
  lexer->advance(lexer, false);
  while (!lexer->eof(lexer)) {
    if (lexer->lookahead != '"') {
      lexer->advance(lexer, false);
      continue;
    }
    lexer->advance(lexer, false);
    unsigned found = 0;
    while (found < fence && lexer->lookahead == '#') {
      lexer->advance(lexer, false);
      found++;
    }
    if (found == fence) {
      lexer->result_symbol = FENCED;
      return true;
    }
  }
  return false;
}
