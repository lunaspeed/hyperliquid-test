"""
Slack Webhook
"""

import os
import uuid
import traceback
import json

from datetime import datetime, timezone
from typing import Any, Dict, Optional
from slack_sdk.webhook import WebhookClient

"""
Helper & Template
"""
def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

def _truncate(s: str, limit: int = 3000) -> str:
    return s if len(s) <= limit else s[-limit:]

def _nz(x: Any, default: str = "-") -> str:
    """Null-safe string."""
    if x is None:
        return default
    s = str(x)
    return s if s.strip() else default

def _fmt_json_block(obj: Any, limit: int = 2900) -> str:
    try:
        text = json.dumps(obj, ensure_ascii=False, separators=(",", ": "), indent=2)
    except Exception:
        text = str(obj)
    return f"```{_truncate(text, limit)}```"

def make_info_payload(
    *, bot: str, env: str | None, symbol: str | None,
    tag: str | None, message: str | None,
    data: Optional[Dict[str, Any]] = None,
    extra: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """ (Common Info) Build Slack payload """
    ts = _now_iso()

    def pre(obj: Any) -> dict:
        return {
            "type": "rich_text_preformatted",
            "elements": [{"type": "text", "text": str(obj)}]
        }

    lines = [
        f"bot: {_nz(bot)}",
        f"env: {_nz(env)}",
        f"symbol: {_nz(symbol)}",
        f"tag: {_nz(tag)}",
        f"time: {ts}",
    ]
    if message:
        lines.append(f"message: {message}")
    if data:
        lines.append(f"data: {json.dumps(data, ensure_ascii=False, indent=2)}")
    if extra:
        lines.append(f"extra: {json.dumps(extra, ensure_ascii=False, indent=2)}")

    blocks = [{
        "type": "rich_text",
        "elements": [
            {"type": "rich_text_section", "elements": [
                {"type": "text", "text": f"[INFO] {_nz(bot)}", "style": {"bold": True}}
            ]},
            {"type": "rich_text_preformatted", "elements": [
                {"type": "text", "text": "\n".join(lines)}
            ]}
        ]
    }]
    return {"text": f"[INFO] {bot} - {message or ''}", "blocks": blocks}

def make_error_payload(
    *, bot: str, env: str | None, symbol: str | None,
    fn: str | None, tag: str | None,
    error_message: str | None, stack: str | None,
    data: Optional[Dict[str, Any]] = None,
    extra: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """ (Error Info) Build Error Info """
    ts = _now_iso()
    event_id = uuid.uuid4().hex[:12]
    lines = [
        f"bot: {_nz(bot)}",
        f"env: {_nz(env)}",
        f"symbol: {_nz(symbol)}",
        f"function: {_nz(fn)}",
        f"tag: {_nz(tag)}",
        f"event ID: {event_id}",
        f"time: {ts}",
    ]
    if error_message:
        lines.append(f"error: {error_message}")
    if data:
        lines.append(f"data: {json.dumps(data, ensure_ascii=False, indent=2)}")
    if extra:
        lines.append(f"extra: {json.dumps(extra, ensure_ascii=False, indent=2)}")
    if stack:
        lines.append(f"stack:\n{_truncate(stack)}")

    blocks = [{
        "type": "rich_text",
        "elements": [
            {"type": "rich_text_section", "elements": [
                {"type": "text", "text": f"[ERROR] {_nz(bot)}", "style": {"bold": True}}
            ]},
            {"type": "rich_text_preformatted", "elements": [
                {"type": "text", "text": "\n".join(lines)}
            ]}
        ]
    }]
    return {"text": f"[ERROR] {bot} - {error_message or ''}", "blocks": blocks}

"""
Notifier & Service
"""
class SlackWebhookNotifier:
    def __init__(self, info_webhook: str, error_webhook: str) -> None:
        self.info_client = WebhookClient(info_webhook) if info_webhook else None
        self.error_client = WebhookClient(error_webhook) if error_webhook else None

    def post_info(self, payload: Dict[str, Any]) -> None:
        if not self.info_client:
            return
        res = self.info_client.send(text=payload.get("text"), blocks=payload.get("blocks"))
        if getattr(res, "status_code", 200) != 200:
            raise RuntimeError(f"Slack info webhook failed: {res.status_code} {getattr(res, 'body', '')}")
    def post_error(self, payload: Dict[str, Any]) -> None:
        if not self.error_client:
            return
        res = self.error_client.send(text=payload.get("text"), blocks=payload.get("blocks"))
        if getattr(res, "status_code", 200) != 200:
            raise RuntimeError(f"Slack error webhook failed: {res.status_code} {getattr(res, 'body', '')}")

class NotificationService:
    def __init__(self, notifier: SlackWebhookNotifier, bot: str | None, env: str | None, symbol: str | None):
        self.notifier = notifier
        self.bot = bot
        self.env = env
        self.symbol = symbol

    def info(
        self, *, tag: str | None, message: str | None,
        data: Optional[Dict[str, Any]] = None, extra: Optional[Dict[str, Any]] = None
    ):
        payload = make_info_payload(
            bot=self.bot, env=self.env, symbol=self.symbol, tag=tag, message=message, data=data, extra=extra
        )
        self.notifier.post_info(payload=payload)

    def error(
        self, *, fn: str | None, tag: str | None, err: BaseException | None,
        message: str | None = None, data: Optional[Dict[str, Any]] = None, extra: Optional[Dict[str, Any]] = None
    ):
        stack = "".join(traceback.format_exception(type(err), err, err.__traceback__)) if err else None
        err_msg = message or (str(err) if err else None)
        payload = make_error_payload(
            bot=self.bot, env=self.env, symbol=self.symbol, fn=fn, tag=tag,
            error_message=err_msg, stack=stack, data=data, extra=extra
        )
        self.notifier.post_error(payload=payload)

def build_notification_service(*, bot_name: str, env: str | None, symbol: str | None) -> NotificationService:
    """ Build from env variable """
    info_webhook = os.getenv("SLACK_INFO_WEBHOOK", "")
    error_webhook = os.getenv("SLACK_ERROR_WEBHOOK", "")
    notifier = SlackWebhookNotifier(info_webhook=info_webhook, error_webhook=error_webhook)

    return NotificationService(notifier=notifier, bot=bot_name, env=env, symbol=symbol)
