"use strict";

globalThis.govapiManifestXml = (() => {
  function children(node, tag) {
    return Array.from(node.children).filter(child => child.tagName === tag && !child.namespaceURI);
  }

  function one(node, tag) {
    const matches = children(node, tag);
    if (matches.length !== 1) throw new Error("Expected one " + tag + " field or segment.");
    return matches[0];
  }

  function field(node, tag, format) {
    const element = one(node, tag);
    const value = element.textContent.trim();
    if (element.children.length || !format.test(value)) throw new Error("Check the format of " + tag + ".");
    return value;
  }

  function calendarDay(node, tag) {
    const day = field(node, tag, /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/);
    const date = new Date(day + "T00:00:00Z");
    if (!Number.isFinite(date.valueOf()) || date.toISOString().slice(0, 10) !== day)
      throw new Error("Check the departure calendar date.");
    return day;
  }

  async function read(file) {
    if (file.size > 1024 * 1024) throw new Error("Choose a file no larger than 1 MiB.");
    const xml = new TextDecoder("utf-8", {fatal: true}).decode(await file.arrayBuffer());
    if (/<!DOCTYPE/i.test(xml)) throw new Error("Choose an XML file without a document type.");
    const doc = new DOMParser().parseFromString(xml, "application/xml");
    if (doc.getElementsByTagName("parsererror").length) throw new Error("Choose well-formed XML.");
    return doc;
  }

  return {children, one, field, calendarDay, read};
})();
