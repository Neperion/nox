- **Builds after an edit do only the edit's work.** Of the file that was
  edited, a native build checks and compiles again only the procedures the
  edit changed or may have changed the meaning of; before, it was all of
  the file's. Of the other files it no longer looks at the declarations
  either. The compiler builds in 0.16 s after an edit instead of 0.20 s.
