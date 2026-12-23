- **Two calls made as one after an edit.** In a program built again with
  `-O safe`, `-O fast` or `-O small`, two calls alike of a procedure could
  still be made once after an edit gave it an effect (counting its calls,
  say). It took a procedure that calls it and that it calls in turn, whose
  body had taken the place of those calls.
