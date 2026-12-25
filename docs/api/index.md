---
title: The checks in detail
description:
    What each check reports, what it does not see, and how it is configured.
icon: material/api
---

Each page is the full reference for one check: what it reports, what it does not
see, and which settings it reads.

- **[Spec check](spec_check.md)**: every weakening of the checks is declared,
  and changes no code with it unless the project allows that.
- **[Base tests](base_tests.md)**: the base branch's tests pass against the pull
  request's code.
- **[Coverage](coverage_ratchet.md)**: each source file's coverage equals its
  committed baseline.
