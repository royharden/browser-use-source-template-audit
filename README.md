# Browser-use source template audit

This offline study checks the declarations in one pinned Browser-use source file and prints four decisions for embedded synthetic JSON records. The decisions are labels from a pure evaluator. The checker uses only the Python standard library and reads the upstream file as text for AST parsing.

## Run locally

Use Python 3.11 or later. Retrieve `browser_use/tools/views.py` from the pinned commit and preserve its original bytes. Save it as `pinned-source/browser-use-views.py.txt` alongside this repository directory. The checker reads only that sibling file. [Pinned source file](https://github.com/browser-use/browser-use/blob/347510c5a2371264b413ca1fc889801c542e4196/browser_use/tools/views.py)

From the repository directory, run:

```text
python -I -S -B audit.py
python -I -S -B test_audit.py
```

The report emits four compact JSON lines in fixture order. If the source is missing, its bytes differ from the pinned file, or its declarations fail the AST check, the report exits with status 2 and writes `SOURCE_MISMATCH` to stderr.

The AST check covers the `NavigateAction` declaration and the `GoToUrlAction` alias at commit `347510c5a2371264b413ca1fc889801c542e4196`. Fixture results describe shape and strict input classification. Upstream declarations are credited in [Third-party notices](THIRD_PARTY_NOTICES.md).
