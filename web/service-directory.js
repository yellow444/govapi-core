(() => {
  const directory = document.getElementById("service-directory");
  const country = document.getElementById("directory-country");
  const status = document.getElementById("directory-status");
  const results = document.getElementById("directory-services");
  let loading = false;

  directory.addEventListener("toggle", async () => {
    if (!directory.open || !country.disabled || loading) return;
    loading = true;
    status.textContent = "Loading the public service directory…";
    try {
      const {countries} = await api("/api/service-directory");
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
      const {services, alternatives} = await api("/api/service-directory/" + code);
      if (country.value !== code) return;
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
