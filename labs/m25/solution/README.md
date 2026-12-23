# Host disk check

The `opsgate` command checks whether a host has enough free disk. Install it, then run
`opsgate --free-gb 25`. Exit code 0 means enough headroom, 1 means
attention needed.
