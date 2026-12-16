package config

import "testing"

func TestLoadWithoutSessionKey(t *testing.T) {
	for name, value := range map[string]string{
		"STRAVA_CLIENT_ID":     "client-id",
		"STRAVA_CLIENT_SECRET": "client-secret",
		"REDIRECT_URI":         "http://localhost:3000/user_token_exchange",
		"WEBHOOK_URI":          "http://localhost:3000/webhook",
		"VERIFY_TOKEN":         "verify-token",
		"DATABASE_PATH":        "postgres://localhost/wanderwell",
		"SERVER_PORT":          ":3000",
		"FRONTEND_URL":         "http://localhost:8080",
		"SESSION_SECRET":       "session-secret",
		"SESSION_KEY":          "",
		"ADMIN_USER_ID":        "",
	} {
		t.Setenv(name, value)
	}

	if _, err := Load(); err != nil {
		t.Fatalf("Load without SESSION_KEY: %v", err)
	}
}
