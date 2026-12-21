"""Modalizy API Client."""

from __future__ import annotations

import base64
import json
import logging

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from requests import Session

from .const import AES_KEY, BASE_URL, CONNECT_URL, REQUEST_TIMEOUT
from .exceptions import BadCredentialsException, ModalizyServiceException
from .models import ModalizyItem

_LOGGER = logging.getLogger(__name__)


def _encrypt_password(password: str) -> str:
    iv = b"\x00" * 16
    padder = padding.PKCS7(128).padder()
    padded = padder.update(password.encode()) + padder.finalize()
    cipher = Cipher(algorithms.AES(AES_KEY), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    return base64.b64encode(encryptor.update(padded) + encryptor.finalize()).decode()


def _decode_jwt(token: str) -> dict:
    payload = token.split(".")[1]
    payload += "=" * (4 - len(payload) % 4)
    return json.loads(base64.b64decode(payload))


def _format_key(value: str) -> str:
    return (
        value.lower()
        .replace(" ", "_")
        .replace("-", "_")
        .replace("@", "_")
        .replace(".", "_")
        .replace("+", "_")
    )


class ModalizyClient:
    """Modalizy client."""

    def __init__(self, email: str, password: str) -> None:
        """Initialize ModalizyClient."""
        self.email = email
        self.password = password
        self.session = Session()

    def login(self) -> dict:
        """Login, select role and return user info dict."""
        _LOGGER.debug("[ModalizyClient|login] logging in as %s", self.email)
        encrypted = _encrypt_password(self.password)
        r = self.session.post(
            CONNECT_URL,
            json={"username": self.email, "password": encrypted},
            timeout=REQUEST_TIMEOUT,
        )
        _LOGGER.debug("[ModalizyClient|login] connect status=%s", r.status_code)
        if r.status_code != 200:
            raise ModalizyServiceException(f"Login HTTP {r.status_code}")

        data = r.json()
        if "access_token" not in data:
            raise BadCredentialsException("Login failed: no access_token in response")

        token = data["access_token"]
        self.session.headers.update(
            {"Authorization": f"Bearer {token}", "content-type": "application/json"}
        )

        # Step 2: get customer roles
        r2 = self.session.get(f"{BASE_URL}/getcustomerroles", timeout=REQUEST_TIMEOUT)
        _LOGGER.debug(
            "[ModalizyClient|login] getcustomerroles status=%s", r2.status_code
        )
        if r2.status_code != 200:
            raise ModalizyServiceException(f"getcustomerroles HTTP {r2.status_code}")

        logins = r2.json().get("Response", {}).get("logins", [])
        if not logins:
            raise BadCredentialsException("No customer roles found")
        _LOGGER.debug("[ModalizyClient|login] found %d login(s)", len(logins))

        # Step 3: select first role using option number
        login = logins[0]
        r3 = self.session.post(
            f"{BASE_URL}/returncustomerrole",
            json={"option": str(login["option"])},
            timeout=REQUEST_TIMEOUT,
        )
        _LOGGER.debug(
            "[ModalizyClient|login] returncustomerrole status=%s", r3.status_code
        )

        jwt = _decode_jwt(token)
        user_info = {
            "name": jwt.get("name", self.email),
            "email": jwt.get("email", self.email),
            "sub": jwt.get("sub", ""),
            "cus_id": str(login.get("cusId", "")),
            "cus_text": login.get("cusText", ""),
            "user_id": str(login.get("userId", "")),
            "user_role": login.get("userRole", ""),
        }
        _LOGGER.debug(
            "[ModalizyClient|login] logged in as %s @ %s",
            user_info["name"],
            user_info["cus_text"],
        )
        return user_info

    def _get_json(self, url: str) -> dict:
        _LOGGER.debug("[ModalizyClient|_get_json] GET %s", url)
        r = self.session.get(url, timeout=REQUEST_TIMEOUT)
        _LOGGER.debug("[ModalizyClient|_get_json] status=%s", r.status_code)
        if r.status_code == 401:
            raise BadCredentialsException("Session expired")
        if r.status_code != 200:
            raise ModalizyServiceException(f"HTTP {r.status_code} for {url}")
        data = r.json()
        _LOGGER.debug(
            "[ModalizyClient|_get_json] response keys=%s",
            list(data.keys()) if isinstance(data, dict) else type(data).__name__,
        )
        return data

    def fetch_data(self) -> dict:
        """Fetch all Modalizy data."""
        user_info = self.login()

        device_key = _format_key(f"user_{self.email}")
        device_name = user_info["name"]
        device_model = user_info.get("cus_text", "Modalizy Account")
        name_key = _format_key(device_name)

        data = {}

        # Cards list
        cards_resp = self._get_json(
            f"{BASE_URL}/getcardslist?CardType=&CardNumber=&Search=&Select=&Limit=all"
        ).get("Response", {})

        all_cards = []
        for user in cards_resp.get("users", []):
            all_cards.extend(user.get("cards", []))

        _LOGGER.debug("[ModalizyClient|fetch_data] found %d card(s)", len(all_cards))

        for card in all_cards:
            card_number = card["cardNumber"]
            card_key = _format_key(f"card_{card_number}")

            # Card detail (budget, services, etc.)
            detail = self._get_json(
                f"{BASE_URL}/getcarddetail?CardNumber={card_number}"
            ).get("Response", {})

            avail_budget = detail.get("availBudget", card.get("availBudget", ""))
            budget_total = detail.get("budget", "")
            try:
                avail_budget_float = float(avail_budget) if avail_budget else None
            except ValueError:
                avail_budget_float = None

            active_services = [
                s["serviceName"]
                for s in detail.get("services", [])
                if s.get("activated")
            ]

            key = f"{name_key}_{card_key}_available_budget"
            data[key] = ModalizyItem(
                name=f"Card {card_number} - Available Budget",
                key=key,
                type="budget",
                translation_key="available_budget",
                device_key=device_key,
                device_name=device_name,
                device_model=device_model,
                state=avail_budget_float,
                extra_attributes={
                    "card_number": card_number,
                    "card_type": card.get("cardType", ""),
                    "category": card.get("categoryName", ""),
                    "budget_total": budget_total,
                    "payment_frequency": detail.get("paymentFrequency", ""),
                    "card_status": detail.get("cardStatus", ""),
                    "active_services": active_services,
                },
            )

            key = f"{name_key}_{card_key}_card_status"
            data[key] = ModalizyItem(
                name=f"Card {card_number} - Status",
                key=key,
                type="card_status",
                translation_key="card_status",
                device_key=device_key,
                device_name=device_name,
                device_model=device_model,
                state=detail.get("cardStatus", card.get("cardStatus", "")),
                extra_attributes={
                    "card_number": card_number,
                    "card_type": card.get("cardType", ""),
                    "category": card.get("categoryName", ""),
                },
            )

        # Transactions
        trans_resp = self._get_json(
            f"{BASE_URL}/gettransactionslistv2?From=0&Limit=15&Search=&StartDate=&EndDate=&CardType=&UsersId="
        ).get("Response", {})

        transactions = trans_resp.get("transactions", [])
        last_transaction = transactions[0] if transactions else {}

        key = f"{name_key}_last_transaction_amount"
        data[key] = ModalizyItem(
            name="Last Transaction Amount",
            key=key,
            type="transaction",
            translation_key="last_transaction_amount",
            device_key=device_key,
            device_name=device_name,
            device_model=device_model,
            state=(
                float(last_transaction["amount"])
                if last_transaction.get("amount")
                else None
            ),
            extra_attributes={
                "date": last_transaction.get("date", ""),
                "time": last_transaction.get("time", ""),
                "service": last_transaction.get("serviceName", ""),
                "description": last_transaction.get("libelle", ""),
                "transaction_id": last_transaction.get("transactionId", ""),
                "card_number": last_transaction.get("cardNumber", ""),
                "recent_transactions": [
                    {
                        "date": t.get("date"),
                        "amount": t.get("amount"),
                        "service": t.get("serviceName"),
                        "description": t.get("libelle"),
                    }
                    for t in transactions[:10]
                ],
            },
        )

        _LOGGER.debug("[ModalizyClient|fetch_data] %d items fetched", len(data))
        return data
