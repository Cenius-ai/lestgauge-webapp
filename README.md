# LestGauge — complete Full-stack app command-line tool example app

**LestGauge** is Apache-2.0-licensed and fully open-source: a command-line tool written in Full-stack app that you can run, modify, and ship commercially without restrictions. LestGauge is a single-file, standard-library-only Python CLI for watchmakers: it computes the required hairspring length from lathe measurements, prints a beat-rate balance wheel reference table, and keeps a local log…. Grab LestGauge from this repo and self-host it, or [remix it on cenius.ai](https://cenius.ai/marketplace/p/lestgauge?ref=gh&utm_campaign=lestgauge-webapp) — the platform grants full rebrand rights on every change.


[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE) ![Stack](https://img.shields.io/badge/Stack-Full--stack%20app-3b82f6) [![Built with cenius.ai](https://img.shields.io/badge/Built%20with-cenius.ai-8b5cf6)](https://cenius.ai)

[![Open in cenius.ai](https://img.shields.io/badge/▶%20Open%20%26%20edit%20in-cenius.ai-8b5cf6?style=for-the-badge)](https://cenius.ai/marketplace/p/lestgauge?ref=gh&utm_campaign=lestgauge-webapp)

> **▶ [Open & edit in cenius.ai](https://cenius.ai/marketplace/p/lestgauge?ref=gh&utm_campaign=lestgauge-webapp)** — one click to an editable workspace: describe changes in plain English, get an instant preview, one-click deploy and host. Modifications made on the platform come with full rebrand & relicense rights.

_Local clone? See [Quick start](#quick-start) below. cenius.ai is the zero-setup path._

## Demo

![LestGauge demo — command-line tool built with Full-stack app](.github/media/hero.gif)

▶ **[Video walkthrough](https://cenius.ai/marketplace/p/lestgauge?ref=gh&utm_campaign=lestgauge-webapp)** — see the app in action on the cenius.ai project page · [MP4 file](.github/media/demo.mp4)

## Screenshots

<img src=".github/media/shot-1.png" width="32%" alt="LestGauge command-line tool screenshot 1"/>

## Quick start

```bash
./install.sh   # installs dependencies + seeds demo data
```

See [`INSTALL.md`](INSTALL.md) for full setup and usage instructions.

## Usage guide

Three screens, one per bench job. Every screen carries its own heading, so a captured
transcript is readable on its own.

- [Scroll to hairspring](#1-hairspring-length)
- [Scroll to beat rates](#2-balance-wheel-beat-rates)
- [Scroll to curve log](#3-terminal-curve-adjustment-log)

---

### 1. Hairspring length

`lestgauge hairspring [--diameter MM] [--coils N]`

Computes the developed helix length

```
L = pi * coils * (diameter / 2)
```

rounded to two decimals and printed in millimetres next to the formula with the
values substituted in.

#### Populated - flag invocation

```
$ lestgauge hairspring --diameter 28 --coils 12
lestgauge - hairspring length
--------------------------------------------------------------------------
  formula   L = pi * 12 * (28 / 2)
  inputs    diameter 28 mm, coils 12
--------------------------------------------------------------------------
* length    527.79 mm
--------------------------------------------------------------------------
  developed helix length at mean radius diameter / 2
```

#### Populated - prompted invocation

With no flags, the two measurements are prompted for, one at a time, and validated
exactly like the flags:

```
$ lestgauge hairspring
Diameter (mm): 28
Coils: 12
lestgauge - hairspring length
...
* length    527.79 mm
```

A prompt appears only for the value you did not pass:

```
$ lestgauge hairspring --coils 12
Diameter (mm): 28
...
```

#### Error state

One line on stderr, exit code 1, and no length is printed:

_Full guide: [`USAGE.md`](USAGE.md)_

## Features

- Hairspring length calculator
- Beat rate balance wheel table
- Terminal curve adjustment log

## Architecture

Run `./install.sh` once to install packages and populate demo data — the app is ready to use immediately after. The Full-stack app codebase (21 files) is self-contained — no external services needed to evaluate it. Top-level layout: `tests/`. Installation walkthrough: [`INSTALL.md`](INSTALL.md).

## FAQ

### What does it take to self-host LestGauge?

It runs entirely on your own machine. Clone, run `./install.sh`, and follow [`INSTALL.md`](INSTALL.md) — the whole stack is in this repo, no external dependencies required.

### How can I customize LestGauge without editing code?

[cenius.ai](https://cenius.ai/marketplace/p/lestgauge?ref=gh&utm_campaign=lestgauge-webapp) handles the implementation. Tell it what you want in everyday words, pick up the updated build. No coding needed.

### Can I remove the LestGauge name and use my own?

White-labeling is supported: fork the MIT-licensed source and rebrand it yourself, or use [cenius.ai](https://cenius.ai/marketplace/p/lestgauge?ref=gh&utm_campaign=lestgauge-webapp) to make changes in a guided workspace — platform modifications come with full rebrand rights.

### How is LestGauge built technically?

Full-stack app. The full source in this repository is exactly what the app runs. Highlights include beat rate balance wheel table.

### Can I use LestGauge in a commercial project?

Yes. The code is Apache-2.0-licensed — use it, modify it, and ship it commercially. See [LICENSE](LICENSE).

## License & rebranding

Released under the [Apache License 2.0](LICENSE) (© 2026 Cenius AI) — free for personal and commercial use. The Cenius name/logo are trademarks (see NOTICE).

**Need a customized version?** [Remix this app on cenius.ai](https://cenius.ai/marketplace/p/lestgauge?ref=gh&utm_campaign=lestgauge-webapp) — modifications made on the platform come with **full rebrand & relicense rights** over your derivative.

## Built with cenius.ai

This entire application — code, design, seeded demo data — was generated on **[cenius.ai](https://cenius.ai)** from a plain-English description.

- 🚀 [Build your own app on cenius.ai](https://cenius.ai)
- 🎛️ [Remix LestGauge on the marketplace](https://cenius.ai/marketplace/p/lestgauge?ref=gh&utm_campaign=lestgauge-webapp) — open it in a workspace, prompt for changes, and ship your own version.

More open-source apps: [the Cenius-ai catalog](https://github.com/Cenius-ai) · [showcase index](https://github.com/Cenius-ai/showcase)
