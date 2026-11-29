# Release a mod or skill-backed change

1. Verify target HOI4 build, required DLCs/dependencies, descriptor metadata, thumbnail, and `replace_path` settings.
2. Remove sample placeholders, staging files, private paths, secrets, logs, caches, and stray backups from the release tree.
3. Run target validators, encoding/diff checks, and stale-ID/override checks as appropriate; keep static and runtime status clearly separated.
4. Confirm licenses, third-party attribution, and redistribution rights for bundled code and assets (never bundle Paradox or third-party verification sources).
5. Ensure canonical docs and code comments match the released version.
6. Package from a clean relative-path manifest, inspect the archive contents, and record version, revision, and size. Publish tagged source releases when possible.
