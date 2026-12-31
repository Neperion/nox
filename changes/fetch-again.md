- **Downloading a package survives a busy server and a network that is away
  for a moment**: `nox fetch`, and the commands that fetch what is missing,
  ask again after one second and after three more when the server answers
  429, 500, 502, 503 or 504, or the connection fails. The first time used to
  end the build.
