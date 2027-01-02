"use strict";

const byId = (id) => document.getElementById(id);
const countries = byId("countries");
const regionalOffices = byId("regional-offices");
const regionalProfiles = new Map();
const regionalSelections = new Map();
const countrySearch = byId("country-search");
const workspace = byId("workspace");
const form = byId("demo");
const receipt = byId("receipt");
const feedStatus = byId("feed-status");
const messages = byId("messages");
const fitEndpoint = "/api/fit-connect/applications";
const fitForm = byId("fit-send");
const fitFeedback = byId("fit-feedback");
const fitApplications = byId("fit-applications");
const fitStatus = byId("fit-status");
const fitEvents = byId("fit-events");
const ksefEndpoint = "/api/ksef-test/applications";
const ksefPanel = byId("ksef-test");
const ksefSubmit = byId("ksef-submit");
const ksefFeedback = byId("ksef-feedback");
const ksefApplications = byId("ksef-applications");
const mnotifyPanel = byId("mnotify-test");
const mnotifySubmit = byId("mnotify-submit");
const mnotifyFeedback = byId("mnotify-feedback");
const isdsPanel = byId("isds-test");
const isdsSubmit = byId("isds-submit");
const isdsFeedback = byId("isds-feedback");
const isdsEndpoint = "/api/isds-test";
const providerEndpoint = "/api/provider-status";
const providerForm = byId("provider-form");
const providerReference = byId("provider-reference");
const providerResult = byId("provider-result");
const providerEvents = byId("provider-events");
const providerCheck = byId("provider-check");
let active;
let pendingFit;
let fitSelection;
let feedSelection;
let ksefPending = false;
let mnotifyPending = false;

async function api(url, options) {
  const response = await fetch(url, options);
  const body = await response.json();
  if (!response.ok) throw new Error(body.error);
  return body;
}

function node(tag, text) {
  const element = document.createElement(tag);
  element.textContent = text;
  return element;
}

async function refreshFeed(profile) {
  const selection = {};
  feedSelection = selection;
  byId("refresh").disabled = true;
  feedStatus.textContent = "Loading the feed…";
  try {
    const feed = await api("/api/feed?country=" + encodeURIComponent(profile.id));
    if (active !== profile || feedSelection !== selection) return;
    if (!feed) {
      feedStatus.textContent = "The Bell feed is not connected.";
      return;
    }
    const environment = feed.environment.toUpperCase() +
      (feed.environment_source === "operator-declared" ? " (declared by operator)" : "");
    const platform = feed.service === "caricom-mdex" ? "CARICOM MDEX" : profile.platform;
    const label = feed.environment === "demo" ? "Demo feed" : platform + " · " + environment;
    const warning = feed.unavailable ? " · Some cases could not be refreshed. Showing archived events." : "";
    feedStatus.textContent = label + " · " + feed.organization + warning;
    messages.replaceChildren(...feed.items.map(item => {
      const row = node("li", "");
      const date = new Date(item.received_at);
      const time = node("time", Number.isNaN(date.valueOf()) ? item.received_at : date.toLocaleString());
      time.dateTime = item.received_at;
      row.append(node("strong", item.subject), time);
      return row;
    }));
  } catch (error) {
    if (active === profile && feedSelection === selection) feedStatus.textContent = error.message;
  } finally {
    if (feedSelection === selection) byId("refresh").disabled = false;
  }
}

function select(profile) {
  active = profile;
  void updateMadridArchive(profile, "");
  workspace.hidden = false;
  byId("status").hidden = true;
  byId("country").textContent = profile.country;
  byId("platform").textContent = profile.platform;
  byId("summary").textContent = profile.summary;
  byId("demo-panel").hidden = Boolean(profile.test_enabled || profile.status_enabled || ["ag", "bz"].includes(profile.id));
  byId("bz-manifest-panel").hidden = profile.id !== "bz";
  byId("bz-manifest-file").value = "";
  byId("bz-manifest-result").textContent = "";
  byId("ag-degroupage-panel").hidden = profile.id !== "ag";
  byId("ag-manifest-file").value = "";
  byId("ag-degroupage-file").value = "";
  byId("ag-degroupage-result").textContent = "";
  byId("fit-connect").hidden = !profile.test_enabled;
  ksefPanel.hidden = !(profile.id === "pl" && profile.ksef_test_enabled);
  mnotifyPanel.hidden = !(profile.id === "md" && profile.mnotify_test_enabled);
  isdsPanel.hidden = !(profile.id === "cz" && profile.isds_test_enabled);
  byId("altinn-pilot").hidden = !(profile.id === "no" && profile.correspondence_test_enabled);
  byId("ssev-pilot").hidden = !(profile.id === "bg" && profile.ssev_test_enabled);
  byId("feap-pilot").hidden = !(profile.id === "pt" && profile.feap_test_enabled);
  byId("mydata-pilot").hidden = !(profile.id === "gr" && profile.mydata_dev_enabled);
  byId("anaf-pilot").hidden = !(profile.id === "ro" && profile.anaf_test_enabled);
  byId("mdex-pilot").hidden = !profile.mdex_test_enabled;
  byId("sfec-pilot").hidden = !(profile.id === "cg" && profile.sfec_test_enabled);
  byId("edef-pilot").hidden = !(profile.id === "cd" && profile.edef_test_enabled);
  byId("emecef-pilot").hidden = !(profile.id === "bj" && profile.emecef_test_enabled);
  byId("cy-notify-pilot").hidden = !(profile.id === "cy" && profile.cy_notify_test_enabled);
  byId("io-pilot").hidden = !(profile.id === "it" && profile.io_test_enabled);
  byId("myinvois-pilot").hidden = !(profile.id === "my" && profile.myinvois_test_enabled);
  byId("nav-pilot").hidden = !(profile.id === "hu" && profile.nav_test_enabled);
  byId("sef-pilot").hidden = !(profile.id === "rs" && profile.sef_test_enabled);
  byId("vat-test").hidden = !(profile.id === "gb" && profile.vat_test_enabled);
  byId("vies-panel").hidden = !profile.vies_issuer;
  byId("vies-reference").replaceChildren();
  byId("vies-result").textContent = "";
  byId("vies-archive").hidden = true;
  byId("vies-observations").replaceChildren();
  if (profile.vies_issuer) void loadVatReferences(profile);
  byId("provider-status").hidden = !profile.status_enabled;
  if (profile.status_enabled) void loadProviderReferences(profile);
  if (profile.test_enabled) {
    byId("fit-heading").textContent = "FIT-Connect TEST application · API v" + profile.test_api_version;
    void refreshFitApplications();
  }
  if (profile.id === "pl" && profile.ksef_test_enabled) void refreshKsefApplications();
  if (profile.id === "cz" && profile.isds_test_enabled) void refreshIsdsState();
  receipt.hidden = true;
  for (const button of [...countries.children, ...regionalOffices.children]) {
    button.setAttribute("aria-pressed", String(button.dataset.country === profile.id));
  }
  byId("steps").replaceChildren(...profile.steps.map(step => {
    const entry = node("li", "");
    const link = node("a", step.source + " ↗");
    link.href = step.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    entry.append(node("h3", step.title), node("p", step.detail), link);
    return entry;
  }));
  byId("fields").replaceChildren(...Object.entries(profile.fields).map(([name, title]) => {
    const label = node("label", title);
    const input = document.createElement("input");
    input.name = name;
    input.required = true;
    input.maxLength = 120;
    input.autocomplete = "off";
    label.append(input);
    return label;
  }));
  byId("bell").hidden = !profile.bell;
  messages.replaceChildren();
  if (profile.bell) void refreshFeed(profile);
}

async function vatOperation(submit) {
  if (active?.id !== "gb" || !active.vat_test_enabled || byId("vat-submit").disabled) return;
  if (submit && !window.confirm("Submit the nine displayed synthetic values to HMRC's sandbox for the configured test taxpayer and period?")) return;
  byId("vat-submit").disabled = byId("vat-refresh").disabled = true;
  const feedback = byId("vat-feedback");
  feedback.textContent = submit ? "Submitting to the sandbox…" : "Checking the sandbox return…";
  try {
    const result = submit ? await api("/api/hmrc-vat-test/submit", {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({confirm: "submit-synthetic-vat"})
    }) : await api("/api/hmrc-vat-test/return");
    feedback.textContent = [result.state, result.operation, result.events?.[0]?.timestamp].filter(Boolean).join(" · ");
  } catch (error) {
    feedback.textContent = error.message;
  } finally {
    byId("vat-submit").disabled = byId("vat-refresh").disabled = false;
  }
}
byId("vat-submit").addEventListener("click", () => vatOperation(true));
byId("vat-refresh").addEventListener("click", () => vatOperation(false));

byId("altinn-submit").addEventListener("click", async event => {
  const button = event.currentTarget;
  if (button.disabled || active?.id !== "no" || !active.correspondence_test_enabled) return;
  if (!window.confirm("Send one synthetic correspondence to your configured Tenor organization in Altinn TT02?")) return;
  button.disabled = true;
  const feedback = byId("altinn-feedback");
  try {
    const result = await api("/api/altinn-tt02/send", {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({confirm: "send-one-altinn-tt02-message"})
    });
    feedback.textContent = result.state;
  } catch (error) {
    feedback.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

byId("io-submit").addEventListener("click", async event => {
  const button = event.currentTarget;
  if (button.disabled || active?.id !== "it" || !active.io_test_enabled) return;
  if (!window.confirm("Send one standard message to PagoPA’s test citizen? The operator’s registered email may receive a notification.")) return;
  button.disabled = true;
  const feedback = byId("io-feedback");
  try {
    const result = await api("/api/io-test/send", {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({confirm: "send-one-io-sandbox-message"})
    });
    feedback.textContent = result.state;
  } catch (error) {
    feedback.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

async function submitPreparedRequest(event, country, enabled, feedback, question, endpoint, confirmation, pending = "Submitting the sandbox invoice…") {
  const button = event.currentTarget;
  if (button.disabled || active?.id !== country || !enabled || !window.confirm(question)) return;
  button.disabled = true;
  feedback.textContent = pending;
  try {
    const result = await api(endpoint, {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({confirm: confirmation})
    });
    feedback.textContent = result.state;
  } catch (error) {
    feedback.textContent = error.message;
  } finally {
    button.disabled = false;
  }
}

byId("ssev-submit").addEventListener("click", event => submitPreparedRequest(
  event, "bg", active?.ssev_test_enabled, byId("ssev-feedback"),
  "Send one synthetic TEST message to the approved institution configured on this machine?",
  "/api/ssev-test/send", "send-one-ssev-test-message", "Sending the SSeV TEST message…"
));

for (const [country, service, currency] of [["bj", "emecef", "XOF"], ["cd", "edef", "CDF"]]) {
  for (const action of ["create", "confirm"]) {
    const creating = action === "create";
    byId(`${service}-${action}`).addEventListener("click", event => submitPreparedRequest(
      event, country, active?.[`${service}_test_enabled`], byId(`${service}-feedback`),
      creating ? `Create one synthetic 100 ${currency} sale for the configured issuer and device in DGI TEST?`
        : `Confirm this one matched 100 ${currency} TEST sale and request its fiscal security elements?`,
      `/api/${service}-test/${action}`, `${action}-one-${service}-test-sale`,
      creating ? "Creating the TEST sale…" : "Confirming the TEST sale…"
    ));
  }
}
byId("cy-notify-send").addEventListener("click", event => submitPreparedRequest(
  event, "cy", active?.cy_notify_test_enabled, byId("cy-notify-feedback"),
  "Send one synthetic email through CY Notify TEST to the controlled mailbox configured for this department?",
  "/api/cy-notify-test/send", "send-one-controlled-cy-test-email", "Sending the TEST email…"
));
byId("feap-submit").addEventListener("click", event => submitPreparedRequest(
  event, "pt", active?.feap_test_enabled, byId("feap-feedback"),
  "Send the prepared signed invoice to your controlled buyer in FE-AP preproduction?",
  "/api/feap-test/upload", "send-one-feap-test-invoice"
));
byId("mydata-submit").addEventListener("click", event => submitPreparedRequest(
  event, "gr", active?.mydata_dev_enabled, byId("mydata-feedback"),
  "Send one synthetic €1.24 service invoice for the configured Greek development seller and buyer?",
  "/api/mydata-dev/send", "send-one-mydata-dev-invoice"
));

byId("anaf-submit").addEventListener("click", event => submitPreparedRequest(
  event, "ro", active?.anaf_test_enabled, byId("anaf-feedback"),
  "Upload the prepared synthetic invoice to ANAF TEST for your selected seller and buyer?",
  "/api/anaf-test/upload", "upload-one-anaf-test-invoice"
));

byId("mdex-submit").addEventListener("click", event => submitPreparedRequest(
  event, active?.id, active?.mdex_test_enabled, byId("mdex-feedback"),
  `Request a TEST notice ID and upload the prepared synthetic voyage to ${active?.country} with your controlled receipt mailbox?`,
  `/api/mdex-test/${active?.id}/submit`, "send-one-mdex-test-arrival", "Requesting a TEST notice and sending the voyage…"
));

byId("sfec-submit").addEventListener("click", event => submitPreparedRequest(
  event, "cg", active?.sfec_test_enabled, byId("sfec-feedback"),
  "Certify the prepared synthetic 1,000 XAF invoice in the SFEC sandbox?",
  "/api/sfec-test/certify", "certify-one-sfec-test-invoice"
));
byId("myinvois-submit").addEventListener("click", event => submitPreparedRequest(
  event, "my", active?.myinvois_test_enabled, byId("myinvois-feedback"),
  "Submit the prepared synthetic invoice to the MyInvois sandbox?", "/api/myinvois-test/submit", "submit-one-my-invoice"
));
byId("nav-submit").addEventListener("click", event => submitPreparedRequest(
  event, "hu", active?.nav_test_enabled, byId("nav-feedback"),
  "Report one synthetic invoice to NAV TEST for your configured issuer and buyer?", "/api/nav-test/submit", "submit-one-nav-test-report"
));
byId("sef-submit").addEventListener("click", event => submitPreparedRequest(
  event, "rs", active?.sef_test_enabled, byId("sef-feedback"),
  "Submit invoice.xml to the configured recipient in Serbia's SEF DEMO service?", "/api/sef-demo/submit", "submit-one-sef-demo-invoice"
));

async function refreshIsdsState() {
  isdsSubmit.disabled = true;
  try {
    const data = await api(isdsEndpoint + "/state");
    if (active?.id === "cz") {
      isdsFeedback.textContent = data.state;
      isdsSubmit.disabled = data.state !== "Not sent";
    }
  } catch (error) {
    if (active?.id === "cz") isdsFeedback.textContent = error.message;
  }
}

isdsSubmit.addEventListener("click", async () => {
  if (isdsSubmit.disabled || active?.id !== "cz" || !active.isds_test_enabled) return;
  if (!window.confirm("Send one synthetic ISDS TEST message to your locally configured test mailbox?")) return;
  isdsSubmit.disabled = true;
  isdsFeedback.textContent = "Sending one synthetic TEST message…";
  try {
    const data = await api(isdsEndpoint + "/send", {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({confirm: "send-one-isds"})
    });
    isdsFeedback.textContent = data.state;
  } catch (error) {
    isdsFeedback.textContent = error.message;
  } finally {
    await refreshIsdsState();
  }
});

async function refreshKsefApplications() {
  try {
    const list = await api(ksefEndpoint);
    ksefApplications.replaceChildren(...list.map(application => {
      const row = node("li", application.operation + " · " + application.state + " · "
        + new Date(application.completed_utc).toLocaleString());
      return row;
    }));
    if (!list.length) ksefApplications.append(node("li", "No local TEST operations yet."));
  } catch (error) {
    ksefApplications.replaceChildren(node("li", error.message));
  }
}

ksefSubmit.addEventListener("click", async () => {
  if (ksefPending || !active?.ksef_test_enabled || active.id !== "pl") return;
  if (!window.confirm("Send exactly one synthetic FA(3) invoice to the Poland KSeF TEST host?")) return;
  ksefPending = true;
  ksefSubmit.disabled = true;
  ksefFeedback.textContent = "Sending one synthetic FA(3) to KSeF TEST…";
  try {
    const result = await api(ksefEndpoint, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({confirm: "send-one-fa3", attempt: crypto.randomUUID().replaceAll("-", "")}),
    });
    ksefFeedback.textContent = result.state === "acknowledged"
      ? "The TEST receipt matches the submitted invoice."
      : "Recorded TEST operation: " + result.state + ". Check its local record.";
    await refreshKsefApplications();
  } catch (error) {
    ksefFeedback.textContent = error.message;
  } finally {
    ksefPending = false;
    ksefSubmit.disabled = false;
  }
});

mnotifySubmit.addEventListener("click", async () => {
  if (mnotifyPending || !active?.mnotify_test_enabled || active.id !== "md") return;
  if (!window.confirm("Send exactly one synthetic Email to the locally configured MNotify TEST mailbox?")) return;
  mnotifyPending = true;
  mnotifySubmit.disabled = true;
  mnotifyFeedback.textContent = "Sending one synthetic Email to MNotify TEST…";
  try {
    const result = await api("/api/mnotify-test/notifications", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({confirm: "send-one-email"}),
    });
    mnotifyFeedback.textContent = result.state === "Outcome unknown"
      ? "Outcome unknown. Read the existing local operation before acting again."
      : "Recorded MNotify TEST operation: " + result.state + ".";
  } catch (error) {
    mnotifyFeedback.textContent = error.message;
  } finally {
    mnotifyPending = false;
    mnotifySubmit.disabled = false;
  }
});

let vatSelection;

let madridArchiveRequest;

async function updateMadridArchive(profile, alias) {
  const panel = byId("madrid-archive");
  const list = byId("madrid-observations");
  const status = byId("madrid-archive-status");
  const request = {};
  madridArchiveRequest = request;
  panel.hidden = !profile?.madrid_archives?.includes(alias);
  list.replaceChildren();
  status.textContent = "";
  if (panel.hidden) return;
  status.textContent = "Reading local observations…";
  try {
    const data = await api("/api/bell-archive?" + new URLSearchParams({country: profile.id, reference: alias, source: "madrid"}));
    if (madridArchiveRequest !== request || active !== profile) return;
    list.replaceChildren(...data.notifications.map(row => node("li", [
      row.status,
      "Recorded " + row.recorded_on,
      "Published " + row.published_on,
      ...(row.notified_on ? ["Notification recorded " + row.notified_on] : []),
      "First source extract " + row.extract_date,
      "First observed " + row.observed_at,
    ].join(" · "))));
    status.textContent = "";
  } catch (error) {
    if (madridArchiveRequest === request && active === profile) status.textContent = error.message;
  }
}

async function loadVatReferences(profile) {
  const selection = vatSelection = {};
  byId("vies-check").disabled = true;
  byId("vies-heading").textContent = profile.vies_issuer === "XI"
    ? "Northern Ireland VAT registration (XI)" : "Cross-border VAT registration · " + profile.vies_issuer;
  try {
    const data = await api("/api/vies?" + new URLSearchParams({country: profile.id}));
    if (active !== profile || vatSelection !== selection) return;
    for (const alias of data.aliases) {
      const option = node("option", alias);
      option.value = alias;
      option.dataset.archive = String((data.archives || []).includes(alias));
      byId("vies-reference").append(option);
    }
    selectVatAlias();
    byId("vies-check").disabled = false;
  } catch (error) {
    if (active === profile && vatSelection === selection) byId("vies-result").textContent = error.message;
  }
}

function selectVatAlias() {
  vatSelection = {};
  byId("vies-result").textContent = "";
  byId("vies-check").disabled = false;
  byId("vies-observations").replaceChildren();
  byId("vies-archive").hidden = byId("vies-reference").selectedOptions[0]?.dataset.archive !== "true";
}

byId("vies-reference").addEventListener("change", selectVatAlias);

byId("vies-archive").addEventListener("click", async () => {
  const profile = active;
  const selection = vatSelection;
  const reference = byId("vies-reference").value;
  const list = byId("vies-observations");
  try {
    const data = await api("/api/bell-archive?" + new URLSearchParams({country: profile.id, reference, source: "vies"}));
    if (active !== profile || vatSelection !== selection) return;
    list.replaceChildren(...data.notifications.map(item => node("li",
      (item.valid ? "Valid" : "Invalid") + " · VIES check " + item.checked_on + " · Observed locally " + item.observed_at)));
  } catch (error) {
    if (active === profile && vatSelection === selection) list.replaceChildren(node("li", error.message));
  }
});

byId("vies-form").addEventListener("submit", async event => {
  event.preventDefault();
  const profile = active;
  const selection = vatSelection = {};
  const alias = byId("vies-reference").value;
  byId("vies-check").disabled = true;
  byId("vies-result").textContent = "Checking with VIES…";
  try {
    const result = await api("/api/vies?" + new URLSearchParams({country: profile.id, alias}));
    if (active !== profile || vatSelection !== selection) return;
    const label = result.valid ? "Valid for cross-border VAT" : "Invalid for cross-border VAT";
    byId("vies-result").textContent = result.environment.toUpperCase() + " · " + label + " · "
      + result.issuer + " · " + result.checked_on + " · European Commission VIES";
  } catch (error) {
    if (active === profile && vatSelection === selection) byId("vies-result").textContent = error.message;
  } finally {
    if (active === profile && vatSelection === selection) byId("vies-check").disabled = false;
  }
});

async function loadProviderReferences(profile) {
  providerCheck.disabled = true;
  providerReference.replaceChildren();
  providerEvents.replaceChildren();
  providerResult.textContent = "Loading local references…";
  try {
    const data = await api(providerEndpoint + "?country=" + encodeURIComponent(profile.id));
    if (active !== profile) return;
    byId("provider-heading").textContent = data.kind.charAt(0).toUpperCase() + data.kind.slice(1) + " status";
    providerReference.replaceChildren(...data.references.map(reference => {
      const option = node("option", reference);
      option.value = reference;
      return option;
    }));
    const previous = regionalSelections.get(profile.id);
    if (previous && data.references.includes(previous)) providerReference.value = previous;
    providerResult.textContent = "";
    providerCheck.disabled = !data.references.length;
    void updateMadridArchive(profile, providerReference.value);
  } catch (error) {
    if (active === profile) providerResult.textContent = error.message;
  }
}

providerReference.addEventListener("change", () => {
  if (active?.scope === "regional-office") regionalSelections.set(active.id, providerReference.value);
  providerResult.textContent = "";
  providerEvents.replaceChildren();
  void updateMadridArchive(active, providerReference.value);
});

providerForm.addEventListener("submit", async event => {
  event.preventDefault();
  if (providerCheck.disabled || !providerReference.value) return;
  const profile = active;
  const query = new URLSearchParams({country: profile.id, reference: providerReference.value});
  providerCheck.disabled = true;
  providerEvents.replaceChildren();
  providerResult.textContent = "Reading provider status…";
  try {
    const data = await api(providerEndpoint + "?" + query);
    if (active !== profile || providerReference.value !== query.get("reference")) return;
    if (profile.id === "gb" && data.kind === "FSA public food hygiene rating") {
      providerResult.textContent = `${data.scheme} · ${data.rating_value} · ${data.rating_date ? "FSA rating date " + data.rating_date + " · " : ""}Core read ${data.read_at}`;
      if (data.new_rating_pending) providerEvents.append(node("li", "The FSA marks a new rating as pending publication; this does not confirm a message to the business."));
      providerEvents.append(node("li", data.attribution));
      const source = document.createElement("a");
      source.href = "https://ratings.food.gov.uk/open-data";
      source.rel = "noopener noreferrer";
      source.textContent = "FSA rating data";
      const licence = document.createElement("a");
      licence.href = "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/";
      licence.rel = "noopener noreferrer";
      licence.textContent = "Open Government Licence v3";
      providerEvents.append(node("li", "Source: "));
      providerEvents.lastElementChild.append(source, document.createTextNode(" · Licence: "), licence);
      return;
    }
    if (profile.id === "sg" && data.kind === "GeBIZ published tender result") {
      const scope = data.filter ? `${Object.values(data.filter)[0]} · Tenders: ${data.tender_count}` : `Tender ${data.tender_no}`;
      providerResult.textContent = `${data.state} · ${data.record_count} matching row${data.record_count === 1 ? "" : "s"} · ${scope} · Dataset read ${data.read_at} · ${data.dataset_freshness}`;
      for (const result of data.results) {
        const amount = result.awarded_amt == null ? "" : `Award amount ${result.awarded_amt} ${result.currency}`;
        providerEvents.append(node("li", [result.tender_no, result.agency, result.award_date && `Award date ${result.award_date}`,
          result.tender_detail_status, result.supplier_name, amount, result.tender_description]
          .filter(Boolean).join(" · ") || "Matching row has no displayed result fields"));
      }
      providerEvents.append(node("li", data.attribution));
      const source = document.createElement("a");
      source.href = "https://data.gov.sg/datasets/d_acde1106003906a75c3fa052592f2fcb/view";
      source.rel = "noopener noreferrer";
      source.textContent = "Official GeBIZ dataset";
      const licence = document.createElement("a");
      licence.href = "https://developers.data.gov.sg/open-data-licence";
      licence.rel = "noopener noreferrer";
      licence.textContent = "Singapore Open Data Licence";
      providerEvents.append(node("li", "Source: "));
      providerEvents.lastElementChild.append(source, document.createTextNode(" · Licence: "), licence);
      return;
    }
    if (profile.id === "fi" && data.kind === "PRH Finnish Trade Register company status") {
      providerResult.textContent = `${data.state} · Trade Register status code ${data.trade_register_status_code}`;
      if (data.business_id_status_code) providerResult.textContent += " · Business ID status code " + data.business_id_status_code;
      if (data.registration_date) providerResult.textContent += " · Registered " + data.registration_date;
      if (data.end_date) providerResult.textContent += " · End date " + data.end_date;
      if (data.record_last_modified) providerResult.textContent += " · Source record last modified " + data.record_last_modified + " (timezone not specified)";
      if (data.read_at) providerResult.textContent += " · Core read at " + data.read_at;
      providerEvents.replaceChildren(...data.company_situations.map(item => node("li", [
        "Company situation code " + item.code,
        item.registered_on && "Registered " + item.registered_on,
        item.ended_on && "Ended " + item.ended_on,
      ].filter(Boolean).join(" · "))));
      providerEvents.append(node("li", data.attribution));
      const source = document.createElement("a");
      source.href = "https://avoindata.prh.fi/en";
      source.rel = "noopener noreferrer";
      source.textContent = "PRH open data";
      const licence = document.createElement("a");
      licence.href = "https://creativecommons.org/licenses/by/4.0/";
      licence.rel = "noopener noreferrer";
      licence.textContent = "CC BY 4.0";
      providerEvents.append(node("li", "Source: "));
      providerEvents.lastElementChild.append(source, document.createTextNode(" · Licence: "), licence);
      return;
    }
    providerResult.textContent = data.decision_date
      ? data.state + " · Decision date " + data.decision_date
      : data.state;
    if (data.kind === "WIPO Madrid designation") {
      providerResult.textContent += " · WIPO export " + data.extract_date;
      for (const action of [...data.actions].reverse()) {
        const notified = action.notified_on ? " · WIPO notification date " + action.notified_on : "";
        providerEvents.append(node("li", action.status + " · Recorded " + action.recorded_on + " · Published " + action.published_on + notified));
      }
      return;
    }
    if (data.kind === "CARICOM MDEX voyage arrival") {
      providerResult.textContent += " · MDEX TEST";
      if (data.mdex_receipt) providerResult.textContent += data.receipt_email_successful
        ? " · Provider reports receipt email sent" : " · Provider reports receipt email unsuccessful";
      if (profile.mdex_archive_enabled) {
        const history = await api("/api/bell-archive?" + new URLSearchParams({country: profile.id, reference: "my-mdex-test"}));
        if (active !== profile) return;
        providerEvents.replaceChildren(...history.notifications.map(item => node("li", "Bell first observed " + item.status + (item.decision_date ? " · Decision date " + item.decision_date : "") + (item.notification_date ? " · Decision notified " + item.notification_date : "") + " · " + item.observed_at)));
      }
      return;
    }
    if (profile.id === "dm" && data.decision_date_printed && !data.decision_date) providerResult.textContent += " · Date as printed " + data.decision_date_printed;
    if (profile.id === "kr") providerResult.textContent += " · Document date " + data.document_date;
    if (profile.id === "ls") {
      providerResult.textContent += " · " + data.environment;
      if (data.server_signed_local) providerResult.textContent += " · Signed (Lesotho local time) " + data.server_signed_local;
    }
    if (profile.id === "ga" && data.application_dated_on) providerResult.textContent += " · Application dated " + data.application_dated_on;
    if (profile.id === "sc" && data.surrender_effective_on) providerResult.textContent += " · Surrender effective " + data.surrender_effective_on + " · Notice published " + data.notice_published_on;
    if (profile.id === "az" && data.licence_issue_date) providerResult.textContent += " · Licence issue date " + data.licence_issue_date;
    if (profile.id === "az" && data.licence_revocation_date) providerResult.textContent += " · Licence revocation date " + data.licence_revocation_date;
    if (profile.id === "mh" && data.report_as_of) {
      providerResult.textContent += " · Existence date " + data.existence_date + " · Report as of " + data.report_as_of;
    }
    if (profile.id === "bf" && data.approval_date) providerResult.textContent += " · DGI approval dated " + data.approval_date;
    if (profile.id === "gd") {
      const event = data.registration_expired_on ? " · Registration expired " + data.registration_expired_on : " · Cancellation effective " + data.cancellation_effective_on;
      providerResult.textContent += event + " · Notice dated " + data.notice_dated_on;
    }
    if (profile.id === "lb") {
      providerResult.textContent = data.published_history.map(entry => entry.date + " · " + entry.status).join(" / ");
    }
    if (profile.id === "ad") {
      providerResult.textContent = data.published_history.map(entry => entry.report_year + ": " + entry.status).join(" · ");
    }
    if (profile.id === "sn") providerResult.textContent += " · Appeal received " + data.filing_received_on + " · Decision dated " + data.decision_date;
    if (profile.id === "mz" && data.register_edition) {
      providerResult.textContent += " · Register edition " + data.register_edition;
      for (const row of data.licence_rows) {
        providerEvents.append(node("li", row.category + " · " + (row.location ?? "Location not published")));
      }
    }
    if (profile.id === "tl" && data.notice_published_on) providerResult.textContent += " · BCTL announcement published " + data.notice_published_on;
    if (profile.id === "sz" && data.notice_published_on) providerResult.textContent += " · First published " + data.notice_published_on;
    if (profile.id === "uz" && data.order_date) providerResult.textContent += " · NAPP order " + data.order_date + " · Licence issued " + data.licence_issue_date;
    if (profile.id === "ki" && data.approved_value_aud) providerResult.textContent += " · " + data.award_year + " register · Approved value AUD " + data.approved_value_aud;
    if (profile.id === "lr" && data.decision) {
      const award = data.decision;
      providerResult.textContent += " · Tender " + award.tender_id + " · Award " + award.award_id + " · " + award.status
        + " · " + award.value.amount + " " + award.value.currency + " · " + award.date
        + " · " + award.suppliers.map(row => row.name).join(", ") + " · " + (award.description ?? "not published");
    }
    if (profile.id === "lr" && data.buyer_search) {
      const search = data.buyer_search;
      providerResult.textContent += " · Buyer " + search.filters.buyer_id + " · Tenders " + search.tenders.length;
      for (const row of search.tenders) {
        providerResult.textContent += " · " + row.tender_id + " " + row.title + " " + row.category
          + " " + (row.status ?? "not published") + " · Deadline " + (row.deadline ?? "not published");
      }
    }
    if (profile.id === "lr" && (data.supplier_history || data.buyer_awards)) {
      const history = data.buyer_awards || data.supplier_history;
      const party = data.buyer_awards ? "Buyer " + history.buyer_id : "Supplier " + history.supplier_id;
      providerResult.textContent += " · " + party + " · Awards " + history.awards.length;
      for (const award of history.awards) {
        providerResult.textContent += " · " + award.tender_id + "/" + award.id + " " + award.status
          + " " + award.value.amount + " " + award.value.currency + " " + award.date;
        if (data.buyer_awards) providerResult.textContent += " · " + award.suppliers.map(row => row.name).join(", ");
      }
    }
    if (profile.id === "lr" && data.tender) {
      const tender = data.tender;
      providerResult.textContent += " · " + tender.tender_id + " · Deadline " + (tender.deadline ?? "not published")
        + " · Amendments " + tender.amendments.length + " · Documents " + tender.documents.length
        + " · Awards " + tender.awards.length;
      if (tender.buyer) providerResult.textContent += " · Buyer " + tender.buyer.name + " (" + tender.buyer.id + ")";
      const method = [tender.procurement_method_details, tender.procurement_method].filter(Boolean).join(" / ");
      if (method) providerResult.textContent += " · Method " + method;
      if (typeof tender.has_enquiries === "boolean") {
        providerResult.textContent += " · Questions reported " + (tender.has_enquiries ? "yes" : "no");
      }
      if (tender.award_period) {
        providerResult.textContent += " · Award period " + (tender.award_period.startDate ?? "not published")
          + " to " + (tender.award_period.endDate ?? "not published");
      }
      providerResult.textContent += " · " + (tender.description ?? "not published")
        + " · Category " + (tender.main_procurement_category ?? "not published")
        + " · Submission " + (tender.submission_method?.join(", ") ?? "not published")
        + " · Eligibility " + (tender.eligibility_criteria ?? "not published");
      for (const item of tender.items ?? []) {
        providerResult.textContent += " · " + item.id + " " + item.description;
      }
      if (tender.value) providerResult.textContent += " · Tender value " + tender.value.amount + " " + tender.value.currency;
      if (tender.project_id) providerResult.textContent += " · Project " + tender.project_id;
      if (tender.budget) providerResult.textContent += " · Budget " + tender.budget.amount + " " + tender.budget.currency;
      if (tender.budget_matches_value === false) providerResult.textContent += " · Budget differs from tender value";
      if (tender.budget_matches_value === true) providerResult.textContent += " · Budget matches tender value";
      if (tender.enquiry_period) {
        providerResult.textContent += " · Enquiries " + tender.enquiry_period.startDate + " to " + tender.enquiry_period.endDate
          + (tender.enquiry_period_valid ? "" : " (end before start)");
      }
      providerResult.textContent += " · Tenderers " + tender.number_of_tenderers
        + (tender.tenderers === null ? " (list unavailable)" : " " + tender.tenderers.map(row => row.name).join(", "));
      for (const award of tender.awards) {
        const suppliers = award.suppliers.map(row => row.name).join(", ");
        providerResult.textContent += " · " + award.id + " " + award.status + " " + suppliers
          + " " + award.value.amount + " " + award.value.currency + " " + award.date;
      }
    }
    if (profile.id === "lr" && data.award_at) providerResult.textContent += " · Award " + data.award_at + " · Package published " + data.package_published_at + " · Saved PPCC export";
    if (profile.id === "sl" && data.contract_signed_on) providerResult.textContent += " · Contract signed " + data.contract_signed_on;
    if (profile.id === "lc") providerResult.textContent += " · " + data.class_of_business + " · FSRA register as of " + data.register_as_of;
    if (profile.id === "ir") {
      const source = data.retrieval === "live" ? "Live taxpayer API · production" : "Saved inquiry · " + data.environment + " (operator-declared)";
      const detail = data.invoice_status ? data.invoice_status + " · Article 6: " + data.article6_status : data.processing_status;
      providerResult.textContent += " · " + detail + " · " + source + (data.submission_acknowledged ? " · Submission acknowledgement matched" : "");
    }
    if (profile.id === "kh") providerResult.textContent += " · Saved Verify.gov.kh result";
    if (profile.id === "by" && data.registration_date) providerResult.textContent += " · MNS registration date " + data.registration_date;
    if (profile.id === "by" && data.receipt_time_local) providerResult.textContent += " · Receipt time (local) " + data.receipt_time_local + " · " + data.environment + " (operator-declared)";
    if (profile.id === "gm") providerResult.textContent += " · Live GRA directory";
    if (profile.id === "kw") providerResult.textContent += " · Live Central Bank of Kuwait register";
    if (profile.id === "li" && data.licence_change_date) providerResult.textContent += " · Licence change " + data.licence_change_date + " · FMA report as of " + data.report_as_of;
    if (profile.id === "kg" && data.award_date) providerResult.textContent += " · Award date " + data.award_date + " · Compiled release " + data.compiled_release_date + " · Saved 2022 archive";
    if (profile.id === "bs" && data.register_as_of) providerResult.textContent += " · Central Bank register as of " + data.register_as_of + " · Saved edition";
    if (profile.id === "xk" && data.award_date) providerResult.textContent += " · Award record date " + data.award_date + " · Saved PPRC archive";
    if (profile.id === "sb" && data.retrieval === "operator-saved") providerResult.textContent += " · Saved Company Haus result";
    if (["pg", "sb"].includes(profile.id) && data.registration_date) providerResult.textContent += " · Incorporation date " + data.registration_date;
    if (profile.id === "to" && data.ct_commencement_date) providerResult.textContent += " · CT commencement " + data.ct_commencement_date + " · Company classification in register of " + data.classification_register_as_of;
    if (profile.id === "vc" && data.licence_period_start) providerResult.textContent += " · Licence period " + data.licence_period_start + " to " + data.licence_period_end;
    if (profile.id === "la" && data.authorization_date) providerResult.textContent += " · Authorization date " + data.authorization_date + " · Expiry date " + data.expiry_date;
    if (data.certificate_issued_date) providerResult.textContent += " · Certificate issued " + data.certificate_issued_date + " · Certificate expiry " + data.certificate_expiry_date;
    if (["ws", "vu"].includes(profile.id) && data.sdc_time) {
      providerResult.textContent += " · " + data.source + " · SDC time " + data.sdc_time;
    }
    if (data.approval_issued_date) providerResult.textContent += " · Approval issued " + data.approval_issued_date + " · Register as of " + data.register_as_of;
    if (data.approval_date) providerResult.textContent += " · Approval date " + data.approval_date;
    if (data.notification_date) {
      const label = profile.id === "bd" ? " · Award notification date " : " · Decision notified ";
      providerResult.textContent += label + data.notification_date;
    }
    if (data.contract_signing_date) providerResult.textContent += " · Contract signing date " + data.contract_signing_date;
    if (profile.id === "bd" && data.retrieval === "retained") providerResult.textContent += " · Saved BPPA original";
    if (data.selected_notice_listed === true) providerResult.textContent += " · Selected notice issued " + data.notice_issue_date;
    if (data.selected_notice_listed === false) providerResult.textContent += " · Selected notice not listed";
    if (profile.id === "pt" && data.message_status) {
      providerResult.textContent += " · Supplier queue: " + [data.message_status, data.message_date, data.message_source].filter(Boolean).join(" · ");
    }
    if (data.receipt_matched === true && profile.id === "ro") providerResult.textContent += " · Returned original matched";
    if (profile.id === "pe" && data.cdr_state) {
      providerResult.textContent += " · Summary receipt: " + data.cdr_state + (data.cdr_date ? " · " + data.cdr_date : "");
    }
    if (profile.id === "ro" && data.receipt_matched === false && data.state === "Invoice validated and processed") {
      providerResult.textContent += " · Returned original could not be verified";
    }
    if (profile.id === "ph" && data.response_time_local) providerResult.textContent += " · Bureau response " + data.response_time_local + " (offset unspecified)";
    if (data.opened_at && profile.id === "bg") providerResult.textContent += " · Recipient opened " + data.opened_at;
    if (data.reference_date_printed) providerResult.textContent += " · Reference date as printed (DDMMYY) " + data.reference_date_printed + " · Operator-retained TEST files";
    if (data.receipt_issued_local) providerResult.textContent += " · Receipt issued (device local time) " + data.receipt_issued_local + " · " + data.environment.toUpperCase() + " declared by operator";
    if (data.change_date) providerResult.textContent += " · SEF changes for " + data.change_date + ": " + data.events.length;
    if (data.processing_date) providerResult.textContent += " · City processing date " + data.processing_date;
    if (data.latest_response_date) providerResult.textContent += " · Latest agency response (Taipei) " + data.latest_response_date;
    if (data.status_date) providerResult.textContent += " · Status dated " + data.status_date;
    if (profile.id === "na" && data.received_date) providerResult.textContent += " · Application received " + data.received_date;
    if (profile.id === "bb" && data.received_at) providerResult.textContent += " · Application received (UTC) " + data.received_at;
    if (profile.id === "th" && data.award_date) providerResult.textContent += " · Award date (Bangkok) " + data.award_date;
    if (data.review_completed_date) providerResult.textContent += " · Review completed " + data.review_completed_date;
    if (profile.id === "cm") {
      providerResult.textContent += " · " + data.tender_number + " · " + data.buyer + " · AO/" + data.invitation_id;
      for (const award of data.decisions) {
        providerResult.textContent += " · COMM/" + award.id + " · " + award.supplier + " · " + award.amount_fcfa + " FCFA";
      }
    }
    if (profile.id === "ss" && data.registration) {
      const reg = data.registration;
      providerResult.textContent += " · " + reg.registration_number
        + (reg.name ? " · " + reg.name : "")
        + (reg.category ? " · " + reg.category : "")
        + (reg.eligibility_ceiling ? " · " + reg.eligibility_ceiling : "")
        + (reg.valid_until ? " · Valid until " + reg.valid_until : "");
    }
    if (profile.id === "ss" && data.bid) {
      const bid = data.bid;
      providerResult.textContent += " · " + data.record_id + " · " + data.bid_number
        + " · " + bid.procurement_type + " · " + bid.procurement_method + " · " + bid.procuring_entity
        + " · List deadline " + bid.list_deadline + " · Card date " + bid.card_deadline
        + (bid.dates_match ? " · Dates agree" : " · Dates differ")
        + (bid.pdf_deadline ? " · PDF deadline " + bid.pdf_deadline
          + (bid.pdf_matches_list ? " · Matches list" : " · Differs from list")
          + (bid.pdf_matches_card ? " · Matches card date" : " · Differs from card date")
          : " · No clear PDF deadline") + " · PDF SHA-256 " + bid.pdf_sha256;
    }
    if (profile.id === "ss" && data.contract) {
      const award = data.contract;
      providerResult.textContent += " · " + data.record_id + " · " + data.bid_number + " · " + award.provider
        + " · " + award.amount + " " + award.currency + " · Awarded " + award.award_date
        + " · Signed " + award.signing_date;
    }
    if (profile.id === "dj") {
      providerResult.textContent += " · " + data.number;
      for (const row of data.lots) {
        const label = row.lot === null ? "Award" : "Lot " + row.lot;
        providerResult.textContent += " · " + label + ": " + row.supplier + " · "
          + row.amount + " " + row.currency + " · " + row.award_date;
      }
    }
    if (profile.id === "lu" && data.filing_date) {
      providerResult.textContent += " · Filed " + data.filing_date + " · Collection started " + data.collection_start
        + " · Electronic signatures " + (data.electronic_signatures ?? "not published")
        + " · Valid signatures " + (data.valid_signatures ?? "not published")
        + " · Threshold " + data.threshold;
    }
    if (profile.id === "za" && data.tender_id) {
      providerResult.textContent += " · Procurement " + data.tender_id
        + " · Submission opens " + (data.submission_start ?? "not published")
        + " · Deadline " + (data.submission_deadline ?? "not published");
      for (const award of data.awards) {
        providerResult.textContent += " · Award " + award.id + " (" + award.status + ") "
          + (award.amount === null ? "amount not published" : award.amount + " " + award.currency);
        if (award.suppliers) {
          providerResult.textContent += " · Suppliers " + (award.suppliers.map(s => s.name + " (" + s.id + ")").join(", ") || "not published");
        }
      }
      for (const contract of data.contracts) {
        providerResult.textContent += " · Contract " + contract.id + " (" + contract.status + ") "
          + (contract.amount === null ? "amount not published" : contract.amount + " " + contract.currency)
          + " · Award " + contract.award_id + " comparison: " + contract.amount_comparison.replaceAll("_", " ")
          + " · Signed " + (contract.date_signed ?? "not published")
          + " · Start " + (contract.start_date ?? "not published")
          + " · End " + (contract.end_date ?? "not published")
          + " · Maximum end " + (contract.max_extent_date ?? "not published");
      }
    }
    if (profile.id === "ba" && data.record_id) {
      providerResult.textContent += " · Record " + data.record_id;
      if (data.last_updated) providerResult.textContent += " · Updated " + data.last_updated;
      if (data.lots) {
        for (const lot of [...data.lots, ...data.unnumbered_rows]) {
          const codes = lot.cpv_codes.map(entry => entry.code + (entry.is_main ? " (main)" : ""));
          const criteria = lot.criteria.map(entry => entry.type + " (" + entry.value_unit_type + ") " + entry.share + "%");
          providerResult.textContent += " · " + (lot.number === null ? "Unnumbered row" : "Lot " + lot.number)
            + " · ID " + lot.lot_id + " · " + lot.status + " · Estimated value " + (lot.estimated_value ?? "not published")
            + " · Submission deadline " + (lot.submission_deadline ?? "not published")
            + " · Bid opening " + (lot.bid_opening ?? "not published")
            + " · Documentation deadline " + (lot.documentation_deadline ?? "not published")
            + " · Complaint " + (lot.has_complaint ? "yes" : "no") + " · CPV " + (codes.join(", ") || "not published")
            + " · Evaluation criteria " + (criteria.join(", ") || "not published");
        }
      } else if (data.procedure_status) {
        providerResult.textContent += " · " + data.procedure_status
          + " · Submission deadline " + (data.submission_deadline ?? "not published")
          + " · Bid opening " + (data.bid_opening ?? "not published");
        for (const notice of data.outcome_notices) {
          providerResult.textContent += " · " + notice.status + " " + notice.record_id + " · " + notice.announced;
        }
      } else if (data.contract_date) {
        providerResult.textContent += " · Contract " + data.contract_date + " · Value " + data.value
          + " · Authority " + data.contracting_authority_id + " · Supplier group " + data.supplier_group_id;
      } else {
        providerResult.textContent += " · Notice " + data.number + " · Procedure " + data.procedure_id;
      }
    }
    if (profile.id === "ni" && data.intake_date) {
      providerResult.textContent += " · Received " + data.intake_date + " · Procedure " + data.procedure_type
        + " · Issue " + data.issue + " · Edition " + data.edition_issue + " (" + data.edition_date + ")";
      if (data.issue_mismatch) providerResult.textContent += " · Issue mismatch";
      if (data.date_mismatch) providerResult.textContent += " · Date mismatch";
    }
    if (data.publication_date) {
      const label = profile.id === "ba" ? " · Published (UTC) " : " · Publication date ";
      providerResult.textContent += label + data.publication_date;
    }
    if (profile.id === "sm" || profile.id === "bn") {
      providerResult.textContent += " · PDF pages " + data.pdf_pages + " · SHA-256 " + data.pdf_sha256;
    }
    if (profile.id === "us" && data.created_date_local) {
      providerResult.textContent += " · " + (data.retrieval === "live" ? "City data portal" : "Saved city record");
      providerResult.textContent += " · Created " + data.created_date_local + " (city calendar time)";
      if (data.last_modified_date_local) providerResult.textContent += " · Last modified " + data.last_modified_date_local;
      if (data.closed_date_local) providerResult.textContent += " · Closed " + data.closed_date_local;
    }
    if (data.updated_datetime) providerResult.textContent += " · Last updated (UTC) " + data.updated_datetime;
    if (data.contract_date) providerResult.textContent += " · Contract date " + data.contract_date;
    if (data.bureau_dispatch_date) providerResult.textContent += " · Dispatched to Bureau " + data.bureau_dispatch_date;
    if (data.source) providerResult.textContent += " · " + data.source;
    if (data.retrieved_on) providerResult.textContent += " · Retrieved " + data.retrieved_on;
    const entries = data.history && profile.id === "hk"
      ? data.history.map(e => node("li", [e.decision_date, e.section, e.status].join(" · ")))
      : data.events.map(e => node("li", e.type + " · " + e.timestamp));
    providerEvents.replaceChildren(...entries);
  } catch (error) {
    if (active === profile && providerReference.value === query.get("reference")) providerResult.textContent = error.message;
  } finally {
    if (active === profile) providerCheck.disabled = false;
  }
});

async function refreshFitApplications() {
  try {
    const list = await api(fitEndpoint);
    fitApplications.replaceChildren(...list.map(application => {
      const row = node("li", "");
      const button = node("button", "Check status · " + application.reference.slice(0, 8)
        + " · " + new Date(application.created_at).toLocaleString());
      button.type = "button";
      button.className = "quiet";
      button.addEventListener("click", () => refreshFitStatus(application.reference));
      row.append(button, node("span", " · " + application.state));
      return row;
    }));
    if (!list.length) fitApplications.append(node("li", "No TEST applications yet."));
  } catch (error) {
    fitApplications.replaceChildren(node("li", error.message));
  }
}

async function refreshFitStatus(reference) {
  const selection = {};
  fitSelection = selection;
  byId("fit-result").hidden = false;
  byId("fit-result-heading").textContent = "Application status · " + reference.slice(0, 8);
  fitStatus.textContent = "Reading the FIT-Connect TEST event log…";
  fitEvents.replaceChildren();
  try {
    const result = await api(fitEndpoint + "/" + encodeURIComponent(reference));
    if (fitSelection !== selection) return;
    fitStatus.textContent = result.state === "Outcome unknown"
      ? "Outcome unknown. Reconcile this application in FIT-Connect before sending again."
      : result.state;
    fitEvents.replaceChildren(...result.events.map(event =>
      node("li", event.type + " · " + new Date(event.timestamp).toLocaleString())));
  } catch (error) {
    if (fitSelection === selection) fitStatus.textContent = error.message;
  }
}

fitForm.addEventListener("submit", async event => {
  event.preventDefault();
  const submit = byId("fit-submit");
  if (submit.disabled) return;
  const input = byId("fit-message");
  const message = input.value.trim();
  if (!message) {
    fitFeedback.textContent = "Enter a synthetic message.";
    return;
  }
  if (pendingFit && pendingFit.message !== message) {
    fitFeedback.textContent = "Restore the previous message to check that request before starting a new one.";
    return;
  }
  pendingFit ??= {reference: crypto.randomUUID(), message};
  submit.disabled = true;
  input.readOnly = true;
  fitFeedback.textContent = "Sending to FIT-Connect TEST…";
  try {
    const result = await api(fitEndpoint, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(pendingFit),
    });
    fitFeedback.textContent = result.state === "Submitted"
      ? "TEST application sent." : "Check the recorded outcome below before sending again.";
    if (result.state === "Submitted") {
      pendingFit = undefined;
      input.value = "";
      if (active?.test_enabled && active.bell) void refreshFeed(active);
    }
    await Promise.all([refreshFitApplications(), refreshFitStatus(result.reference)]);
  } catch (error) {
    fitFeedback.textContent = error.message;
  } finally {
    input.readOnly = Boolean(pendingFit);
    submit.disabled = false;
    submit.textContent = pendingFit ? "Check existing request" : "Send to TEST";
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const profile = active;
  const fields = Object.fromEntries(new FormData(form));
  receipt.hidden = false;
  receipt.textContent = "Validating fields…";
  try {
    const value = await api("/api/mock", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ country: profile.id, fields }),
    });
    if (active === profile) receipt.textContent = "Demo receipt · " + value.receipt;
  } catch (error) {
    if (active === profile) receipt.textContent = error.message;
  }
});

byId("refresh").addEventListener("click", () => refreshFeed(active));

function filterCountries() {
  const term = countrySearch.value.trim().toLowerCase();
  let visible = 0;
  for (const button of [...countries.children, ...regionalOffices.children]) {
    button.hidden = !button.dataset.search.includes(term);
    if (!button.hidden) visible++;
  }
  byId("country-empty").hidden = !countries.childElementCount && !regionalOffices.childElementCount || visible > 0;
}

countrySearch.addEventListener("input", filterCountries);

function openRegionalOffice(office) {
  const profile = regionalProfiles.get(office);
  if (!profile) return;
  if (active !== profile) select(profile);
  byId("platform").focus();
}

const connectedProfiles = api("/api/plugins").then(profiles => {
  if (!profiles.length) {
    byId("status").textContent = "No plugins are connected. Pass a manifest when starting Core.";
    return;
  }
  for (const profile of profiles) {
    const button = node("button", profile.country);
    button.dataset.country = profile.id;
    button.dataset.search = [profile.country, profile.platform, profile.id].join(" ").toLowerCase();
    button.addEventListener("click", () => select(profile));
    if (profile.scope === "regional-office") {
      regionalProfiles.set(profile.id, profile);
      regionalOffices.append(button);
    } else {
      countries.append(button);
    }
  }
  byId("regional-navigation").hidden = !regionalProfiles.size;
  filterCountries();
  select(profiles.find(profile => profile.id === "ru") || profiles[0]);
}).catch(error => {
  byId("status").textContent = "Could not load countries. " + error.message;
});
