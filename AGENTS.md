# How we build: this repository

Start at [How we build](HOW-WE-BUILD.md), then the [README](README.md) index. Nothing here is true only of one product.

- This repository is public: no secret, price, customer data or product text goes in it.
- A change goes to `main` directly or by a pull request you merge yourself. No review comes first. `check.sh` runs after the push and reports; a red run is a fault to fix, never a hold.
- Code uses these files, so keep them working: `size-hook/`, `board/`, `model-registry/`, `product-reads/style-lock.py`, `library/juku-style.md` and `library/juku-style.css`.
