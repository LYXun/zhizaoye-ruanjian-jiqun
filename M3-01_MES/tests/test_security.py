"""安全单元测试：PBKDF2、HMAC 令牌、RBAC 默认 DENY、电子签名摘要。"""
from __future__ import annotations

import time
import unittest

from app.errors import MesError
from app.security import (ROLE_PERMISSIONS, digest_signature, hash_password,
                          issue_token, require_permission, verify_password, verify_token)


class TestSecurity(unittest.TestCase):
    def test_password_hash_and_verify(self):
        hashed = hash_password("Mes@2026!", 10000)
        self.assertTrue(hashed.startswith("pbkdf2_sha256$10000$"))
        self.assertNotIn("Mes@2026!", hashed)
        self.assertTrue(verify_password("Mes@2026!", hashed))
        self.assertFalse(verify_password("wrong", hashed))
        self.assertFalse(verify_password("Mes@2026!", "corrupt"))

    def test_token_issue_verify_and_tamper(self):
        token, jti = issue_token({"sub": "admin", "roles": ["ADMIN"], "perms": ["master.read"]},
                                 "test-secret", 3600)
        claims = verify_token(token, "test-secret")
        self.assertEqual(claims["jti"], jti)
        self.assertEqual(claims["sub"], "admin")
        head, body, sig = token.split(".")
        with self.assertRaises(MesError) as ctx:
            verify_token(f"{head}.{body}.{sig[:-2]}aa", "test-secret")
        self.assertEqual(ctx.exception.code, "AUTH_TOKEN_INVALID")

    def test_token_expiry(self):
        token, _ = issue_token({"sub": "admin"}, "test-secret", -10)
        with self.assertRaises(MesError) as ctx:
            verify_token(token, "test-secret")
        self.assertEqual(ctx.exception.code, "AUTH_TOKEN_EXPIRED")

    def test_rbac_default_deny(self):
        claims = {"sub": "viewer", "roles": ["VIEWER"], "perms": ROLE_PERMISSIONS["VIEWER"]}
        require_permission(claims, "master.read")
        with self.assertRaises(MesError) as ctx:
            require_permission(claims, "wo.release")
        self.assertEqual(ctx.exception.code, "AUTH_FORBIDDEN")
        self.assertNotIn("admin.write", ROLE_PERMISSIONS["PLANNER"])

    def test_signature_digest_unique(self):
        a = digest_signature("quality", "RELEASE", "EBR", "EBR-1", "复核合格")
        b = digest_signature("quality", "RELEASE", "EBR", "EBR-1", "复核合格")
        self.assertNotEqual(a, b)
        self.assertEqual(len(a), 64)


if __name__ == "__main__":
    unittest.main()
