<img src="https://github.com/geertmeersman/modalizy/raw/main/custom_components/modalizy/brand/logo.png"
     alt="Modalizy Logo"
     align="right"
     style="width: 200px; margin-right: 10px;" />

# Modalizy for Home Assistant

A Home Assistant integration to monitor your **Modalizy** mobility budget card.

Make sure you use the credentials from the website https://my.modalizy.be

## Features

- 💳 Available budget sensor per card (€)
- 🔄 Card status sensor
- 🚌 Last transaction sensor with recent transaction history in attributes
- 🚲 Active services listed as attributes (public transport, train, parking, bike, ...)

---

[![Maintainer](https://img.shields.io/badge/maintainer-Geert%20Meersman-green?style=for-the-badge&logo=github)](https://github.com/geertmeersman)
[![Buy me an Omer](https://img.shields.io/badge/Buy%20me%20an%20Omer-donate-yellow?style=for-the-badge&logo=buymeacoffee)](https://www.buymeacoffee.com/geertmeersman)

[![MIT License](https://img.shields.io/github/license/geertmeersman/modalizy?style=flat-square)](https://github.com/geertmeersman/modalizy/blob/master/LICENSE)
[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5.svg?style=flat-square)](https://github.com/hacs/integration)
[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg?style=flat-square)](https://my.home-assistant.io/redirect/hacs_repository/?owner=geertmeersman&repository=modalizy&category=integration)

[![GitHub Issues](https://img.shields.io/github/issues/geertmeersman/modalizy)](https://github.com/geertmeersman/modalizy/issues)
[![Resolve Time](http://isitmaintained.com/badge/resolution/geertmeersman/modalizy.svg)](http://isitmaintained.com/project/geertmeersman/modalizy)
[![Open Issues](http://isitmaintained.com/badge/open/geertmeersman/modalizy.svg)](http://isitmaintained.com/project/geertmeersman/modalizy)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-brightgreen.svg)](https://github.com/geertmeersman/modalizy/pulls)

[![Validation Status](https://github.com/geertmeersman/modalizy/actions/workflows/validate.yml/badge.svg)](https://github.com/geertmeersman/modalizy/actions/workflows/validate.yml)
[![Python](https://img.shields.io/badge/Python-FFD43B?logo=python)](https://github.com/geertmeersman/modalizy/search?l=python)
[![Latest Release](https://img.shields.io/github/v/release/geertmeersman/modalizy?logo=github)](https://github.com/geertmeersman/modalizy/releases)
[![Downloads (latest release)](https://img.shields.io/github/downloads/geertmeersman/modalizy/latest/total)](https://github.com/geertmeersman/modalizy/releases/latest)
[![Last Commit](https://img.shields.io/github/last-commit/geertmeersman/modalizy)](https://github.com/geertmeersman/modalizy/commits)

---

## Table of contents

- [Modalizy for Home Assistant](#modalizy-for-home-assistant)
  - [Features](#features)
  - [Table of contents](#table-of-contents)
  - [Sensors](#sensors)
  - [Installation](#installation)
    - [Using the Home Assistant Marketplace (recommended)](#using-the-home-assistant-marketplace-recommended)
    - [Manual](#manual)
  - [Contributions](#contributions)
  - [Troubleshooting](#troubleshooting)
  - [Code origin](#code-origin)

## Sensors

| Sensor | Description | Attributes |
|--------|-------------|------------|
| `available_budget` | Available budget on the card (€) | `card_number`, `card_type`, `category`, `budget_total`, `payment_frequency`, `card_status`, `active_services` |
| `card_status` | Status of the card (`1` = active) | `card_number`, `card_type`, `category` |
| `last_transaction_amount` | Amount of the last transaction (€) | `date`, `time`, `service`, `description`, `transaction_id`, `card_number`, `recent_transactions` (last 10) |

## Installation

### Using the [Home Assistant Marketplace](https://www.home-assistant.io/integrations/marketplace/) (recommended)

**Click on this button:**

[![Open your Home Assistant instance and open the repository inside the Home Assistant Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg?style=flat-square)](https://my.home-assistant.io/redirect/hacs_repository/?owner=geertmeersman&repository=modalizy&category=integration)

**or follow these steps:**

1. Simply search for `Modalizy` in the Home Assistant Marketplace and install it easily.
2. Restart Home Assistant
3. Go to **Settings > Devices & Services > Integrations** and add `Modalizy`.
4. Enter your Modalizy email and password (same as https://my.modalizy.be).

### Manual Installation

1. Copy the `custom_components/modalizy` directory to `config/custom_components/modalizy` in your Home Assistant setup.
2. Restart Home Assistant.
3. Follow steps 3 and 4 from the Marketplace installation.

---

## Contributions

Contributions are welcome! Please read the [Contribution Guidelines](CONTRIBUTING.md) before submitting a PR.

---

## Troubleshooting

→ Full troubleshooting guide: [docs/troubleshooting.md](docs/troubleshooting.md)

---

## Code Origin

This integration was developed by analyzing network requests made by the Modalizy website. The goal is to monitor your mobility budget card directly in Home Assistant.

🚨 **Disclaimer:** This project is not affiliated with Modalizy or Octaplus.
