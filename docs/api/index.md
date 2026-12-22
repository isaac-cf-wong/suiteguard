---
title: The checks in detail
description:
    What each check follows, what it does not, and how it is configured.
icon: material/api
---

Each check is a module of the package. Its description is the full reference for
what the check reports, what it does not follow, and which settings it reads.

- **[Spec check](spec_check.md)**: every weakening of the checks is declared,
  and changes no code with it.
- **[Base tests](base_tests.md)**: the base branch's tests pass against the pull
  request's code.
- **[Coverage](coverage_ratchet.md)**: each source file's coverage equals its
  committed baseline.
