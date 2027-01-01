# How we build: this repository

Start at [How we build](HOW-WE-BUILD.md), then the [README](README.md) index. Nothing here is true only of one product.

- This repository is public: no secret, price, customer data or product text goes in it.
- One chat edits this repository, the build-method CTO; every other session sends it the change (`library/changing-the-rulebook.md`).
- Its change goes to `main` directly or by a pull request it merges itself. No review comes first. `check.sh` runs after the push and reports; a red run is a fault to fix, never a hold.
- Code uses these files, so keep them working: `size-hook/`, `board/`, `model-registry/`, `product-reads/style-lock.py`, `library/juku-style.md` and `library/juku-style.css`.
