- **Downloading a package survives a busy server**: `nox fetch`, and the
  commands that fetch what is missing, ask a server that answers 429, 500,
  502, 503 or 504 again after one second and after three more. The first
  such answer used to end the build.
