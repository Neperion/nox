- **A `Vec` keeps all its numbers over a call that takes a large struct by
  value.** On ARM (Macs too), in optimized builds, a value of 16 bytes that
  was needed after a call with an argument of more than 192 bytes, passed by
  value, could come back with only its first half.
