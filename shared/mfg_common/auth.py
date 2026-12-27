"""身份与授权：dev/test 占位 HS256 JWT + RBAC/ABAC 默认 DENY。

生产环境由 OIDC IdP 签发 RS256 JWT 并通过 JWKS 验签（ADR-0006）；
本模块仅在 dev/test 提供可离线验证的最小实现，不承载生产密钥。
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass, field

DEV_SIGNING_KEY = "DEV-ONLY-PLACEHOLDER-NOT-FOR-PRODUCTION"  # 仅开发占位，非真实凭据

PERMISSIONS = {
    "PMO": {"READ", "APPROVE_WAVE"},
    "ARCH": {"READ", "APPROVE_CONTRACT", "APPROVE_ADR"},
    "DATA_OWNER": {"READ", "WRITE_MASTER_DATA"},
    "INTEGRATION": {"READ", "WRITE_CONTRACT", "INGEST_EVENT", "RECONCILE"},
    "SECURITY": {"READ", "AUDIT", "APPROVE_POLICY"},
    "SRE": {"READ", "DEPLOY", "ROLLBACK"},
    "QA": {"READ", "SIGN_OFF"},
    "AUDITOR": {"READ_AUDIT"},
}


@dataclass
class Principal:
    sub: str
    roles: list[str] = field(default_factory=list)
    exp: int = 0
    attrs: dict = field(default_factory=dict)
    actor_type: str = "USER"


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def issue_dev_token(principal: Principal, ttl_seconds: int = 3600) -> str:
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    now = int(time.time())
    claims = {"sub": principal.sub, "roles": principal.roles, "iat": now,
              "exp": principal.exp or now + ttl_seconds, "attrs": principal.attrs}
    payload = _b64(json.dumps(claims, ensure_ascii=False, separators=(",", ":")).encode())
    signing = f"{header}.{payload}".encode()
    sig = _b64(hmac.new(DEV_SIGNING_KEY.encode(), signing, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def verify_dev_token(token: str) -> Principal | None:
    try:
        h, p, s = token.split(".")
        expected = _b64(hmac.new(DEV_SIGNING_KEY.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(s, expected):
            return None
        claims = json.loads(_b64d(p))
        if claims.get("exp", 0) < time.time():
            return None
        return Principal(claims["sub"], claims.get("roles", []), claims["exp"], claims.get("attrs", {}))
    except Exception:
        return None


def authorize(principal: Principal | None, permission: str, *, resource_owners: set[str] | None = None,
              actor_system: str | None = None, environment: str = "dev") -> tuple[bool, str]:
    """RBAC + ABAC：默认 DENY；WRITE_MASTER_DATA 要求唯一主责系统匹配；写操作禁止 prod 占位身份。"""
    if not principal:
        return False, "UNAUTHENTICATED"
    granted = set()
    for r in principal.roles:
        granted |= PERMISSIONS.get(r, set())
    if permission not in granted:
        return False, "FORBIDDEN"
    if permission == "WRITE_MASTER_DATA":
        if not actor_system or not resource_owners or actor_system not in resource_owners:
            return False, "FORBIDDEN"
    if environment == "prod" and principal.actor_type == "SERVICE_DEV":
        return False, "FORBIDDEN"
    return True, "OK"
