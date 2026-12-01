# Release Checklist

- [ ] All default offline tests pass in GitHub Actions.
- [ ] Ruff lint passes.
- [ ] Package installs on Python 3.11 and a current Python release.
- [ ] Notebook is valid nbformat and runs top-to-bottom in Kaggle with Secrets configured.
- [ ] No credentials or sensitive data in Git history, notebooks, logs, or examples.
- [ ] Scite endpoint, authentication method, and live tool schemas tested with an entitled account.
- [ ] One non-mutating live tool invocation is recorded and reviewed.
- [ ] Mutating tools are not called automatically.
- [ ] Audit log verification succeeds.
- [ ] Documentation accurately states tested and untested capabilities.
- [ ] Release notes and version metadata updated.
