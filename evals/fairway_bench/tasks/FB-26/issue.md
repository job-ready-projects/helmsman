# CSV export allows formula injection

Vessel names come from external registries and are not trusted. A vessel named
`=HYPERLINK("http://evil.example","Click")` is written into
`/exports/vessels.csv` as is, and Excel turns it into a live link (other formulas
can exfiltrate data or, with DDE, run commands). This is "CSV injection",
OWASP-listed.

Text cells that start with `=`, `+`, `-`, `@`, tab or carriage return must be
neutralised by prefixing them with a single quote `'` in the export. Other
values are unchanged. The stored name doesn't change.
