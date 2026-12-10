"use strict";

const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {test} = require("node:test");
const vm = require("node:vm");

const SCHEMES = ["F", "G", "H"];

class FakeElement {
  constructor() {
    this.value = "";
    this.dataset = {};
    this.textContent = "";
    this.className = "";
    this.hidden = false;
    this.files = [];
    this.handlers = new Map();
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

function formPath(scheme) {
  return `docs/R04-${scheme}复尺记录.html`;
}

function draftKey(scheme) {
  return `162furnish:R04-${scheme}:field-measurement:v1`;
}

function fieldKeys(html) {
  return [...html.matchAll(/data-key="([^"]+)"/g)].map(match => match[1]);
}

function storage(initialDraft) {
  const values = new Map();
  if (initialDraft !== undefined) {
    values.set(initialDraft.key, JSON.stringify(initialDraft.record));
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

function loadForm(scheme, initialDraft) {
  const path = formPath(scheme);
  const html = readFileSync(path, "utf8");
  const script = html.match(/<script>\s*([\s\S]*?)<\/script>/);
  assert.ok(script, `${scheme} record must contain its inline script`);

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
  const document = {
    body: new FakeElement(),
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
  const context = {
    document,
    window: {confirm() { return true; }, print() {}, addEventListener() {}},
    localStorage: storage(initialDraft),
    URL: {createObjectURL() { return "blob:test"; }, revokeObjectURL() {}},
    Blob: class {},
    setTimeout(callback) {
      callback();
    },
  };
  vm.runInNewContext(script[1], context, {filename: path});
  return {
    elements,
    inputs,
    values() {
      return Object.fromEntries(inputs.map(input => [input.dataset.key, input.value]));
    },
  };
}

function importRecord(scheme, record) {
  const form = loadForm(scheme);
  const importFile = form.elements.get("import-file");
  return {
    form,
    async load(payload) {
      await importFile.handlers.get("change")({
        target: {
          files: [{name: `R04-${scheme}复尺记录.json`, async text() { return JSON.stringify(payload); }}],
          value: `R04-${scheme}复尺记录.json`,
        },
      });
      return form.values();
    },
  };
}

async function loadPayload(importer, payload, filename) {
  const importFile = importer.form.elements.get("import-file");
  await importFile.handlers.get("change")({
    target: {
      files: [{name: filename, async text() { return JSON.stringify(payload); }}],
      value: filename,
    },
  });
  return importer.form.values();
}

test("F/G/H records restore only their own draft and retain all shared keys", () => {
  for (const scheme of SCHEMES) {
    const html = readFileSync(formPath(scheme), "utf8");
    const keys = fieldKeys(html);
    assert.equal(new Set(keys).size, keys.length, `${scheme} field keys must be unique`);
    assert.ok(keys.includes("washer-envelope"));
    assert.ok(keys.includes("east-bath-entry"));
    assert.ok(keys.includes("west-bath-trial"));
    assert.ok(keys.includes("balcony-a-trial"));
    assert.ok(keys.includes("gas-property"));
    assert.ok(keys.includes("gate-gas"));
    assert.ok(html.includes(`../drawings/r04-${scheme.toLowerCase()}-full.svg`));
    assert.ok(html.includes(`../drawings/r04-${scheme.toLowerCase()}-kitchen.svg`));
    assert.ok(html.includes(`../drawings/r04-${scheme.toLowerCase()}-laundry.svg`));
    assert.ok(html.includes("R04-F-G-H方案对比册.html"));
    assert.ok(html.includes("../tables/r04-fgh-dimensions.csv"));

    const form = loadForm(scheme, {
      key: draftKey(scheme),
      record: {surveyor: `${scheme} 复尺人`, "east-bath-entry": "610"},
    });
    assert.equal(form.values().surveyor, `${scheme} 复尺人`);
    assert.equal(form.values()["east-bath-entry"], "610");
    assert.equal(form.elements.get("status").textContent, "已恢复当前浏览器中的草稿。");
  }
});

test("F/G/H records import their own JSON and reject another scheme", async () => {
  for (const scheme of SCHEMES) {
    const payload = {
      project: "162furnish",
      plan_version: `R04-${scheme}`,
      exported_at: "2026-12-09T08:00:00.000Z",
      readings: {surveyor: `${scheme} 现场`, "washer-envelope": "650×650×850"},
    };
    const importer = importRecord(scheme, payload);
    const values = await importer.load(payload);
    assert.equal(values.surveyor, `${scheme} 现场`);
    assert.equal(values["washer-envelope"], "650×650×850");
    assert.equal(importer.form.elements.get("status").textContent,
      `已导入 R04-${scheme}复尺记录.json。请复核各段记录。`);

    const other = SCHEMES.find(item => item !== scheme);
    const rejected = importRecord(scheme, payload);
    await rejected.load({...payload, plan_version: `R04-${other}`});
    assert.equal(rejected.form.values().surveyor, "");
    assert.equal(rejected.form.elements.get("status").textContent,
      `导入失败。请选择 R04-${scheme} 导出的 JSON 草稿。`);
  }
});

test("F/G/H records import flat drafts from earlier forms and keep their own draft", async () => {
  const legacyRecord = Object.freeze({
    surveyor: "旧版复尺人",
    "dining-west-clear": "448",
    "d09-template-trial": "D09 至 E01 通过",
    "balcony-a-trial": "阳台 A 待核防水",
    "unknown-obsolete-key": "keep ignored",
  });
  for (const scheme of SCHEMES) {
    const importer = importRecord(scheme, legacyRecord);
    const values = await loadPayload(importer, legacyRecord, `legacy-R04-${scheme}.json`);
    assert.equal(values.surveyor, legacyRecord.surveyor);
    assert.equal(values["dining-west-clear"], "448");
    assert.equal(values["d09-template-trial"], "D09 至 E01 通过");
    assert.equal(values["balcony-a-trial"], "阳台 A 待核防水");
    assert.equal(values["unknown-obsolete-key"], undefined);
    assert.equal(
      importer.form.elements.get("status").textContent,
      `已导入 legacy-R04-${scheme}.json。请复核各段记录。`,
    );

    const other = SCHEMES.find(item => item !== scheme);
    const foreign = importRecord(scheme, legacyRecord);
    await loadPayload(foreign, {project: "162furnish", plan_version: `R04-${other}`, readings: legacyRecord},
      `foreign-R04-${other}.json`);
    assert.equal(foreign.form.values().surveyor, "");
    assert.equal(
      foreign.form.elements.get("status").textContent,
      `导入失败。请选择 R04-${scheme} 导出的 JSON 草稿。`,
    );
  }
});

test("F/G/H records link the shared local sheets and original comparison", () => {
  for (const scheme of SCHEMES) {
    const html = readFileSync(formPath(scheme), "utf8");
    assert.ok(html.includes(`../drawings/r04-${scheme.toLowerCase()}-details.svg`));
    assert.ok(html.includes("../drawings/r04-f-original.svg"));
    assert.ok(html.includes("../reference/original-floor-plan.jpg"));
    assert.ok(html.includes("D09 门内至 E01 连续试走"));
    assert.ok(html.includes("冰箱全开时模板试走"));
    assert.ok(html.includes("多功能房留宿状态"));
    assert.ok(html.includes("西家政单列储藏成品外廓"));
    assert.ok(html.includes("阳台 A 条件不满足时转核 D12"));
  }
});

test("F/G/H records restore a flat draft under the legacy record key", () => {
  for (const scheme of SCHEMES) {
    const legacyKey = `162furnish:R04-${scheme}:measurements:v1`;
    const form = loadForm(scheme, {
      key: legacyKey,
      record: {surveyor: `${scheme} 旧草稿`, "gate-common-layout": "待复核"},
    });
    assert.equal(form.values().surveyor, `${scheme} 旧草稿`);
    assert.equal(form.values()["gate-common-layout"], "待复核");
    assert.equal(form.elements.get("status").textContent, "已恢复当前浏览器中的草稿。");
  }
});

test("F/G/H record generator exposes the agreed module interface", () => {
  const script = readFileSync("scripts/r04_fgh_records.py", "utf8");
  assert.match(script, /def outputs\(variants, source=None\):/);
  assert.match(script, /def normalized_scheme/);
});
