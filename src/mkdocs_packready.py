"""Check the completed site without modifying generated pages or fetching URLs."""

import logging

from mkdocs.config import config_options as options
from mkdocs.config.base import Config
from mkdocs.exceptions import PluginError
from mkdocs.plugins import BasePlugin, event_priority
from packready.scanner import scan

log = logging.getLogger("mkdocs.plugins.packready")


class Settings(Config):
    fail_on = options.Choice(("missing", "blockers", "never"), default="missing")
    max_findings = options.Type(int, default=20)


def describe(item):
    locations = []
    for source in item["sources"][:3]:
        where = source["file"]
        if source.get("line"):
            where += f":{source['line']}"
        locations.append(where)
    prefix = ", ".join(locations)
    message = f"{item['title']}: {item['target']}"
    if prefix:
        message = f"{prefix} - {message}"
    return "".join(c if c.isprintable() else "?" for c in message)


class PackReadyPlugin(BasePlugin[Settings]):
    @event_priority(-100)
    def on_post_build(self, *, config):
        if self.config.max_findings < 1:
            raise PluginError("packready: max_findings must be positive")
        try:
            report = scan(config.site_dir)
        except (OSError, ValueError) as exc:
            raise PluginError(f"packready: cannot scan site: {exc}") from exc
        stats = report["summary"]
        if report["coverage"]["limit_reached"] or not stats["sources"]:
            raise PluginError("packready: scan incomplete or no readable site sources")
        mode = self.config.fail_on

        def fails(item):
            if mode == "blockers":
                return item["severity"] == "blocker"
            return mode == "missing" and item["kind"] == "missing"

        findings = sorted(report["findings"], key=lambda item: not fails(item))
        failures = sum(map(fails, findings))
        log.info(
            "PackReady: %d sources, %d blockers, %d for review, %d failing policy",
            stats["sources"],
            stats["blockers"],
            stats["review"],
            failures,
        )
        for item in findings[: self.config.max_findings]:
            log.info("PackReady: %s", describe(item))
        omitted = len(findings) - self.config.max_findings
        if omitted > 0:
            log.info(
                "PackReady: %d more findings; raise max_findings to see them", omitted
            )
        if failures:
            raise PluginError(
                f"PackReady: {failures} finding(s) failed the {mode} policy. "
                f"First: {describe(findings[0])}"
            )
