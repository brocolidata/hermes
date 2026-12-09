# PDF source

Downloads a PDF with a configurable `requests.Session` and parses it with a user-defined
function using `pdfplumber`.

```yaml
sources:
  - name: bulletins
    description: Daily stock market bulletin
    type: pdf
    config:
      module_path: bulletin_parser.py   # relative to HERMES_CUSTOM_CONNECTORS_FOLDER
      parser: parse_bulletin            # function name
      session:                          # attributes set on requests.Session
        headers: {User-Agent: Mozilla/5.0}
        verify: false
        # auth: [user, pwd], proxies: {...}, cert: ..., cookies: {...}, params: {...}
      tables:
        - name: equities
          # str.format with run_context keys: start_timestamp, end_timestamp, ...
          url: "https://example.com/BCFR_{start_timestamp:%Y%m%d}.pdf"
          method: GET                   # optional
          timeout: 30                   # optional
          request_kwargs: {}            # optional extra kwargs for Session.request
          kwargs: {title: "Equities"}   # forwarded to the parser function
```

Parser function:

```python
def parse_bulletin(pdf: "pdfplumber.PDF", run_context: dict, **kwargs) -> list[dict]:
    ...
```
