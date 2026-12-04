## Git evidence (measured 2026-12-04, not inferred)

Histories are unrelated — there is no merge base:
    $ git merge origin/main
    fatal: refusing to merge unrelated histories
    root of branch HEAD : 0e9f9a6fa66b6976a46c680162121d58a37fb058
    root of origin/main : 663c91cd315304ddaec41ff96ebcc8ec814c1175
    PR #15 base b4a603b is an ancestor of origin/main: NO

Dates:
    branch last commit  2026-09-01
    main   last commit  2026-12-04

Competing document codes already in the repository:
    CoQ-PP_26-NNN     579 filenames on main
    CoQ-PP-2026-NNNN    1 filename on main (CoQ-PP-2026-0005), and the format
                        this branch's coq_issuance.py allocates for all 92

Files: 13 changed by the branch's 8 commits, +4276 / -8
    also on main : ingestion/ecoa_runner/build_coq.py, ingestion/ecoa_runner/checkup.py
    branch only  : the other 11

Both sides evolved the two shared files independently from the same base 87dff8d:
    build_coq.py   base 418 lines -> branch 512 (+94)  -> main 523 (+105)
    checkup.py     base 196 lines -> branch 255 (+59)  -> main 240 (+44)

Cherry-pick trial onto origin/main in a throwaway worktree, no -X flags:
    a80e2eb clean | 276407e clean | c38e1fa clean | f467bcd clean | 01a85f6 clean
    0be16f4 CONFLICT  ingestion/ecoa_runner/build_coq.py
    8f116df clean
    17e5b7b CONFLICT  coq_issuance_schedule.html, ingestion/ecoa_runner/coq_issuance.tsv
  (With -X theirs all 8 apply "cleanly" — by overwriting main's newer build_coq.py
   and checkup.py with the three-month-old branch versions. That is the trap.)

The database is not in the repository: ingestion/ecoa_runner/ecoa.sqlite is gitignored
(.gitignore:19). The recovered data is nonetheless reproducible from committed artifacts:
recaptured_codes.json holds every re-read code with both model readings, and
fill_dates_from_filename.py regenerates all 17 dates deterministically from the filenames.

PR #15: open, draft, 0 review threads, 0 comments, 0 check runs, mergeable_state "dirty".
