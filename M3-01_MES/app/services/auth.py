"""认证与 RBAC 服务。"""
from __future__ import annotations

from datetime import timedelta
from typing import Any

from app.errors import MesError, raise_if
from app.security import issue_token, verify_password
from app.services.common import many, one, utcnow, audit


def login(db, username: str, password: str, settings: dict[str, Any],
          *, ip: str = "", ua: str = "", trace_id: str = "") -> dict[str, Any]:
    with db.transaction(for_update=f"login:{username}") as (_, cur):
        user = one(cur, "SELECT * FROM users WHERE username=%s", (username,))
        raise_if(not user or not user["active"], "AUTH_INVALID_CREDENTIALS")
        raise_if(not verify_password(password, user["password_hash"]), "AUTH_INVALID_CREDENTIALS")
        roles = [r["code"] for r in many(cur, """
            SELECT r.code FROM roles r JOIN user_roles ur ON ur.role_id=r.id
            WHERE ur.user_id=%s ORDER BY r.code
        """, (user["id"],))]
        perms = [r["code"] for r in many(cur, """
            SELECT DISTINCT p.code FROM permissions p
            JOIN role_permissions rp ON rp.permission_id=p.id
            JOIN roles r ON r.id=rp.role_id
            JOIN user_roles ur ON ur.role_id=r.id
            WHERE ur.user_id=%s ORDER BY p.code
        """, (user["id"],))]
        sec = settings["security"]
        token, jti = issue_token(
            {"sub": username, "uid": user["id"], "name": user["display_name"],
             "roles": roles, "perms": perms},
            sec["jwt_secret"], sec["token_ttl_sec"],
        )
        cur.execute(
            """INSERT INTO sessions(jti, user_id, expires_at, ip_addr, user_agent)
               VALUES (%s,%s,%s,%s,%s)""",
            (jti, user["id"], utcnow() + timedelta(seconds=sec["token_ttl_sec"]), ip, ua),
        )
        audit(cur, actor=username, action="LOGIN", target_type="SESSION", target_id=jti,
              trace_id=trace_id, detail={"roles": roles})
        return {"access_token": token, "token_type": "Bearer",
                "expires_in": sec["token_ttl_sec"], "username": username,
                "display_name": user["display_name"], "roles": roles, "permissions": perms}


def logout(db, claims: dict[str, Any], trace_id: str = "") -> dict[str, Any]:
    actor = claims["sub"]
    with db.transaction(for_update=f"login:{actor}") as (_, cur):
        cur.execute("UPDATE sessions SET revoked_at=now() WHERE jti=%s", (claims["jti"],))
        audit(cur, actor=actor, action="LOGOUT", target_type="SESSION", target_id=claims["jti"],
              trace_id=trace_id)
        return {"revoked": claims["jti"]}


def me(db, claims: dict[str, Any]) -> dict[str, Any]:
    with db.read() as (_, cur):
        return one(cur, """
            SELECT u.id, u.username, u.display_name, u.email, u.employee_code, u.active
            FROM users u WHERE u.username=%s
        """, (claims["sub"],)) | {"roles": claims.get("roles", []),
                                  "permissions": claims.get("perms", [])}


def list_users(db) -> list[dict[str, Any]]:
    with db.read() as (_, cur):
        return many(cur, "SELECT id, username, display_name, email, employee_code, active, created_at FROM users ORDER BY id")
