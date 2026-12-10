# Code signing policy

Haven's Windows installer is built automatically by GitHub Actions from this public repository (`.github/workflows/release.yml`), from a tagged release.

Once Haven's application to the SignPath Foundation is approved, Windows releases will use: free code signing provided by [SignPath.io](https://about.signpath.io), certificate by [SignPath Foundation](https://signpath.org).

## Team roles

| Role | Who |
| --- | --- |
| Committers and reviewers | Faiz ([your GitHub username]) |
| Approvers (approve each signing request) | Faiz |

## Rules

- Only installers built by the release workflow from this repository's source are signed.
- Every team member uses two-factor authentication on GitHub and SignPath.
- Each release lists the SHA-256 fingerprint of the installer.

## Privacy

Haven sends no data anywhere unless the user asks it to. See PRIVACY.md.
