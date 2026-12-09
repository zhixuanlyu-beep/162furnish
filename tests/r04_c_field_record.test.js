"use strict";

const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {test} = require("node:test");
const vm = require("node:vm");

const FORM_PATH = "docs/R04-C复尺记录.html";
const PHOTO_INDEX_PATH = "tables/r04-c-photo-index.csv";
const DRAFT_KEY = "162furnish:R04-C:field-measurement:v1";

// Representative fields from the previous C form. Values are strings because
// that is what both the localStorage draft and JSON readings contain.
const LEGACY_DRAFT = Object.freeze({
  "datum-wall-a": "A 墙 · 北",
  "geometry-notes": "南北尺寸链闭合差待复核",
  "u1-template": "通过",
  "u1-size": "120",
  "d03-aperture": "742",
  "d03-clear": "701",
  "route-photo": "C-RT01 / C-RT04",
  "a01-position": "距北基准 1200",
  "a02-position": "灶下优先，铭牌 3.5 kW",
  "a03-position": "距北基准 1800，7.2 kW",
  "a04-position": "餐区南侧，铭牌 0.35 kW",
  "a02-circuit": "KT-2 / 4 mm² / 30 mA",
  "oven-clear": "500",
  "b01-position": "东家政北墙，650 × 650",
  "utility-notes": "给排水和检修空间待机电确认",
  "table-size": "1190 × 750 × 750",
  "furniture-photo": "C-FR04 / C-FR07",
  "gate-services": "待机电专业人员确认",
});

// Extended fields must remain available without pinning the total field count.
const REQUIRED_EXTENDED_FIELDS = Object.freeze([
  "kitchen-wall-length",
  "a05-position",
  "a05-services",
  "a06-position",
  "a06-circuit",
  "kitchen-run",
  "dishwasher-install",
  "oven-install",
  "dishwasher-clear",
  "sofa-open-size",
  "desk-chair-open",
  "washer-envelope",
  "utility-door-trial",
  "east-use-band",
  "flex-furniture",
  "sofa-bed-size",
  "fridge-size",
  "bedroom-moving",
  "gate-kitchen-run",
]);

class FakeElement {
  constructor() {
    this.value = "";
    this.dataset = {};
    this.textContent = "";
    this.className = "";
    this.hidden = false;
    this.files = [];
    this.handlers = new Map();
    this.printed = null;
  }

  addEventListener(type, handler) {
    this.handlers.set(type, handler);
  }

  closest(selector) {
    return selector === ".field" ? this.wrapper : null;
  }

  querySelector(selector) {
    return selector === ":scope > .print-value" ? this.printed : null;
  }

  append() {}

  click() {}

  remove() {}
}

function read(file) {
  return readFileSync(file, "utf8");
}

function fieldKeys(html) {
  return [...html.matchAll(/data-key="([^"]+)"/g)].map(match => match[1]);
}

function createStorage(initialDraft) {
  const values = new Map();
  if (initialDraft !== undefined) {
    values.set(DRAFT_KEY, JSON.stringify(initialDraft));
  }
  return {
    getItem(key) {
      return values.has(key) ? values.get(key) : null;
    },
    setItem(key, value) {
      values.set(key, String(value));
    },
    removeItem(key) {
      values.delete(key);
    },
  };
}

function loadForm(initialDraft) {
  const html = read(FORM_PATH);
  const script = html.match(/<script>\s*([\s\S]*?)<\/script>/);
  assert.ok(script, "C form must contain its inline script");

  const inputs = fieldKeys(html).map(key => {
    const input = new FakeElement();
    input.dataset.key = key;
    input.printed = new FakeElement();
    const wrapper = new FakeElement();
    wrapper.printed = input.printed;
    input.wrapper = wrapper;
    return input;
  });
  const elements = new Map();
  for (const id of [
    "status", "save-record", "print-blank", "print-record", "export-json",
    "import-json", "import-file", "export-csv", "clear-record",
  ]) {
    elements.set(id, new FakeElement());
  }
  const form = new FakeElement();
  const body = new FakeElement();
  const storage = createStorage(initialDraft);
  const document = {
    body,
    getElementById(id) {
      return elements.get(id);
    },
    querySelector(selector) {
      return selector === "main" ? form : null;
    },
    querySelectorAll(selector) {
      return selector === "[data-key]" ? inputs : [];
    },
    createElement() {
      return new FakeElement();
    },
  };
  const window = {
    confirm() {
      return true;
    },
    print() {},
    addEventListener() {},
  };
  const context = {
    document,
    window,
    localStorage: storage,
    URL: {createObjectURL() { return "blob:test"; }, revokeObjectURL() {}},
    Blob: class {},
    setTimeout(callback) {
      callback();
    },
  };

  vm.runInNewContext(script[1], context, {filename: FORM_PATH});
  return {
    elements,
    inputs,
    storage,
    values() {
      return Object.fromEntries(inputs.map(input => [input.dataset.key, input.value]));
    },
  };
}

function assertLegacyValues(values) {
  for (const [key, value] of Object.entries(LEGACY_DRAFT)) {
    assert.equal(values[key], value, `legacy field ${key} was not preserved`);
  }
}

function assertExtendedFieldsBlank(values) {
  for (const key of REQUIRED_EXTENDED_FIELDS) {
    assert.equal(values[key], "", `new field ${key} must start blank`);
  }
}

function parseCsvRow(line) {
  const cells = [];
  let value = "";
  let quoted = false;

  for (let index = 0; index < line.length; index += 1) {
    const character = line[index];
    if (character === '"' && quoted && line[index + 1] === '"') {
      value += '"';
      index += 1;
    } else if (character === '"') {
      quoted = !quoted;
    } else if (character === "," && !quoted) {
      cells.push(value);
      value = "";
    } else {
      value += character;
    }
  }
  cells.push(value);
  return cells;
}

test("C form silently restores a stored legacy draft and leaves extended fields blank", () => {
  const form = loadForm(LEGACY_DRAFT);
  const values = form.values();

  assertLegacyValues(values);
  assertExtendedFieldsBlank(values);
  assert.equal(
    form.storage.getItem(DRAFT_KEY),
    JSON.stringify(LEGACY_DRAFT),
    "restoring must not discard or rewrite the stored legacy draft",
  );
  assert.equal(form.elements.get("status").textContent, "已恢复当前浏览器中的草稿。");
});

test("C form imports the old JSON schema and saves the migrated readings", async () => {
  const form = loadForm();
  const importFile = form.elements.get("import-file");
  const legacyRecord = {
    project: "162furnish",
    plan_version: "R04-C",
    exported_at: "2026-12-07T08:00:00.000Z",
    readings: LEGACY_DRAFT,
  };

  await importFile.handlers.get("change")({
    target: {
      files: [{
        name: "legacy-R04-C.json",
        async text() {
          return JSON.stringify(legacyRecord);
        },
      }],
      value: "legacy-R04-C.json",
    },
  });

  const values = form.values();
  assertLegacyValues(values);
  assertExtendedFieldsBlank(values);
  const saved = JSON.parse(form.storage.getItem(DRAFT_KEY));
  assertLegacyValues(saved);
  assertExtendedFieldsBlank(saved);
  assert.equal(importFile.value, "");
  assert.equal(
    form.elements.get("status").textContent,
    "已导入 legacy-R04-C.json。请复核各段记录。",
  );
});

test("C field record retains legacy keys and uses the shared equipment IDs", () => {
  const html = read(FORM_PATH);
  const current = fieldKeys(html);
  const labelMatches = [...html.matchAll(
    /<label\b[^>]*>[\s\S]*?<span class="field-name">([^<]+)<\/span>[\s\S]*?<(?:input|textarea)[^>]*data-key="([^"]+)"[\s\S]*?<\/label>/g,
  )];
  const labels = new Map(labelMatches.map(match => [match[2], match[1]]));

  assert.equal(new Set(current).size, current.length, "field keys must be unique");
  for (const key of Object.keys(LEGACY_DRAFT)) {
    assert.ok(current.includes(key), `legacy key ${key} was removed`);
  }
  for (const key of REQUIRED_EXTENDED_FIELDS) {
    assert.ok(current.includes(key), `extended field ${key} is missing`);
  }

  assert.equal(labels.get("a02-position"), "A02 烤箱位置与功率");
  assert.equal(labels.get("a03-position"), "A03 电磁灶位置与功率");
  assert.equal(labels.get("a04-position"), "A04 冰箱位置与功率");
  assert.equal(labels.get("a05-position"), "A05 洗碗机选型／位置");
  assert.equal(labels.get("a06-position"), "A06 烟机选型与安装位置");
  assert.equal(labels.get("b01-position"), "B01 洗衣位定位");
  assert.equal(labels.get("e01-passage"), "E01 与家庭活动区连续通行");
  assert.equal(labels.get("e01-clear"), "E01 通行最窄净宽（mm）");
  for (const key of ["u1-kind", "u1-base", "u1-size", "u1-ends", "u1-template", "u1-clear",
    "u2-kind", "u2-base", "u2-size", "u2-ends"]) {
    assert.equal(labels.has(key), false, `obsolete field ${key} must stay out of the visible UI`);
  }
  assert.doesNotMatch(html, /\bU[12]\b/, "obsolete source-mark IDs must not appear in the C form");
  assert.equal(labels.get("hood"), "A06 烟机接驳方式");
  assert.ok(labels.get("oven-clear").startsWith("A02 烤箱"));
  assert.ok(labels.get("dishwasher-clear").startsWith("A05 洗碗机"));
  assert.ok(html.includes("电磁灶与烤箱两份产品安装图均允许时，烤箱设在灶下。"));
});

test("C photo index uses the shared equipment IDs without duplicate check numbers", () => {
  const rows = read(PHOTO_INDEX_PATH)
    .trim()
    .split(/\r?\n/)
    .map(parseCsvRow);
  const header = rows.shift();
  const records = rows.map(row => Object.fromEntries(header.map((name, index) => [name, row[index]])));
  const ids = records.map(record => record["编号"]);

  assert.equal(new Set(ids).size, ids.length, "photo-index IDs must be unique");
  const text = read(PHOTO_INDEX_PATH);
  assert.match(text, /C-RT09,[^\n]*洗碗机 A05/);
  assert.match(text, /C-KT01,[^\n]*A01\/A03\/A05/);
  assert.match(text, /C-KT02,[^\n]*A06 烟机/);
  assert.match(text, /C-KT03,[^\n]*A02 烤箱功率[^\n]*A05 洗碗机功率/);
  assert.match(text, /C-KT04,[^\n]*A05 洗碗机门[^\n]*A02 烤箱门/);
  assert.match(text, /C-KT05,[^\n]*A05 洗碗机约 600[^\n]*A02 烤箱/);
  assert.match(text, /C-FR06,[^\n]*A05 洗碗机约 600[^\n]*A02 烤箱位/);
  assert.match(text, /C-OB03,[^\n]*W49 厨房端部/);
  assert.match(text, /C-DR04,[^\n]*E01 东过道开口/);
  assert.doesNotMatch(text, /\bU[12]\b/, "photo index must not reintroduce obsolete source-mark IDs");
});
