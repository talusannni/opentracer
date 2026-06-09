# app/core/plugin_loader.py

from importlib.metadata import entry_points
import logging

logger = logging.getLogger(__name__)


def load_plugins():
    """
    Dynamically load installed CortexTrace plugins.
    """

    plugins = entry_points(
        group="cortextrace.plugins"
    )

    for plugin in plugins:

        try:
            register = plugin.load()

            register()

            logger.info(
                f"Loaded plugin: {plugin.name}"
            )

        except Exception as e:
            logger.exception(
                f"Failed loading plugin {plugin.name}: {e}"
            )