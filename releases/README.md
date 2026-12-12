# Releases

One file per Developer Report release: the registry commit it read and the
registry repositories it counted. The Developer Report's pipeline writes
each file, starting with release 2027-Q1, the first release that reads the
registry. There are none yet.

`upstream/` holds a copy of each file sent to Electric Capital's
open-dev-data, written by `tools/upstream.py --record`. It is how a later
removal here is passed on to them.
