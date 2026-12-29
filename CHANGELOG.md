# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/2.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.3] - 2026-12-29

### Added

* Add support for multiple markers (#15, #16)

## [0.1.2] - 2026-11-12

### Added

* Add support for Python 3.15 (#9, #10)
* Add support for extras in dependencies (#11, #12)

### Changed

* Install dependencies for testing by itself instead of `envrionment.yml` (#7, #8)
* Testing improvements (#13, #14)

## [0.1.1] - 2026-10-07

### Added

* Add GitHub Action for CI
* Add tests for CLI
* Add GitHub Action for release
* Add CHANGELOG

### Fixed

* Use `plugins.types.CondaEnvironmentSpecifier` instead of `plugins.CondaEnvironmentSpecifier` which was deprecated in conda 26.9

## [0.1.0] - 2026-09-21

* Initial release

[Unreleased]: https://github.com/m-rossi/conda-pyproject-toml/compare/0.1.3...HEAD
[0.1.3]: https://github.com/m-rossi/conda-pyproject-toml/compare/0.1.2...0.1.3
[0.1.2]: https://github.com/m-rossi/conda-pyproject-toml/compare/0.1.1...0.1.2
[0.1.1]: https://github.com/m-rossi/conda-pyproject-toml/compare/0.1.0...0.1.1
[0.1.0]: https://github.com/m-rossi/conda-pyproject-toml/releases/tag/0.1.0
