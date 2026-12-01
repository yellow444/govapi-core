const serviceDirectoryEvidence = (() => {
  const operations = [
    ["submission", "Submission"],
    ["status", "Status"],
    ["provider_event", "Provider event"],
    ["addressed_notice", "Addressed notice"],
    ["receipt", "Receipt"],
    ["local_observation", "Local observation"],
  ];
  const kinds = Object.freeze({
    source_only: "Source only",
    local_fixture: "Local fixture",
    offline: "Offline",
    operator_saved: "Operator saved",
    public_read: "Official public read",
    provider_test: "Provider TEST",
    human_deferred: "Human deferred",
  });

  function rows(service) {
    if (!service || !service.operations || typeof service.operations !== "object") return null;
    return operations.map(([key, label]) => {
      const evidence = Array.isArray(service.operations[key]) ? service.operations[key] : [];
      return {
        key,
        label,
        state: evidence.length ? "recorded" : "unknown",
        evidence: evidence.map(item => ({
          kindLabel: kinds[item.kind] || "Unknown evidence kind",
          environment: typeof item.environment === "string" ? item.environment : "",
          observedAt: typeof item.observed_at === "string" ? item.observed_at : "",
        })),
      };
    });
  }

  return Object.freeze({rows});
})();

if (typeof window !== "undefined") window.serviceDirectoryEvidence = serviceDirectoryEvidence;
if (typeof module !== "undefined" && module.exports) module.exports = serviceDirectoryEvidence;

(() => {
  if (typeof document === "undefined") return;
  const directory = document.getElementById("service-directory");
  const country = document.getElementById("directory-country");
  const status = document.getElementById("directory-status");
  const results = document.getElementById("directory-services");
  let loading = false;
  const regional = new Map();

  directory.addEventListener("toggle", async () => {
    if (!directory.open || !country.disabled || loading) return;
    loading = true;
    status.textContent = "Loading the public service directory…";
    try {
      const {countries, regional_services: regions = []} = await api("/api/service-directory");
      for (const service of regions) regional.set(service.id, service);
      for (const item of countries) country.add(new Option(item.country + " (" + item.code + ")", item.code));
      country.disabled = false;
      status.textContent = "";
    } catch (error) {
      status.textContent = error.message + " Reopen the directory to retry.";
    } finally {
      loading = false;
    }
  });

  country.addEventListener("change", async () => {
    const code = country.value;
    results.replaceChildren();
    status.textContent = "";
    if (!code) return;
    status.textContent = "Looking up services…";
    try {
      const {services, alternatives, regional_service_ids: regionalIds = []} = await api("/api/service-directory/" + code);
      if (regionalIds.length) await connectedProfiles;
      if (country.value !== code) return;
      for (const id of regionalIds) {
        const service = regional.get(id);
        const section = node("section", "");
        section.append(node("h3", service.name + " regional designation"));
        section.append(node("p", service.authority + " provides the shared Madrid route for this jurisdiction."));
        if (regionalProfiles.has(service.office)) {
          const button = node("button", "Open " + service.name + " (" + service.office.toUpperCase() + ")");
          button.addEventListener("click", () => openRegionalOffice(service.office));
          section.append(button);
        }
        addSources(section, [{label: "Regional designation guide", url: service.guide}]);
        results.append(section);
      }
      for (const service of services) {
        const section = node("section", "");
        section.append(node("h3", service.name));
        const fields = node("dl", "");
        for (const [key, label] of [["submission", "Submit"], ["status", "Track"], ["notification", "Notification or receipt"], ["access", "Who can use it"]]) {
          const value = service[key];
          fields.append(node("dt", label), node("dd", value === "?" ? "Unconfirmed" : value === "—" ? "Outside this service’s scope" : value));
        }
        section.append(fields);
        addSources(section, service.sources);
        const evidenceRows = serviceDirectoryEvidence.rows(service);
        if (!evidenceRows) {
          const unknownEvidence = node("p", "Typed operation evidence is unclassified; no explicit service mapping is recorded.");
          unknownEvidence.className = "operation-evidence-unknown";
          section.append(unknownEvidence);
        } else {
          const evidenceDetails = node("details", "");
          evidenceDetails.append(node("summary", "Typed operation evidence"));
          const evidenceFields = node("dl", "");
          for (const operation of evidenceRows) {
            evidenceFields.append(node("dt", operation.label));
            const value = node("dd", "");
            if (operation.state === "unknown") {
              value.textContent = "Unknown (no typed record)";
            } else {
              const items = node("ul", "");
              items.className = "operation-evidence-list";
              for (const item of operation.evidence) {
                const entry = node("li", "");
                const label = node("span", item.kindLabel);
                label.className = "operation-evidence-kind";
                entry.append(label);
                if (item.environment) entry.append(document.createTextNode(" " + item.environment));
                if (item.observedAt) entry.append(document.createTextNode(" (observed " + item.observedAt + ")"));
                items.append(entry);
              }
              value.append(items);
            }
            evidenceFields.append(value);
          }
          evidenceDetails.append(evidenceFields);
          section.append(evidenceDetails);
        }
        const check = service.deferred_check;
        if (check) {
          const details = node("details", "");
          const instructions = node("dl", "");
          instructions.append(node("dt", "Eligible operator and access"), node("dd", check.role_and_access),
            node("dt", "What to verify"), node("dd", check.instructions));
          details.append(node("summary", "Deferred operator check"), instructions);
          addSources(details, check.additional_sources);
          section.append(details);
        }
        results.append(section);
      }
      if (alternatives.length) results.append(node("h3", "Existing tools, access and pricing"));
      for (const item of alternatives) {
        const section = node("section", "");
        section.append(node("h4", item.route), node("p", item.availability), node("p", item.access));
        addSources(section, item.sources);
        results.append(section);
      }
      status.textContent = "";
    } catch (error) {
      if (country.value === code) status.textContent = error.message;
    }
  });

  function addSources(section, sources) {
    for (const source of sources) {
      const link = node("a", source.label);
      link.href = source.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      section.append(link);
    }
  }
})();
