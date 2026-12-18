"""Config flow to configure the Modalizy integration."""

from abc import ABC, abstractmethod
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowHandler, FlowResult
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.helpers.typing import Undefined
import voluptuous as vol

from .client import ModalizyClient
from .const import DOMAIN, NAME
from .exceptions import BadCredentialsException, ModalizyServiceException
from .models import ModalizyConfigEntryData

_LOGGER = logging.getLogger(__name__)

DEFAULT_ENTRY_DATA = ModalizyConfigEntryData(email=None, password=None)


class ModalizyCommonFlow(ABC, FlowHandler):
    """Base class for Modalizy flows."""

    def __init__(self, initial_data: ModalizyConfigEntryData) -> None:
        """Initialize ModalizyCommonFlow."""
        self.initial_data = initial_data
        self.new_entry_data = ModalizyConfigEntryData()
        self.new_title: str | None = None

    @abstractmethod
    def finish_flow(self) -> FlowResult:
        """Finish the flow."""

    def new_data(self):
        """Construct new data."""
        return DEFAULT_ENTRY_DATA | self.initial_data | self.new_entry_data

    async def async_validate_input(self, user_input: dict[str, Any]) -> dict:
        """Validate user credentials."""
        client = ModalizyClient(
            email=user_input[CONF_EMAIL],
            password=user_input[CONF_PASSWORD],
        )
        return await self.hass.async_add_executor_job(client.login)

    async def async_step_connection_init(
        self, user_input: dict | None = None
    ) -> FlowResult:
        """Handle connection configuration."""
        errors: dict = {}

        if user_input is not None:
            user_input = self.new_data() | user_input
            try:
                user_info = await self.async_validate_input(user_input)
                self.new_title = user_info.get("name") or user_input[CONF_EMAIL]
                self.new_entry_data |= user_input
                return self.finish_flow()
            except BadCredentialsException:
                errors["base"] = "invalid_auth"
            except ModalizyServiceException:
                errors["base"] = "service_error"
            except Exception as exception:  # noqa: BLE001
                _LOGGER.debug(exception)
                errors["base"] = "unknown"

        fields = {
            vol.Required(CONF_EMAIL): TextSelector(
                TextSelectorConfig(type=TextSelectorType.EMAIL, autocomplete="email")
            ),
            vol.Required(CONF_PASSWORD): TextSelector(
                TextSelectorConfig(
                    type=TextSelectorType.PASSWORD, autocomplete="current-password"
                )
            ),
        }
        return self.async_show_form(
            step_id="connection_init",
            data_schema=vol.Schema(fields),
            errors=errors,
        )


class ModalizyOptionsFlow(ModalizyCommonFlow, OptionsFlow):
    """Handle Modalizy options."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize Modalizy options flow."""
        super().__init__(initial_data=config_entry.data)

    @callback
    def finish_flow(self) -> FlowResult:
        """Update the ConfigEntry and finish the flow."""
        new_data = DEFAULT_ENTRY_DATA | self.initial_data | self.new_entry_data
        if self.config_entry:
            self.hass.config_entries.async_update_entry(
                self.config_entry,
                data=new_data,
                title=self.new_title or Undefined,
            )
            self.hass.async_create_task(
                self.hass.config_entries.async_reload(self._config_entry_id)
            )
        return self.async_create_entry(title="", data={})

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage Modalizy options."""
        return await self.async_step_connection_init(user_input)

    async def async_step_connection_init(
        self, user_input: dict | None = None
    ) -> FlowResult:
        """Handle connection configuration."""
        errors: dict = {}

        if user_input is not None:
            user_input = self.new_data() | user_input
            try:
                user_info = await self.async_validate_input(user_input)
                self.new_title = user_info.get("name") or user_input[CONF_EMAIL]
                self.new_entry_data |= user_input
                return self.finish_flow()
            except BadCredentialsException:
                errors["base"] = "invalid_auth"
            except ModalizyServiceException:
                errors["base"] = "service_error"
            except Exception as exception:  # noqa: BLE001
                _LOGGER.debug(exception)
                errors["base"] = "unknown"

        fields = {
            vol.Required(
                CONF_EMAIL, default=self.initial_data.get(CONF_EMAIL, "")
            ): TextSelector(
                TextSelectorConfig(type=TextSelectorType.EMAIL, autocomplete="email")
            ),
            vol.Required(CONF_PASSWORD): TextSelector(
                TextSelectorConfig(
                    type=TextSelectorType.PASSWORD, autocomplete="current-password"
                )
            ),
        }
        return self.async_show_form(
            step_id="connection_init",
            data_schema=vol.Schema(fields),
            errors=errors,
        )


class ModalizyConfigFlow(ModalizyCommonFlow, ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Modalizy."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize Modalizy Config Flow."""
        super().__init__(initial_data=DEFAULT_ENTRY_DATA)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> ModalizyOptionsFlow:
        """Get the options flow for this handler."""
        return ModalizyOptionsFlow(config_entry)

    @callback
    def finish_flow(self) -> FlowResult:
        """Create the ConfigEntry."""
        return self.async_create_entry(
            title=self.new_title or NAME,
            data=DEFAULT_ENTRY_DATA | self.new_entry_data,
        )

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        """Handle a flow initialized by the user."""
        return await self.async_step_connection_init(user_input)

    async def async_step_connection_init(
        self, user_input: dict | None = None
    ) -> FlowResult:
        """Handle connection configuration with unique_id check."""
        errors: dict = {}

        if user_input is not None:
            user_input = self.new_data() | user_input
            try:
                user_info = await self.async_validate_input(user_input)
                self.new_title = user_info.get("name") or user_input[CONF_EMAIL]
                self.new_entry_data |= user_input
                await self.async_set_unique_id(f"{DOMAIN}_{user_input[CONF_EMAIL]}")
                self._abort_if_unique_id_configured()
                return self.finish_flow()
            except BadCredentialsException:
                errors["base"] = "invalid_auth"
            except ModalizyServiceException:
                errors["base"] = "service_error"
            except Exception as exception:  # noqa: BLE001
                _LOGGER.debug(exception)
                errors["base"] = "unknown"

        fields = {
            vol.Required(CONF_EMAIL): TextSelector(
                TextSelectorConfig(type=TextSelectorType.EMAIL, autocomplete="email")
            ),
            vol.Required(CONF_PASSWORD): TextSelector(
                TextSelectorConfig(
                    type=TextSelectorType.PASSWORD, autocomplete="current-password"
                )
            ),
        }
        return self.async_show_form(
            step_id="connection_init",
            data_schema=vol.Schema(fields),
            errors=errors,
        )

    async def async_step_reauth(self, user_input: dict | None = None) -> FlowResult:
        """Handle reauth."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict | None = None
    ) -> FlowResult:
        """Handle reauth confirmation."""
        errors: dict = {}

        if user_input is not None:
            try:
                user_info = await self.async_validate_input(user_input)
                self.new_title = user_info.get("name") or user_input[CONF_EMAIL]
                self.new_entry_data |= user_input
                self.hass.config_entries.async_update_entry(
                    self._get_reauth_entry(),
                    data=self.new_data(),
                    title=self.new_title,
                )
                await self.hass.config_entries.async_reload(
                    self._get_reauth_entry().entry_id
                )
                return self.async_abort(reason="reauth_successful")
            except BadCredentialsException:
                errors["base"] = "invalid_auth"
            except ModalizyServiceException:
                errors["base"] = "service_error"
            except Exception as exception:  # noqa: BLE001
                _LOGGER.debug(exception)
                errors["base"] = "unknown"

        fields = {
            vol.Required(
                CONF_EMAIL, default=self._get_reauth_entry().data.get(CONF_EMAIL, "")
            ): TextSelector(
                TextSelectorConfig(type=TextSelectorType.EMAIL, autocomplete="email")
            ),
            vol.Required(CONF_PASSWORD): TextSelector(
                TextSelectorConfig(
                    type=TextSelectorType.PASSWORD, autocomplete="current-password"
                )
            ),
        }
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(fields),
            errors=errors,
        )
