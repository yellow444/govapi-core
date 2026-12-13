// Package govapi provides a read-only client for the GovAPI Core v1 HTTP API.
package govapi

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"mime"
	"net/http"
	"net/url"
	"regexp"
	"strconv"
	"strings"
	"time"
)

const DefaultURL = "http://127.0.0.1:8765"

type Client struct {
	base    string
	http    *http.Client
	timeout time.Duration
}

type Options struct {
	// HTTPClient is optional. Its transport and timeout are used without mutating it.
	HTTPClient *http.Client
	// Timeout defaults to ten seconds. An earlier context deadline takes precedence.
	Timeout time.Duration
}

// NewClient constructs a client without contacting Core. An empty baseURL uses DefaultURL.
func NewClient(baseURL string, options Options) (*Client, error) {
	if baseURL == "" {
		baseURL = DefaultURL
	}
	u, err := url.Parse(baseURL)
	if err != nil || (u.Scheme != "http" && u.Scheme != "https") || u.Hostname() == "" || u.User != nil || u.ForceQuery || u.RawQuery != "" || u.Fragment != "" {
		return nil, errors.New("base URL must be an HTTP(S) URL without credentials, query, or fragment")
	}
	timeout := options.Timeout
	if timeout < 0 {
		return nil, errors.New("timeout must be positive")
	}
	if timeout == 0 {
		timeout = 10 * time.Second
	}
	client := http.Client{}
	if options.HTTPClient != nil {
		client = *options.HTTPClient
	} else {
		transport := http.DefaultTransport.(*http.Transport).Clone()
		transport.Proxy = nil
		client.Transport = transport
	}
	client.CheckRedirect = func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }
	return &Client{strings.TrimRight(u.String(), "/"), &client, timeout}, nil
}

type Reference struct {
	Country   string `json:"country"`
	ServiceID string `json:"service_id"`
	Alias     string `json:"alias"`
}

type CapabilitiesFilter struct{ Country string }
type ObservationOptions struct {
	Limit  int
	Cursor string
}

type CapabilityState string

const (
	Available     CapabilityState = "available"
	NotConfigured CapabilityState = "not_configured"
	Unsupported   CapabilityState = "unsupported"
)

type ServiceCapability struct {
	Country      string          `json:"country"`
	ServiceID    string          `json:"service_id"`
	DisplayName  string          `json:"display_name"`
	Status       CapabilityState `json:"status"`
	Observations CapabilityState `json:"observations"`
}

type Capabilities struct {
	APIVersion string              `json:"api_version"`
	Services   []ServiceCapability `json:"services"`
}

type Source struct {
	ID           string `json:"id"`
	Name         string `json:"name"`
	EvidenceMode string `json:"evidence_mode"`
}

type SourceStatus struct {
	Code  *string `json:"code"`
	Label *string `json:"label"`
}

type SourceTime struct {
	Precision string `json:"precision"`
	Value     string `json:"value"`
}

type StatusResult struct {
	APIVersion      string       `json:"api_version"`
	Ref             Reference    `json:"ref"`
	Source          Source       `json:"source"`
	Value           SourceStatus `json:"value"`
	ReadAt          time.Time    `json:"read_at"`
	SourceEventTime *SourceTime  `json:"source_event_time"`
}

type Observation struct {
	ID              string        `json:"id"`
	SubjectKind     string        `json:"subject_kind"`
	Source          Source        `json:"source"`
	Value           *SourceStatus `json:"value"`
	SourceEventTime *SourceTime   `json:"source_event_time"`
	FirstObservedAt time.Time     `json:"first_observed_at"`
}

type ObservationPage struct {
	APIVersion string        `json:"api_version"`
	Ref        Reference     `json:"ref"`
	Items      []Observation `json:"items"`
	NextCursor *string       `json:"next_cursor"`
}

type APIError struct {
	Status     int
	Code       string
	Title      string
	Retryable  bool
	RequestID  string
	RetryAfter *RetryAfter
}

type RetryAfter struct {
	Delay *time.Duration
	Date  *time.Time
}

func (e *APIError) Error() string { return fmt.Sprintf("GovAPI HTTP %d (%s)", e.Status, e.Code) }

type TransportError struct{ Err error }

func (*TransportError) Error() string   { return "unable to reach GovAPI" }
func (e *TransportError) Unwrap() error { return e.Err }

type ProtocolError struct{ Status int }

func (e *ProtocolError) Error() string {
	return fmt.Sprintf("invalid GovAPI response (HTTP %d)", e.Status)
}

type IncompatibleVersionError struct {
	Status     int
	APIVersion string
	Problem    *APIError
}

func (*IncompatibleVersionError) Error() string { return "the server does not support GovAPI API v1" }
func (e *IncompatibleVersionError) Unwrap() error {
	if e.Problem == nil {
		return nil
	}
	return e.Problem
}

var (
	countryPattern = regexp.MustCompile("^[a-z]{2}$")
	servicePattern = regexp.MustCompile("^[a-z0-9-]{1,64}$")
	aliasPattern   = regexp.MustCompile("^[a-z0-9][a-z0-9_-]{0,31}$")
)

func referencePath(operation string, ref Reference) (string, error) {
	if !countryPattern.MatchString(ref.Country) || !servicePattern.MatchString(ref.ServiceID) {
		return "", &APIError{Status: 400, Code: "invalid_argument", Title: "Invalid country or service ID"}
	}
	if !aliasPattern.MatchString(ref.Alias) {
		return "", &APIError{Status: 400, Code: "invalid_alias", Title: "Invalid alias"}
	}
	return strings.Join([]string{operation, ref.Country, ref.ServiceID, ref.Alias}, "/"), nil
}

func (c *Client) ListCapabilities(ctx context.Context, filter CapabilitiesFilter) (Capabilities, error) {
	var result Capabilities
	params := url.Values{}
	if filter.Country != "" {
		params.Set("country", filter.Country)
	}
	err := c.get(ctx, "capabilities", params, capabilitiesSchema, &result, nil)
	return result, err
}

func (c *Client) GetStatus(ctx context.Context, ref Reference) (StatusResult, error) {
	var result StatusResult
	path, err := referencePath("status", ref)
	if err != nil {
		return result, err
	}
	err = c.get(ctx, path, nil, statusSchema, &result, &ref)
	return result, err
}

func (c *Client) ListObservations(ctx context.Context, ref Reference, page ObservationOptions) (ObservationPage, error) {
	var result ObservationPage
	path, err := referencePath("observations", ref)
	if err != nil {
		return result, err
	}
	params := url.Values{}
	if page.Limit != 0 {
		params.Set("limit", strconv.Itoa(page.Limit))
	}
	if page.Cursor != "" {
		params.Set("cursor", page.Cursor)
	}
	err = c.get(ctx, path, params, observationPageSchema, &result, &ref)
	return result, err
}

func (c *Client) get(ctx context.Context, path string, params url.Values, schema check, output any, ref *Reference) error {
	ctx, cancel := context.WithTimeout(ctx, c.timeout)
	defer cancel()
	target := c.base + "/api/v1/" + path
	if len(params) != 0 {
		target += "?" + params.Encode()
	}
	request, err := http.NewRequestWithContext(ctx, http.MethodGet, target, nil)
	if err != nil {
		return &TransportError{err}
	}
	request.Header.Set("Accept", "application/json, application/problem+json")
	response, err := c.http.Do(request)
	if err != nil {
		var wrapped *url.Error
		if errors.As(err, &wrapped) {
			err = wrapped.Err
		}
		return &TransportError{err}
	}
	defer response.Body.Close()
	code := response.StatusCode
	const maxBytes = 1 << 20
	data, err := io.ReadAll(io.LimitReader(response.Body, maxBytes+1))
	if err != nil {
		return &TransportError{err}
	}
	kind, _, _ := mime.ParseMediaType(response.Header.Get("Content-Type"))
	var body map[string]any
	if len(data) > maxBytes || json.Unmarshal(data, &body) != nil || body == nil {
		return &ProtocolError{code}
	}
	if code >= 400 && code <= 599 && kind == "application/problem+json" {
		return decodeProblem(code, body, response.Header.Get("Retry-After"))
	}
	if code != http.StatusOK || kind != "application/json" {
		return &ProtocolError{code}
	}
	version, ok := body["api_version"].(string)
	if !ok {
		return &ProtocolError{code}
	}
	if version != "1" {
		return &IncompatibleVersionError{Status: code, APIVersion: version}
	}
	if ref != nil {
		got, ok := body["ref"].(map[string]any)
		if !ok || got["country"] != ref.Country || got["service_id"] != ref.ServiceID || got["alias"] != ref.Alias {
			return &ProtocolError{code}
		}
	}
	if !schema(body) || json.Unmarshal(data, output) != nil {
		return &ProtocolError{code}
	}
	return nil
}

func decodeProblem(status int, body map[string]any, retryAfter string) error {
	kind, kindOK := body["type"].(string)
	title, titleOK := body["title"].(string)
	reported, statusOK := body["status"].(float64)
	code, codeOK := body["code"].(string)
	retryable, retryableOK := body["retryable"].(bool)
	if !kindOK || !titleOK || title == "" || !statusOK || reported != float64(status) ||
		!codeOK || code == "" || !retryableOK || kind != "urn:govapi:problem:"+code {
		return &ProtocolError{status}
	}
	problem := &APIError{Status: status, Code: code, Title: title, Retryable: retryable, RetryAfter: parseRetryAfter(retryAfter)}
	if raw, present := body["request_id"]; present {
		requestID, ok := raw.(string)
		if !ok {
			return &ProtocolError{status}
		}
		problem.RequestID = requestID
	}
	if code == "unsupported_api_version" {
		return &IncompatibleVersionError{Status: status, Problem: problem}
	}
	return problem
}

func parseRetryAfter(value string) *RetryAfter {
	if value != "" && strings.Trim(value, "0123456789") == "" {
		seconds, err := strconv.ParseUint(value, 10, 64)
		if err == nil && seconds <= uint64((1<<63-1)/time.Second) {
			delay := time.Duration(seconds) * time.Second
			return &RetryAfter{Delay: &delay}
		}
	}
	if date, err := http.ParseTime(value); err == nil {
		return &RetryAfter{Date: &date}
	}
	return nil
}
