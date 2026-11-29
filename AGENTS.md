# Repository Guidelines

## Project Structure & Module Organization

This repository currently contains the undergraduate hands-on proposal as a PDF at the repository root: `2026_Undergraduate_Hands_On_Proposal_IEEE_EPS_DiegoPeluffo.pdf`. There is no source-code tree, test suite, or separate asset directory. Keep the submitted proposal at the root unless the project adopts a documented directory structure. Place future source, supporting materials, and tests in clearly named directories (for example, `src/`, `assets/`, and `tests/`) rather than mixing them with the proposal.

## Build, Test, and Development Commands

No build or development commands are configured. To review the proposal locally, open it in a PDF viewer; if Poppler is installed, `pdfinfo <file.pdf>` checks document metadata and `pdftotext <file.pdf> -` extracts text for review. Re-run these checks after replacing or revising the PDF. Document any commands added with future code or automation here.

## Coding Style & Naming Conventions

There is currently no code to format or lint. Use descriptive, consistent filenames; retain the proposal's year, topic, and author in its name when issuing a revised deliverable. Keep generated or temporary files out of the repository. If code is added, follow the formatter and conventions of its language and record the relevant tools and commands in this guide.

## Testing Guidelines

No testing framework or coverage requirement is present. For document changes, check that the PDF opens, pages render correctly, and extracted text matches the intended content. For future code, add focused tests under `tests/` and document how to run them before relying on the new functionality.

## Commit & Pull Request Guidelines

Git history is unavailable in this checkout, so no established commit convention could be confirmed. Use short imperative commit subjects (for example, `Update proposal schedule`) and keep each commit focused. Pull requests should explain the change and its purpose, identify the revised files, and include rendered page screenshots when visual document changes need review. Note any validation performed and link a related issue when one exists.

## Security & Configuration

Do not commit credentials, private keys, or confidential participant information. Keep project-specific configuration and any access instructions out of public artifacts unless they are intended for publication.
