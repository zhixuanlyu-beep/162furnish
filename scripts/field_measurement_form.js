(function () {
  "use strict";

  const engine = FieldMeasurement;
  const schema = JSON.parse(document.getElementById("record-schema").textContent);
  const form = document.getElementById("measurement-form");
  const navigation = document.getElementById("station-nav");
  const toolbar = document.getElementById("toolbar");
  const saveStatus = document.getElementById("save-status");
  const actionStatus = document.getElementById("action-status");
  const fileInput = document.getElementById("import-file");
  const fields = new Map();
  const checks = new Map();
  const draftKey = "162furnish:R03:field-measurement:v1";

  function element(tag, className, content) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (content !== undefined) node.textContent = content;
    return node;
  }

  function inputFor(field) {
    if (field.type === "textarea") return element("textarea");
    if (field.type === "select") {
      const select = element("select");
      select.append(new Option("待记录", ""));
      for (const option of field.options) select.append(new Option(option.label, option.value));
      return select;
    }
    const input = element("input");
    input.type = field.type;
    if (field.type === "number") {
      input.step = "any";
      input.inputMode = "decimal";
      if (field.min !== undefined) input.min = field.min;
      if (field.max !== undefined) input.max = field.max;
    }
    return input;
  }

  function renderField(field) {
    const isLong = field.type === "textarea";
    const wrapper = element("div", isLong ? "field wide" : "field");
    const label = element("label", "field-name", field.unit ? field.label + "（" + field.unit + "）" : field.label);
    label.htmlFor = "field-" + field.id;
    const input = inputFor(field);
    input.id = label.htmlFor;
    input.name = field.id;
    const printedValue = element("div", "print-value print-only");
    wrapper.append(label, input);
    if (field.help) {
      const help = element("p", "field-help", field.help);
      help.id = input.id + "-help";
      input.setAttribute("aria-describedby", help.id);
      wrapper.append(help);
    }
    wrapper.append(printedValue, element("div", "print-value print-blank print-only"));
    fields.set(field.id, {field, input, printedValue});
    return wrapper;
  }

  function fieldGrid(specs) {
    const grid = element("div", "fields");
    grid.append(...specs.map(renderField));
    return grid;
  }

  function renderCheck(check) {
    const wrapper = element("div", "result");
    const label = element("strong", "result-label", check.label);
    const value = element("span", "result-value");
    const blank = element("span", "blank-result print-only", "待补");
    wrapper.append(label, value, blank);
    checks.set(check.id, {spec: check, wrapper, value});
    return wrapper;
  }

  function render() {
    const metadata = element("section", "metadata");
    metadata.append(element("h2", null, "记录信息"), fieldGrid(schema.onsite.meta));
    form.append(metadata);
    for (const station of schema.site_checks) {
      const link = element("a", null, station.id);
      link.href = "#" + station.id;
      link.setAttribute("aria-label", station.id + " " + station.where);
      navigation.append(link);

      const section = element("section", "section");
      section.id = station.id;
      const heading = element("h2");
      heading.append(element("span", "station-id", station.id), station.where);
      const results = element("div", "results");
      results.setAttribute("aria-live", "polite");
      results.append(...station.onsite.checks.map(renderCheck));
      section.append(
        heading,
        element("p", "method", station.measure),
        element("p", "criteria", station.criteria),
        fieldGrid(station.onsite.fields),
        results,
      );
      form.append(section);
    }
    navigation.hidden = false;
    toolbar.hidden = false;
  }

  function message(target, content, error = false) {
    target.dataset.error = String(error);
    target.textContent = content;
  }

  function download(name, mimeType, content) {
    const url = URL.createObjectURL(new Blob([content], {type: mimeType}));
    const link = element("a");
    link.href = url;
    link.download = name;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function print(mode) {
    document.body.dataset.print = mode;
    window.print();
  }

  document.getElementById("print-blank").addEventListener("click", () => print("blank"));
  document.getElementById("print-record").addEventListener("click", () => print("record"));
  window.addEventListener("afterprint", () => delete document.body.dataset.print);
  form.addEventListener("submit", event => event.preventDefault());

  function valuesFromForm() {
    const values = {};
    for (const [id, {input}] of fields) values[id] = input.value;
    return values;
  }

  function update() {
    const raw = valuesFromForm();
    const result = engine.evaluate(schema, raw);
    let invalid = false;
    for (const [id, {field, input, printedValue}] of fields) {
      const bad = input.validity.badInput || !engine.isValidValue(field, raw[id]);
      input.setAttribute("aria-invalid", String(bad));
      const display = bad ? "待补" : engine.displayValue(field, result.values[id]);
      printedValue.textContent = display;
      invalid ||= bad;
    }
    for (const point of Object.values(result.points)) {
      for (const outcome of point.checks) {
        const {spec, wrapper, value} = checks.get(outcome.id);
        const text = engine.outcomeText(spec, outcome);
        if (value.textContent !== text) value.textContent = text;
        wrapper.dataset.state = outcome.state;
      }
    }
    return {readings: result.values, invalid};
  }

  function save(current) {
    try {
      const text = engine.serialize(schema, current.readings);
      localStorage.setItem(draftKey, text);
      message(saveStatus, current.invalid
        ? "已保存有效读数和备注。请补齐标红项。"
        : "草稿已保存到当前浏览器。");
    } catch {
      message(saveStatus, "当前浏览器无法保存草稿。可导出 JSON 保留已填记录。", true);
    }
  }

  function setRecord(record) {
    const values = record.readings;
    for (const [id, {input}] of fields) input.value = values[id] ?? "";
    return update();
  }

  function restore() {
    try {
      const stored = localStorage.getItem(draftKey);
      if (stored !== null) {
        const parsed = engine.parseJson(schema, stored);
        if (!parsed.ok) {
          message(saveStatus, "已保存的草稿无法读取。填写后会保存新的草稿。", true);
          return;
        }
        setRecord(parsed.record);
      }
      // A browser may allow reads while denying all writes.
      const probe = draftKey + ":probe";
      localStorage.setItem(probe, "1");
      localStorage.removeItem(probe);
      message(saveStatus, stored === null ? "填写后会自动保存草稿。" : "已恢复当前浏览器的草稿。");
    } catch {
      message(saveStatus, "当前浏览器无法保存草稿。可导出 JSON 保留已填记录。", true);
    }
  }

  function exportRecord(kind) {
    const current = update();
    const baseName = "162furnish-R03-现场复尺";
    if (kind === "JSON") {
      const text = engine.serialize(schema, current.readings);
      download(baseName + ".json", "application/json;charset=utf-8", text);
    } else {
      download(baseName + ".csv", "text/csv;charset=utf-8", engine.csv(schema, current.readings));
    }
    message(actionStatus, current.invalid
      ? "已导出有效读数和备注，标红项待补。"
      : "已导出 " + kind + "。", current.invalid);
  }

  form.addEventListener("input", () => {
    message(actionStatus, "");
    save(update());
  });
  document.getElementById("export-json").addEventListener("click", () => exportRecord("JSON"));
  document.getElementById("export-csv").addEventListener("click", () => exportRecord("CSV"));
  document.getElementById("import-json").addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", async () => {
    const file = fileInput.files[0];
    fileInput.value = "";
    if (!file) return;
    let parsed;
    try {
      parsed = engine.parseJson(schema, await file.text());
    } catch {
      message(actionStatus, "无法读取所选文件。请重新选择 JSON 草稿。", true);
      return;
    }
    if (!parsed.ok) {
      message(actionStatus, "导入失败。" + parsed.errors.join("；"), true);
      return;
    }
    if (!window.confirm("用这份 R03 记录替换当前表单和浏览器草稿？")) {
      message(actionStatus, "已取消导入。");
      return;
    }
    save(setRecord(parsed.record));
    message(actionStatus, "已导入记录并重新核验。");
  });

  render();
  update();
  restore();
})();
