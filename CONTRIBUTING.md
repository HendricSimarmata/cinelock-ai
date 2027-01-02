# Contributing to CineLock AI

Thanks for your interest in contributing to CineLock AI — a framework for AI character consistency and cinematic production.

## Ways to contribute

- Report bugs or unexpected behavior by opening an issue with clear steps to reproduce.
- Suggest improvements or new features via an issue before starting large changes.
- Improve documentation, examples, and translations.
- Submit pull requests for fixes and small, focused improvements.

## Getting started

1. Fork this repository and clone your fork.
2. Create a branch for your change: `git checkout -b fix/short-description`.
3. Make your changes, keeping them focused on one topic per pull request.
4. Test your changes before submitting (see below).
5. Open a pull request describing what changed and why.

Tech stack: Python, with documentation in `docs/`, usage examples in `examples/`, and tests in `tests/`.

## Project-specific notes

- Run the existing test suite in `tests/` before submitting changes that touch core logic.
- Identity/reference assets are personal by nature: never commit real reference photos, private character assets, or generated media of real people. Use placeholders in examples and documentation.
- Changes to consistency logic should explain the reasoning (what variable changed, and how the result was verified) in the pull request description.

## Pull request guidelines

- Keep pull requests small and focused; unrelated changes belong in separate PRs.
- Write a clear title and description, and reference related issues (e.g. `Closes #12`).
- Match the existing code style and naming conventions of the project.
- Do not commit secrets, API keys, personal data, or generated files that do not belong in the repository.
- Be patient during review — this is a small open-source project maintained in spare time.

## Reporting issues

When reporting a bug, please include:

- What you expected to happen and what actually happened
- Steps to reproduce the problem
- Your environment (OS, browser/device, and version where relevant)
- Screenshots or logs if they help explain the issue (please remove any personal data first)

## Code of Conduct

Please note that this project is released with a [Code of Conduct](CODE_OF_CONDUCT.md).
By participating in this project you agree to abide by its terms.

## License

By contributing, you agree that your contributions will be licensed under the
[MIT License](LICENSE) that covers this project.
