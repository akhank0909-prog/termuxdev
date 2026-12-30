# Contributing

Please describe the problem and the device/Termux version (no personal info).
For bugs include reproduction steps, expected behavior and actual behavior.
Never include credentials or private repository content.

Run `python3 -m unittest discover -s tests -v` before submitting changes.
Keep Python's standard library as the default and avoid unnecessary dependencies.
No commands should modify user files, credentials or Git state silently.

## First contributions

1. Search existing issues for the problem.
2. Open a bug report or feature request with a reproducible example; for an
   existing issue, comment with the change you intend to make.
3. Fork the repository and create a branch for the change.
4. Keep the change focused. Add a regression test when changing behavior.
5. Run the test suite and open a pull request describing the tests.
6. Disclose meaningful AI assistance and review any generated code.
   
Helpful starting points: test the installer on a different Android device,
improve an unclear beginner instruction, or propose a small accessibility
improvement. Only file issues for problems or ideas you actually encounter.
Please be respectful and do not post tokens, private paths or user data.
For security vulnerabilities, follow [SECURITY.md](SECURITY.md).
