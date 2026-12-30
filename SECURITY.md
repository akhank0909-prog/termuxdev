# Security

TermuxDev is a development utility, not a security boundary. The local
preview is for trusted static website content only. The credential audit
and backup filters use limited heuristics and do not guarantee that
secrets are absent. Backups omit Git history and must be kept private.

If you discover a security issue, do not publish credentials or a working
exploit in a public issue. Use GitHub's private vulnerability reporting
if the maintainer enables it; otherwise ask for a private contact method
through a non-sensitive issue. Rotate exposed credentials immediately.

Package installation, repository publication and uninstall require user
confirmation; review commands and project state before proceeding.
