package govapi

import (
	"context"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

func TestClientErrors(t *testing.T) {
	tests := []struct {
		name, media, body string
		status            int
		want              any
	}{
		{"missing required services", "application/json", "{\"api_version\":\"1\"}", 200, new(*ProtocolError)},
		{"new version", "application/json", "{\"api_version\":\"2\"}", 200, new(*IncompatibleVersionError)},
		{"rate limit", "application/problem+json", "{\"type\":\"urn:govapi:problem:rate_limited\",\"title\":\"Rate limited\",\"status\":429,\"code\":\"rate_limited\",\"retryable\":true}", 429, new(*APIError)},
		{"non-problem HTTP error", "text/plain", "oops", 502, new(*ProtocolError)},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
				w.Header().Set("Content-Type", test.media)
				w.Header().Set("Retry-After", "3")
				w.WriteHeader(test.status)
				fmt.Fprint(w, test.body)
			}))
			defer server.Close()
			client, err := NewClient(server.URL, Options{})
			if err != nil {
				t.Fatal(err)
			}
			_, err = client.ListCapabilities(context.Background(), CapabilitiesFilter{})
			if !errors.As(err, test.want) {
				t.Fatalf("got %T, want %T", err, test.want)
			}
			if problem, ok := err.(*APIError); ok {
				if problem.Code != "rate_limited" || !problem.Retryable ||
					problem.RetryAfter == nil || *problem.RetryAfter.Delay != 3*time.Second {
					t.Fatalf("unexpected API problem: %+v", problem)
				}
			}
		})
	}
}

func TestCancellation(t *testing.T) {
	client, err := NewClient("", Options{})
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	_, err = client.ListCapabilities(ctx, CapabilitiesFilter{})
	if !errors.Is(err, context.Canceled) {
		t.Fatalf("got %v, want context cancellation", err)
	}
}
