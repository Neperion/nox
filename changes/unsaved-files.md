- **Open files see each other's unsaved text in the editor.** A file took
  those it imports from the disk: after an edit that wasn't saved, its
  errors, hovers and completions were about the text before, and "go to
  definition" could end on a wrong line. They now go by what is on the screen,
  and are brought up to date half a second after the edit.
