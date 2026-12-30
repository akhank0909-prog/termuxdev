# 1.0.0 final Android validation

Run from the unpacked 1.0 source folder, without replacing the installed command:

    python3 -m unittest discover -s tests -v
    python3 termuxdev.py menu

Expected: 30 tests and OK. The server tests intentionally log HTTP 404
for private/hidden paths. The publishing tests use mock accounts; they
do not create repositories or install packages.

Manual smoke test:

1. Choose option 1. Verify Python, Git and existing tools.
2. Choose option 2. Enter a fresh project name such as termuxdev-final-demo,
   choose landing, say y to Git initialization and switching to the project.
3. Choose option 3, accept the folder and port, then open
   http://127.0.0.1:8080 in a browser. Stop the preview with Ctrl+C.
4. Choose option 12, accept the project directory. Verify a new ZIP is
   reported under ~/termuxdev-backups.
5. Choose option 11. The new project may not yet have a commit: an audit
   without history is expected to report that limitation. Do not publish
   the test project.
6. Choose 0 to exit. From the source folder, run "bash install.sh --update"
   only after tests pass. Then run "termuxdev --version" and confirm 1.0.0.

Before publishing the final release to GitHub: use a clean clone of the
existing TermuxDev repository, transfer only the release source files
(including tests and docs), stage exact expected files, audit and test,
commit to a release branch, review the diff and merge after CI passes.
Never stage demo projects or credentials. Do not create fake downloads,
stars or contributions. The new release should be tagged only after
validation. The existing public 0.1 release remains unchanged until then.
