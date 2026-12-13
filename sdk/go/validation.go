package govapi

import (
	"strings"
	"time"
)

type check func(any) bool

func object(fields map[string]check) check {
	return func(value any) bool {
		values, ok := value.(map[string]any)
		if !ok {
			return false
		}
		for name, validate := range fields {
			field, present := values[name]
			if !present || !validate(field) {
				return false
			}
		}
		return true
	}
}

func array(item check) check {
	return func(value any) bool {
		items, ok := value.([]any)
		if !ok {
			return false
		}
		for _, value := range items {
			if !item(value) {
				return false
			}
		}
		return true
	}
}

func nullable(validate check) check {
	return func(value any) bool { return value == nil || validate(value) }
}

func stringValue(value any) bool {
	_, ok := value.(string)
	return ok
}

func oneOf(choices ...string) check {
	return func(value any) bool {
		for _, choice := range choices {
			if choice == value {
				return true
			}
		}
		return false
	}
}

func timestamp(layout string, utc bool) check {
	return func(value any) bool {
		text, ok := value.(string)
		if !ok || utc && !strings.HasSuffix(text, "Z") {
			return false
		}
		_, err := time.Parse(layout, text)
		return err == nil
	}
}

var (
	capabilitySchema   = oneOf("available", "not_configured", "unsupported")
	capabilitiesSchema = object(map[string]check{
		"services": array(object(map[string]check{
			"country": stringValue, "service_id": stringValue, "display_name": stringValue,
			"status": capabilitySchema, "observations": capabilitySchema,
		})),
	})
	referenceSchema = object(map[string]check{"country": stringValue, "service_id": stringValue, "alias": stringValue})
	sourceSchema    = object(map[string]check{"id": stringValue, "name": stringValue,
		"evidence_mode": oneOf("public_read", "authorised_read", "retained_original", "local_fixture")})
	valueFields  = object(map[string]check{"code": nullable(stringValue), "label": nullable(stringValue)})
	eventFields  = object(map[string]check{"precision": oneOf("date", "local_datetime", "instant"), "value": stringValue})
	statusSchema = object(map[string]check{
		"ref": referenceSchema, "source": sourceSchema, "value": sourceStatus,
		"read_at": timestamp(time.RFC3339Nano, true), "source_event_time": nullable(eventTime),
	})
	observationFields = object(map[string]check{
		"id": stringValue, "source": sourceSchema, "first_observed_at": timestamp(time.RFC3339Nano, true),
		"subject_kind": oneOf("status", "provider_notice", "transport_acknowledgement", "filing_receipt"),
		"value":        nullable(sourceStatus), "source_event_time": nullable(eventTime),
	})
	observationPageSchema = object(map[string]check{
		"ref": referenceSchema, "next_cursor": nullable(stringValue), "items": array(observation),
	})
)

func sourceStatus(value any) bool {
	if !valueFields(value) {
		return false
	}
	fields := value.(map[string]any)
	code, _ := fields["code"].(string)
	label, _ := fields["label"].(string)
	return code != "" || label != ""
}

func eventTime(value any) bool {
	if !eventFields(value) {
		return false
	}
	fields := value.(map[string]any)
	layouts := map[string]string{
		"date": "2006-01-02", "local_datetime": "2006-01-02T15:04:05", "instant": time.RFC3339Nano,
	}
	return timestamp(layouts[fields["precision"].(string)], false)(fields["value"])
}

func observation(value any) bool {
	if !observationFields(value) {
		return false
	}
	fields := value.(map[string]any)
	return fields["subject_kind"] != "status" || fields["value"] != nil
}
