"use strict";

const FieldMeasurement = (() => {
  const numberPattern = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i;

  function fieldMap(config) {
    const fields = [
      ...config.onsite.meta,
      ...config.site_checks.flatMap(station => station.onsite.fields),
    ];
    return new Map(fields.map(field => [field.id, field]));
  }

  function validValue(field, value) {
    if (value === "") return true;
    if (field.type === "number") {
      return Number.isFinite(value) && value >= field.min && (field.max === undefined || value <= field.max);
    }
    if (typeof value !== "string") return false;
    if (field.type === "select") return field.options.some(option => option.value === value);
    if (field.type === "date") {
      if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || value.startsWith("0000")) return false;
      const date = new Date(value + "T00:00:00Z");
      return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
    }
    return field.type === "textarea" || (field.type === "text" && !/[\r\n]/.test(value));
  }

  function parseInput(field, raw) {
    if (field.type === "number" && typeof raw === "string" && numberPattern.test(raw)) return Number(raw);
    return raw;
  }

  function isValidValue(field, raw) {
    return validValue(field, parseInput(field, raw));
  }

  function jointState(states) {
    if (states.includes("fail")) return "fail";
    if (states.includes("pending")) return "pending";
    return "pass";
  }

  function evaluate(config, rawValues) {
    const readings = {};
    for (const [id, field] of fieldMap(config)) {
      const value = parseInput(field, rawValues[id] ?? "");
      if (validValue(field, value) && value !== "") readings[id] = value;
    }

    const rules = new Map(config.site_checks.flatMap(station => station.onsite.checks.map(check => [check.id, check])));
    const outcomes = new Map();
    function resolve(id) {
      if (outcomes.has(id)) return outcomes.get(id);
      const rule = rules.get(id);
      let state;
      let actual_mm;
      if (rule.kind === "all") {
        state = jointState(rule.checks.map(reference => resolve(reference).state));
      } else {
        const values = rule.fields.map(fieldId => readings[fieldId]);
        if (rule.kind === "min_width") {
          const known = values.filter(value => value !== undefined);
          if (known.length) actual_mm = Math.min(...known);
          if (actual_mm < rule.target_mm) state = "fail";
          else state = known.length === values.length ? "pass" : "pending";
        } else {
          state = jointState(values.map(value => {
            if (value === undefined || String(value).trim() === "") return "pending";
            if (value === "no" || (rule.kind === "template" && value !== "yes")) return "fail";
            return "pass";
          }));
        }
      }
      const result = {id, state, actual_mm};
      outcomes.set(id, result);
      return result;
    }

    const points = Object.fromEntries(config.site_checks.map(station => [
      station.id, {checks: station.onsite.checks.map(check => resolve(check.id))},
    ]));
    return {values: readings, points};
  }

  function outcomeText(spec, outcome) {
    if (spec.kind === "min_width") {
      const state = {pass: "达到", fail: "未达到", pending: "待补"}[outcome.state];
      const minimum = outcome.actual_mm === undefined ? "" : " · 已填最小 " + outcome.actual_mm + " mm";
      return state + " · 目标 " + spec.target_mm + " mm" + minimum;
    }
    if (outcome.state === "fail") return spec.kind === "template" ? "未通过" : "未达到";
    if (outcome.state === "pending") return "待补";
    if (spec.kind === "all") return spec.pass_text || "本次实测达到目标";
    return spec.kind === "template" ? "通过" : "已确认";
  }

  function displayValue(field, value) {
    if (value === undefined) return "";
    if (field.type === "select") return field.options.find(option => option.value === value)?.label ?? "";
    return String(value);
  }

  function header(config) {
    const {project, version, plan_version} = config.onsite;
    return {project, format_version: version, plan_version};
  }

  function serialize(config, readings) {
    return JSON.stringify({...header(config), readings}, null, 2) + "\n";
  }

  function isObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function parseJson(config, source) {
    let record;
    try {
      record = JSON.parse(source.replace(/^\uFEFF/, ""));
    } catch {
      return {ok: false, errors: ["JSON 无法解析。"]};
    }
    if (!isObject(record) || Object.keys(record).length !== 4 || !isObject(record.readings)) {
      return {ok: false, errors: ["文件结构不符合现场草稿格式。"]};
    }
    const expected = header(config);
    if (record.project !== expected.project || record.format_version !== expected.format_version ||
        record.plan_version !== expected.plan_version) {
      return {ok: false, errors: ["项目标识、格式版本或方案版本不匹配。"]};
    }
    const fields = fieldMap(config);
    const errors = [];
    for (const [id, value] of Object.entries(record.readings)) {
      const field = fields.get(id);
      if (!field) errors.push("未知字段 " + id);
      else if (!validValue(field, value)) errors.push(field.label + "的读数或格式无效");
    }
    return errors.length ? {ok: false, errors} : {ok: true, record};
  }

  function csvCell(value) {
    return '"' + String(value).replaceAll('"', '""') + '"';
  }

  function spreadsheetText(value) {
    return /^\s*[=+\-@]|^[\t\r\n]/.test(value) ? "'" + value : value;
  }

  function csv(config, rawValues) {
    const result = evaluate(config, rawValues);
    const rows = [["编号", "测点", "字段编号", "项目", "实测值", "单位", "现场核验结果", "备注"]];
    function addFields(id, where, fields) {
      for (const field of fields) {
        const display = displayValue(field, result.values[field.id]);
        const value = typeof result.values[field.id] === "string" ? spreadsheetText(display) : display;
        const isNote = field.type === "textarea";
        rows.push([id, where, field.id, field.label, isNote ? "" : value, field.unit || "", "", isNote ? value : ""]);
      }
    }
    addFields("META", "记录信息", config.onsite.meta);
    for (const {id, where, onsite} of config.site_checks) {
      addFields(id, where, onsite.fields);
      for (const [index, check] of onsite.checks.entries()) {
        const outcome = result.points[id].checks[index];
        rows.push([id, where, check.id, check.label, "", "", outcomeText(check, outcome), ""]);
      }
    }
    return "\uFEFF" + rows.map(row => row.map(csvCell).join(",")).join("\r\n") + "\r\n";
  }

  return {isValidValue, evaluate, outcomeText, displayValue, serialize, parseJson, csv};
})();

if (typeof module === "object" && module.exports) module.exports = FieldMeasurement;
