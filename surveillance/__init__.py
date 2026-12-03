"""Which of Volve's daily well readings can be trusted, and why.

`data` reads the file, `context` says what each well was doing each day, the
modules in `rules` test the readings, and `trust` puts the results together in
one table with a row per well, day and reading.
"""
