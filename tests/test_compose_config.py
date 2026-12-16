"""Check local and production Compose interpolation without starting services.

Run with: python3 -m unittest discover -s tests
"""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
URL_VARIABLES = (
    "PUBLIC_HOST", "FRONTEND_URL", "REDIRECT_URI", "WEBHOOK_URI",
    "PUBLIC_API_URL", "PUBLIC_TILE_SERVER_URL",
)


class ComposeConfigTest(unittest.TestCase):
    def compose_config(self, production=False, **variables):
        env = os.environ.copy()
        for name in URL_VARIABLES:
            env.pop(name, None)
        env.update({
            "STRAVA_CLIENT_ID": "id",
            "STRAVA_CLIENT_SECRET": "secret",
            "VERIFY_TOKEN": "verify",
            "POSTGRES_PASSWORD": "password",
            "SESSION_SECRET": "session-secret",
            "RASTER_TILE_TOKEN": "token",
            "ACME_EMAIL": "test@example.com",
            "ADMIN_USER_ID": "",
        })
        env.update(variables)
        with tempfile.NamedTemporaryFile() as env_file:
            command = ["docker", "compose", "--env-file", env_file.name,
                       "-f", "docker-compose.yml"]
            if production:
                command += ["-f", "docker-compose.prod.yml"]
            command += ["config", "--format", "json"]
            return subprocess.run(command, cwd=ROOT, env=env, text=True,
                                  capture_output=True)

    def test_local_defaults_and_overrides(self):
        result = self.compose_config()
        self.assertEqual(result.returncode, 0, result.stderr)
        services = json.loads(result.stdout)["services"]
        backend = services["backend"]["environment"]
        frontend = services["frontend"]["build"]["args"]
        self.assertEqual(backend["FRONTEND_URL"], "http://localhost:8080")
        self.assertEqual(backend["REDIRECT_URI"], "http://localhost:3000/user_token_exchange")
        self.assertEqual(backend["WEBHOOK_URI"], "http://localhost:3000/webhook")
        self.assertEqual(frontend["PUBLIC_API_URL"], "http://localhost:3000")
        self.assertEqual(frontend["PUBLIC_TILE_SERVER_URL"], "http://localhost:3001/vector")

        result = self.compose_config(
            FRONTEND_URL="http://custom:8080", REDIRECT_URI="http://custom/callback",
            WEBHOOK_URI="http://custom/webhook", PUBLIC_API_URL="http://custom/api",
            PUBLIC_TILE_SERVER_URL="http://custom/vector",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        services = json.loads(result.stdout)["services"]
        backend = services["backend"]["environment"]
        frontend = services["frontend"]["build"]["args"]
        self.assertEqual(backend["FRONTEND_URL"], "http://custom:8080")
        self.assertEqual(backend["REDIRECT_URI"], "http://custom/callback")
        self.assertEqual(backend["WEBHOOK_URI"], "http://custom/webhook")
        self.assertEqual(frontend["PUBLIC_API_URL"], "http://custom/api")
        self.assertEqual(frontend["PUBLIC_TILE_SERVER_URL"], "http://custom/vector")

    def test_production_uses_host_and_same_origin_paths(self):
        result = self.compose_config(
            production=True, PUBLIC_HOST="wanderwell.example.com",
            FRONTEND_URL="http://custom:8080", REDIRECT_URI="http://custom/callback",
            WEBHOOK_URI="http://custom/webhook", PUBLIC_API_URL="http://custom/api",
            PUBLIC_TILE_SERVER_URL="http://custom/vector",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        services = json.loads(result.stdout)["services"]
        backend = services["backend"]["environment"]
        frontend = services["frontend"]["build"]["args"]
        self.assertEqual(backend["FRONTEND_URL"], "https://wanderwell.example.com")
        self.assertEqual(backend["REDIRECT_URI"], "https://wanderwell.example.com/api/user_token_exchange")
        self.assertEqual(backend["WEBHOOK_URI"], "https://wanderwell.example.com/api/webhook")
        self.assertEqual(frontend["PUBLIC_API_URL"], "/api")
        self.assertEqual(frontend["PUBLIC_TILE_SERVER_URL"], "/vector")

    def test_production_requires_host(self):
        result = self.compose_config(production=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("PUBLIC_HOST is required", result.stderr)


if __name__ == "__main__":
    unittest.main()
