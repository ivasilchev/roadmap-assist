# Install roadmap-assist

The roadmap-assist repository on GitHub is private. pip installs the package with git,
so git must have access to the repository on each computer that installs it. This
document tells you how to give that access to a developer computer, to CI and to a
Docker build. uv cannot install the package from git, so uv installs a wheel file.
"Install with uv" tells you how.

The package needs Python 3.10 or later, git, and read access to
`github.com/ivasilchev/roadmap-assist`. It has no other dependencies.

## The dependency line

Use the HTTPS URL and a release tag in the project that uses the package. Put this line
in the `dependencies` list of its `pyproject.toml`:

```toml
dependencies = [
    "roadmap-assist @ git+https://github.com/ivasilchev/roadmap-assist@v0.2.1",
]
```

The line holds no password or token, so you can commit it. Each computer gives its own
access to git, as the sections below tell. If you use SSH keys, git can change the URL
to SSH on your computer, so the same line works for everyone.

To install the package without a project, run:

```bash
pip install "roadmap-assist @ git+https://github.com/ivasilchev/roadmap-assist@v0.2.1"
```

Do not put a token in the URL. pip can write the URL to logs and to the package
metadata.

## Install with uv

uv cannot install the package from git. The repository uses SHA-256 object ids, and uv
fetches git dependencies with SHA-1 ids only. So
`uv add git+https://github.com/ivasilchev/roadmap-assist --tag v0.2.1` fails with
`fatal: mismatched algorithms: client sha1; server sha256`. When git makes SHA-256
repositories by default, it fails with `Object ID must be exactly 40 hex characters`.
pip does not have this problem, because it uses `git clone`.

With uv, install the wheel file instead. A wheel is the built package in one file. The
workflow `.github/workflows/release.yml` attaches the wheel to the GitHub release of
each `v*` tag.

1. Download the wheel into the folder `vendor/` of your project. The GitHub CLI must have
   access to the repository, as "With the GitHub CLI and HTTPS" tells:

   ```bash
   gh release download v0.2.1 --repo ivasilchev/roadmap-assist --pattern '*.whl' --dir vendor
   ```

   The wheel is `vendor/roadmap_assist-0.2.1-py3-none-any.whl`.
2. Add the wheel as a dependency:

   ```bash
   uv add vendor/roadmap_assist-0.2.1-py3-none-any.whl
   ```

   The command writes these lines to `pyproject.toml`:

   ```toml
   [project]
   dependencies = [
       "roadmap-assist",
   ]

   [tool.uv.sources]
   roadmap-assist = { path = "vendor/roadmap_assist-0.2.1-py3-none-any.whl" }
   ```

3. Commit the wheel with `pyproject.toml` and `uv.lock`. Then CI and Docker builds
   install the package without access to the repository.

If a release has no wheel, build the wheel yourself, as "Install without access to the
repository" tells, and put it in `vendor/`.

If the repository moves to SHA-1 object ids, git installs work with uv. That move gives
every commit and tag a new id, and the owner of the repository decides it. Until then,
uv installs the wheel.

## Give access on a developer computer

Your GitHub account must have read access to the repository. Then do one of these two
procedures.

### With the GitHub CLI and HTTPS

1. Install the GitHub CLI (`gh`).
2. Run `gh auth login`, and sign in with the account that has access.
3. Run `gh auth setup-git`. This makes git use the `gh` sign-in for `https://github.com`.
4. Make sure that git can read the repository:

   ```bash
   git ls-remote https://github.com/ivasilchev/roadmap-assist
   ```

   The command prints a list of refs. If it asks for a username, step 3 did not work.

### With an SSH key

1. If your GitHub account does not have your SSH key, add the key to it.
2. Make sure that the key works:

   ```bash
   ssh -T git@github.com
   ```

   The reply names your GitHub user.
3. Tell git to use SSH for GitHub URLs:

   ```bash
   git config --global url."git@github.com:".insteadOf "https://github.com/"
   ```

4. Make sure that git can read the repository:

   ```bash
   git ls-remote https://github.com/ivasilchev/roadmap-assist
   ```

Step 3 changes every `https://github.com/` URL on your computer to SSH, for all
repositories. To undo it, run
`git config --global --unset url."git@github.com:".insteadOf`.

## Give access in GitHub Actions

The `GITHUB_TOKEN` of a workflow can read only its own repository. It cannot read
roadmap-assist. Use a fine-grained personal access token (a token that you limit to some
repositories and permissions) instead.

1. In GitHub, open Settings, then Developer settings, then Personal access tokens, then
   Fine-grained tokens.
2. Make a token with access to `ivasilchev/roadmap-assist` only, and the permission
   Contents: Read-only. Give it an expiry date.
3. In the repository of the project that uses the package, open Settings, then Secrets
   and variables, then Actions. Add the token as the secret `ROADMAP_ASSIST_TOKEN`.
4. In the workflow, add this step before the step that installs the dependencies:

   ```yaml
   - name: Give git access to roadmap-assist
     env:
       TOKEN: ${{ secrets.ROADMAP_ASSIST_TOKEN }}
     run: |
       git config --global \
         url."https://x-access-token:${TOKEN}@github.com/ivasilchev/roadmap-assist".insteadOf \
         "https://github.com/ivasilchev/roadmap-assist"
   ```

The step changes only the URL of roadmap-assist, so other GitHub URLs keep their usual
access. GitHub hides the secret in the logs.

When the token expires, the install fails with an access error. Make a new token, and
replace the secret.

A deploy key also works. A deploy key is an SSH key that has access to one repository
only. Add its public key to roadmap-assist under Settings, then Deploy keys. Then load
the private key in the workflow, for example with the `webfactory/ssh-agent` action,
and use the `insteadOf` command from "With an SSH key".

## Give access in a Docker build

Do not copy a token or an SSH key into the image. Give the build your SSH agent for one
step only.

1. Install from SSH in the Dockerfile, with the SSH mount:

   ```dockerfile
   # syntax=docker/dockerfile:1
   RUN apt-get update && apt-get install -y --no-install-recommends git openssh-client \
    && mkdir -p -m 0700 ~/.ssh && ssh-keyscan github.com >> ~/.ssh/known_hosts
   RUN --mount=type=ssh \
       git config --global url."git@github.com:".insteadOf "https://github.com/" \
    && pip install "roadmap-assist @ git+https://github.com/ivasilchev/roadmap-assist@v0.2.1"
   ```

2. Build with your SSH agent:

   ```bash
   docker build --ssh default .
   ```

Your SSH key must work on the computer that runs the build, as "With an SSH key" tells.

## Install without access to the repository

A person or a computer without access to the repository can install a wheel file.

1. On a computer with access, build the wheel from the tag:

   ```bash
   git clone --branch v0.2.1 https://github.com/ivasilchev/roadmap-assist
   cd roadmap-assist
   python3 -m pip wheel --no-deps -w dist .
   ```

   The wheel is `dist/roadmap_assist-0.2.1-py3-none-any.whl`.
2. Give the file to the other person. The release workflow attaches the same file to
   the GitHub release of the tag.
3. On the other computer, install the file:

   ```bash
   pip install roadmap_assist-0.2.1-py3-none-any.whl
   ```

## Make sure that the install works

Run these two commands in the environment where you installed the package:

```bash
roadmap --version
python -c "import roadmap_assist; print(roadmap_assist.__version__)"
```

Both print the version, for example `roadmap 0.2.1` and `0.2.1`.

To give an AI agent the skill for this version, run `roadmap skill --install` in the
project folder. README.md, "Use it with an AI agent", tells you more.

## Change to a new version

With pip:

1. Change the tag in the dependency line, for example from `@v0.2.1` to `@v0.3.0`.
2. Run `pip install` with the new line.

With uv:

1. Download the wheel of the new tag into `vendor/`, as "Install with uv" tells.
2. Run `uv add` with the path of the new wheel. It changes the path in
   `[tool.uv.sources]`.
3. Delete the old wheel from `vendor/`.

After the upgrade, run `roadmap skill --install` again, so that the skill matches the
new version.

When the version number did not change, pip does not install a git dependency again. If
you point at a branch instead of a tag, add `--force-reinstall` to get the new code.

## Problems

| Message | Cause and fix |
|---|---|
| `Repository not found` or `remote: Write access to repository not granted` | git used an account or a token without access to the repository. Make sure that `git ls-remote` works, as the sections above tell. |
| `could not read Username for 'https://github.com'` | git has no access to GitHub over HTTPS. Do "With the GitHub CLI and HTTPS" or "With an SSH key". |
| `Permission denied (publickey)` | GitHub does not know your SSH key, or the SSH agent does not have it. Run `ssh -T git@github.com` and fix the key. |
| `Bad credentials` or an access error in CI after some months | The token expired. Make a new token, and replace the secret. |
| `fatal: mismatched algorithms: client sha1; server sha256` or `Object ID must be exactly 40 hex characters` | uv tried to install the package from git. uv cannot read a SHA-256 repository. Install the wheel, as "Install with uv" tells. |
| `requires a different Python` | The environment has Python 3.9 or earlier. Use Python 3.10 or later. |
