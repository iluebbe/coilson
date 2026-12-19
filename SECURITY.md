# Security

Please report a vulnerability privately, with "Report a vulnerability" on this repository's Security tab. Only the newest commit on `main` gets fixes.

A proof is as good as what it rests on. Rattle is an unaudited research preview, its front end is trusted and not verified, and the specifications here have had no independent review. A result that contradicts a contract is worth a report even if it looks harmless. So is a specification that says something else than the standard. If the cause is in Rattle itself, report it [there](https://github.com/anthropics/rattle).

The contracts say nothing about time. The functions don't run in constant time, so don't compare secrets with them.
