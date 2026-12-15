# Controlled acquisition runbook (not executed)

Read document-manifest.json. On an authorized networked research host, download only exact official URLs, without credentials, into a private directory outside the public Git checkout. For each document record requested URL, final URL, retrieval UTC, HTTP status, media type, byte length, SHA-256 and original filename. Validate expected signatures (PDF header, ZIP/XLSX container, HTML identity), reject errors/redirects to unexpected authorities, and preserve immutable bytes; verify SHA-256 again on read. No execution or extraction of software archives in this phase. No personal data. For dynamic HTML preserve the original bytes, not rendered or search-extracted text; record representation and character encoding. If bytes unavailable leave hash null. Confirm legal publication dates, effective dates and amendment chain using independent authoritative references before promoting provenance. Do not overwrite a historical version when an official URL changes; new version ID for new hash. No automatic uploads; only metadata enters public Git pending rights decision. Record per-document failure and retry status. A manually computed hash must match the stored file.

Example for one document on Windows (manual, not run):

    Invoke-WebRequest -Uri 'https://www.sunat.gob.pe/legislacion/superin/2022/040-2022.pdf' -OutFile '040-2022.pdf'
    Get-FileHash -Algorithm SHA256 '040-2022.pdf'

Use private research folder. The example only downloads and hashes; it is not full provenance certification. Once files are available, verify media/signature and metadata, then update manifest from actual observations.
