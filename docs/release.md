# Release runbook

## Review before publication

Confirm the product name, runtime coverage for the release matrix, distribution channels, and company-site placement with the project owner. Record the scan benchmark on named hardware. Exercise the [macOS manual checks](manual-qa.md), including the macOS 14 deployment floor, before claiming support. Hosted CI is configured for Apple silicon and Intel on macOS 15, plus the CLI on Ubuntu 24.04 x86-64 and ARM64.

Check that [scripts/release-version](../scripts/release-version), [cli/Cargo.toml](../cli/Cargo.toml), and the CLI's `--version` output agree. Update the [changelog](../CHANGELOG.md) and the [installation guide](install.md) package examples. The GitHub release notes are the version's changelog section followed by the standard text about the assets, which [scripts/release-notes](../scripts/release-notes) prints: run `scripts/release-notes X.Y.Z` to preview them.

## Publish a release

A release has three steps. GitHub Actions builds and tests everything, the owner signs the Mac app on their own Mac, and GitHub Actions publishes.

1. **Tag.** Pushing a new `vX.Y.Z` tag that matches `scripts/release-version` runs **Publish release** (`publish-cli.yml`). It tests the four Rust targets, runs the Swift tests, builds the universal Mac app and keeps it, ad hoc signed, as an artifact of the run, attests build provenance for the CLI assets, and makes a **draft** release with them. The draft isn't public yet.
2. **Sign.** The owner checks out the tag on the Mac that holds the Developer ID certificate and runs `scripts/sign-mac-release --upload`. It downloads the app that step 1 built, signs and notarizes it, and uploads it to the draft as a ZIP and a disk image, as [Sign the Mac app](#sign-the-mac-app) describes.
3. **Finish.** Run **Actions → Finish release** (`finish-release.yml`) on the tag, for example with `gh workflow run finish-release.yml --ref vX.Y.Z`. It unpacks the uploaded ZIP with `unzip`, mounts the disk image, and checks both with `scripts/check-mac-app`, including that the app in each is step 1's build with nothing but the signature added. Then it waits for the `release` environment's reviewer, attests the ZIP and the disk image, adds the cask, publishes the release, updates the Homebrew tap and publishes the crate.

The published release has these assets:

- the checksummed CLI archives for both editions: `diskuse16x-<target>.tar.gz` (Basic) and `diskuse16x-pro-<target>.tar.gz` (Pro), built from the same tag for all four targets
- `diskuse16x-X.Y.Z-macos-universal.zip` and its `.sha256` file: GitHub's build, signed on the owner's Mac. Homebrew and `install.sh --app` use it.
- `DiskUse16x.dmg` and its `.sha256` file: the same signed app with a link to Applications, for people who download it. Every release uses the same name, so [releases/latest/download/DiskUse16x.dmg](https://github.com/engrmnaveed/diskuse16x/releases/latest/download/DiskUse16x.dmg) always gives the newest one. `scripts/make-mac-image` makes it.
- `.deb` and `.rpm` packages of both editions for the two Linux targets, with `.sha256` files: `diskuse16x_<arch>.deb`, `diskuse16x-pro_<arch>.deb`, `diskuse16x.<arch>.rpm` and `diskuse16x-pro.<arch>.rpm`. Each Linux CI job builds them from its archives with `scripts/package-linux.sh` and installs, switches and removes them with `scripts/check-linux-packages.py`, on the runner for `.deb` and in a Fedora container for `.rpm`.
- `diskuse16x.rb`, the Homebrew cask rendered by `scripts/render-cask` from the app ZIP's digest
- `du16x.rb` and `du16x-pro.rb`, the CLI formulas rendered by `scripts/render-formula` from the archives' digests. `scripts/check-formula.sh` installs and tests both from local archives in the macOS arm64 and Linux x86-64 CI jobs.
- `install.sh` and `install.sh.sha256`

GitHub attests every asset it builds. **Publish release** attests the CLI assets and `install.sh`, and **Finish release** attests the Mac app once it has checked the signed app against GitHub's own build, so `gh attestation verify` takes `finish-release.yml` as the Mac app's `--signer-workflow`. From 1.0.1, the Mac app is signed and notarized. Releases up to 1.0.0 were ad hoc signed, attested, and published by **Publish release** alone.

**Release artifacts** (`release-artifacts.yml`) builds and tests the CLI assets from `main` or the version tag without publishing anything.

### Homebrew tap

The cask and the CLI formulas are published through the public tap repository `engrmnaveed/homebrew-tap`, so users run `brew install --cask engrmnaveed/tap/diskuse16x` for the app and `brew install engrmnaveed/tap/du16x` (or `du16x-pro`) for the CLI. The formulas' names keep `brew install diskuse16x` pointing at the cask alone. The templates are [packaging/homebrew/diskuse16x.rb.in](../packaging/homebrew/diskuse16x.rb.in) and [packaging/homebrew/du16x.rb.in](../packaging/homebrew/du16x.rb.in).

- **One-time setup:** create `engrmnaveed/homebrew-tap` with a `Casks` folder. Generate an Ed25519 SSH key pair. Add the public key to the tap as a deploy key with write access. Store the private key as the `HOMEBREW_TAP_DEPLOY_KEY` secret in the `release` environment.
- **Each release:** **Finish release** commits `Casks/diskuse16x.rb`, `Formula/du16x.rb` and `Formula/du16x-pro.rb` to the tap after creating the release. Releases before 1.0 published the cask as `space16x`, so the job also removes `Casks/space16x.rb` and keeps `cask_renames.json` mapping it to `diskuse16x`, which moves its users over on `brew upgrade`.
- **Without the secret:** the job skips the tap update and logs a notice. Download the three `.rb` files from the release and commit them to the same paths in the tap by hand.

The install and uninstall one-liners in the README and the installation guide use `https://16xlabs.com/du16x`, which redirects (302) to `releases/latest/download/install.sh`, so they need no change when the installer does. The redirect is one line in the Caddy configuration of the owner's server. After each release, check that `curl -fsSL https://16xlabs.com/du16x` gives the same file as the release's `install.sh`, because a lapsed domain or a page in its place would break every install line. The repository was named `engrmnaveed/diskspace-16x` before 1.0. GitHub redirects that name, but releases before 1.0 are attested under it.

### crates.io

The last step of **Finish release** runs `cargo publish --locked` from `cli/` when the `release` environment has a `CARGO_REGISTRY_TOKEN` secret. Without the secret, it logs a notice and skips. CI runs `cargo package --locked` in the Linux x86-64 job, so a release can't fail to package.

- **One-time setup:** sign in to [crates.io](https://crates.io/) with GitHub and verify an email address. Under **Account Settings → API Tokens**, create a token with the **publish-new** and **publish-update** scopes, limited to the crate `diskuse16x`. Store it as the `CARGO_REGISTRY_TOKEN` secret in the `release` environment. After the first publish, you can narrow the token to **publish-update**, or switch to crates.io's trusted publishing.
- **Each release:** the step runs `scripts/publish-crate`, which publishes the tagged version once and skips a version crates.io already has. crates.io keeps every version for good: a broken one can only be yanked.
- **A release published without the token:** add the secret, then run **Actions → Publish crate** with the release's tag, such as `v1.0.0`. It checks out that tag in the `release` environment and runs the same steps as the script, written into the workflow so that tags made before the script existed work too. It fails clearly if the secret is still missing.

### One-time repository settings

These settings live on GitHub, not in the repository. Set them before the next tag:

- **Environments → `release`:** add yourself, or the release owners, as required reviewers, and leave **Prevent self-review** off so you can approve runs you start. Under **Deployment branches and tags**, allow only tags matching `v*` and the branch `main`, which **Publish crate** runs from. Without reviewers, **Finish release** publishes as soon as it runs, and the environment's secrets (`HOMEBREW_TAP_DEPLOY_KEY`, `CARGO_REGISTRY_TOKEN`) are open to any workflow that names it.
- **Rules → Rulesets:** protect tags matching `v*` from creation, update, and deletion by anyone outside the release owners. Protect `main` with required pull requests and the CI status checks.
- **Settings → General → Releases:** enable immutable releases, so published assets and their tags can't be replaced.
- **Security → Private vulnerability reporting** Enable it to accept reports through GitHub. [Security policy](../SECURITY.md)
- **Security → Dependabot:** enable alerts and security updates. [.github/dependabot.yml](../.github/dependabot.yml) schedules weekly version updates for Cargo and GitHub Actions.

## Sign the Mac app

Signing is local and opt-in. Everything builds, tests and runs unsigned: `scripts/package-macos.sh` signs ad hoc, and GitHub Actions never holds a certificate or a notary credential. Only the owner signs, on their own Mac, with `scripts/sign-mac-release`. Sessions never touch the keychain, certificates or credentials, and never open a signed build. The Team ID, Apple ID, certificates and credentials stay out of the repository, commit messages, pull requests and logs. `scripts/check-signing-material` looks for them before every pull request and in CI, and names the place, never the value.

The app needs no entitlements, no provisioning profile and no Installer certificate. It is one executable, with no frameworks, helpers or login items, and it ships as a ZIP.

### One-time setup on the signing Mac

1. The login keychain holds the **Developer ID Application** certificate with its private key. The certificate belongs to the Apple Developer team, not to one app, so the one the owner's other Mac apps use works here too.
2. Make an app-specific password for the Apple Account, named after its use, such as `notarytool`.
3. In your own Terminal, store it in a keychain profile. `notarytool` asks for what's missing, so nothing lands in the shell history, and it checks the credentials before saving them. One profile serves every app.

   ```sh
   xcrun notarytool store-credentials "<profile name>"
   ```

4. Copy `signing.local.env.example` to `signing.local.env`, which git ignores, and fill in the Team ID and the profile name.

### What the script does

`scripts/sign-mac-release` runs only in your own Terminal, never in CI. It reads `signing.local.env`, checks that the checkout is clean, and finds the one valid Developer ID Application identity of that team. With `--upload`, from the version tag, it asks before it downloads the app that **Publish release** built from that tag (`scripts/github-mac-build`). Without `--upload`, from a clean `main`, it's a test run that builds the app on your Mac and uploads nothing. It signs a copy of the app with the hardened runtime and a secure timestamp. At macOS's prompt to use the key, enter your login password and choose **Allow**, not **Always Allow**.

It asks before it sends the app to Apple's notary service with your keychain profile. Once Apple accepts it, the script staples the ticket and asks Gatekeeper with `syspolicy_check distribution`. It then packs `dist/diskuse16x-X.Y.Z-macos-universal.zip` with `ditto`, without resource forks, extended attributes or ACLs, unpacks it with `unzip` as Homebrew does, and checks it again. Builds on a Mac carry a `com.apple.provenance` attribute, and a plain `ditto -c -k` keeps attributes as AppleDouble `._` files, which `unzip` puts inside the bundle, breaking its signature. `scripts/archive-macos.sh` packs the unsigned ZIP in CI the same way.

Then it makes `dist/DiskUse16x.dmg` from the stapled app, signs the image with the same identity and the identifier `com.16xbrains.diskuse16x.dmg`, sends it to Apple as a second submission, staples its ticket, and checks it and the app on it. Apple needs both submissions because a ZIP can't carry a ticket, so the app needs its own before it's packed. With `--upload`, the script asks once more and uploads the ZIP, the disk image and their `.sha256` files to the draft release.

Releases sign GitHub's build rather than a local one, so users get the app that CI's toolchain built and tested. `scripts/compare-mac-builds.py` proves it, on your Mac and again in **Finish release**: every file must match byte for byte. Only the resource seal, the notarization ticket, and the signature at the end of each half of the universal executable, with the three header fields that hold its size, may differ. CI runs its self-test on every change. GitHub keeps the build for 90 days, so sign and finish a release within that time.

It prints only its own lines and the yes or no answers of `scripts/check-mac-app`:

- for the ZIP, that it holds only the app and no AppleDouble files
- for the disk image, that it's intact, signed and stapled itself, and holds only the app and the link to Applications
- the version, and the commit the app was built from
- the same build as the unsigned one, apart from the signature
- both architectures
- the signature, and its identifier `com.16xbrains.diskuse16x`
- a Developer ID Application identity, tested by Apple's Developer ID requirement rather than the certificate's name, and of the expected team
- the hardened runtime
- a secure timestamp
- no `get-task-allow`
- notarization accepted and the ticket stapled
- Gatekeeper's verdict

Those lines are safe to share. Everything the tools say, and Apple's notary log, go to `~/Library/Logs/16xbrains signing` and stay private. The folder isn't named after the app, so an uninstaller app that removes everything it finds called DiskUse16x leaves it alone. Such an uninstaller may also remove the builds in this checkout's `dist` and `.build` folders, so don't use one on DiskUse16x while a release is in progress. If notarization fails, decide what more the script should print rather than sharing the log.

### The certificate

Renew the Developer ID Application certificate before it expires, in the Apple Developer account. Apps signed earlier keep opening, because their signatures carry a secure timestamp. A new certificate of the same team keeps the app's designated requirement, so users keep their Full Disk Access setting. Never revoke the certificate: apps signed with a revoked certificate stop opening.

While the renewed certificate and the old one are both valid, `scripts/sign-mac-release` finds two identities and stops rather than guess. Choosing the one that expires last is on the roadmap before the first renewal, due in December 2027.

- [Apple notarization guide](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution/)
- [Apple packaging guide](https://developer.apple.com/documentation/xcode/packaging-mac-software-for-distribution)
- [Creating distribution-signed code for the Mac](https://developer.apple.com/documentation/xcode/creating-distribution-signed-code-for-the-mac)

## Package the CLI locally

Build on a host matching one of the [CLI release targets](install.md#candidate-cli-targets). Install the Rustup toolchain and the target's Rust standard library. On Linux, install the platform's musl development tools and binutils. Set the target string for your host and run the packaging script from the checkout.

```sh
target=x86_64-unknown-linux-musl
(cd cli && rustup target add "$target")
scripts/package-cli.sh "$target"
scripts/package-cli.sh --pro "$target"
```

The script checks the executable's version, confirms its macOS architecture or Linux static linkage, and smoke-tests a scan before creating `dist/diskuse16x-<target>.tar.gz` and its SHA-256 file. `--pro` builds the Pro edition with `--features pro` into `dist/diskuse16x-pro-<target>.tar.gz`, and the version must end with `(pro)`. Mac CLI archives use an ad hoc signature. The Mac app is signed as [Sign the Mac app](#sign-the-mac-app) describes.

Run `scripts/check-cli.py` and `scripts/check-tui.py` against each edition's executable extracted from its archive. Both scripts read the edition from `--version`. Use a standard user account to exercise permission errors.
