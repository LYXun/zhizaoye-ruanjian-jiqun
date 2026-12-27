"""安全：PBKDF2-HMAC-SHA256 口令、HMAC 签名令牌、RBAC 权限矩阵（默认 DENY）。"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any

from app.errors import MesError

PERMISSIONS: dict[str, str] = {
    "master.read": "读取主数据",
    "wo.create": "创建工单",
    "wo.release": "下发/关闭工单",
    "dispatch.create": "创建派工",
    "station.report": "工位报工",
    "parameter.write": "采集与写入工艺参数",
    "andon.raise": "触发安灯",
    "andon.respond": "响应与关闭安灯",
    "fai.record": "首件检验判定",
    "inspection.record": "特性检验录入",
    "ncr.disposition": "不合格品处置",
    "hold.release": "质量锁定电子签名放行",
    "material.issue": "领发料与齐套检查",
    "ebr.sign": "电子批记录签名",
    "trace.read": "正反向追溯与召回查询",
    "analytics.read": "OEE/KPI 报表查询",
    "audit.read": "审计日志查询",
    "admin.write": "用户与角色管理",
}

ROLE_PERMISSIONS: dict[str, list[str]] = {
    "ADMIN": list(PERMISSIONS.keys()),
    "PLANNER": ["master.read", "wo.create", "wo.release", "dispatch.create", "material.issue",
                "trace.read", "analytics.read", "audit.read"],
    "OPERATOR": ["master.read", "station.report", "parameter.write", "andon.raise", "trace.read"],
    "QUALITY": ["master.read", "fai.record", "inspection.record", "ncr.disposition",
                "hold.release", "ebr.sign", "trace.read", "analytics.read", "audit.read"],
    "SUPERVISOR": ["master.read", "wo.release", "dispatch.create", "andon.respond",
                   "material.issue", "trace.read", "analytics.read", "audit.read"],
    "VIEWER": ["master.read", "trace.read", "analytics.read"],
}


def hash_password(password: str, iterations: int = 210000) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iterations, salt_hex, digest_hex = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 bytes.fromhex(salt_hex), int(iterations))
        return hmac.compare_digest(dk.hex(), digest_hex)
    except Exception:
        return False


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def issue_token(claims: dict[str, Any], secret: str, ttl_sec: int) -> tuple[str, str]:
    now = int(time.time())
    jti = secrets.token_hex(16)
    payload = dict(claims)
    payload.update({"iat": now, "exp": now + int(ttl_sec), "jti": jti})
    head = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    body = _b64(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode())
    sig = _b64(hmac.new(secret.encode("utf-8"), f"{head}.{body}".encode("utf-8"), hashlib.sha256).digest())
    return f"{head}.{body}.{sig}", jti


def verify_token(token: str, secret: str) -> dict[str, Any]:
    try:
        head, body, sig = token.split(".")
        expected = _b64(hmac.new(secret.encode("utf-8"), f"{head}.{body}".encode("utf-8"), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            raise MesError("AUTH_TOKEN_INVALID")
        claims = json.loads(_unb64(body))
        if int(claims.get("exp", 0)) < int(time.time()):
            raise MesError("AUTH_TOKEN_EXPIRED")
        return claims
    except MesError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise MesError("AUTH_TOKEN_INVALID") from exc


def require_permission(claims: dict[str, Any], permission: str) -> None:
    perms = set(claims.get("perms") or [])
    if permission not in perms:
        raise MesError("AUTH_FORBIDDEN", {"required": permission,
                                         "roles": claims.get("roles", [])})


def digest_signature(signer: str, meaning: str, target_type: str, target_id: str, reason: str) -> str:
    material = "|".join([signer, meaning, target_type, target_id, reason, secrets.token_hex(8)])
    return hashlib.sha256(material.encode("utf-8")).hexdigest()
