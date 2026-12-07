"use strict";

const assert = require("node:assert/strict");
const {test} = require("node:test");
const config = require("../data/feasibility.json");
const {csv, evaluate, parseJson, serialize} = require("../scripts/field_measurement.js");

function outcome(readings, station, checkId) {
  return evaluate(config, readings).points[station].checks.find(check => check.id === checkId);
}

test("width equal to the target passes when the template also passes", () => {
  const readings = {d10_has_leaf: "no", d10_min_width: "750", d10_template: "yes"};
  assert.equal(outcome(readings, "S00", "s00_t01").state, "pass");
  readings.d10_min_width = "749.99";
  assert.equal(outcome(readings, "S00", "s00_d10_width").state, "fail");
});

test("missing or invalid widths are pending unless a known width already falls short", () => {
  assert.equal(outcome({}, "S02", "s02_width").state, "pending");
  assert.equal(outcome({d03_top_width: 625, d03_middle_width: "-1"}, "S02", "s02_width").state, "pending");
  const low = outcome({d03_bottom_width: "624.99"}, "S02", "s02_width");
  assert.equal(low.state, "fail");
  assert.equal(low.actual_mm, 624.99);
});

test("template and kitchen function failures appear before the other fields are complete", () => {
  assert.equal(outcome({d10_template: "no"}, "S00", "s00_t01").state, "fail");
  assert.equal(outcome({d03_template: "no"}, "S02", "s02_kitchen_all").state, "fail");
  assert.equal(outcome({d03_hold: "no"}, "S02", "s02_kitchen_all").state, "fail");
  const readings = {
    d03_top_width: 626, d03_middle_width: 625, d03_bottom_width: 627, d03_template: "yes",
    d03_hold: "yes", d03_close_latch: "yes", d03_partition: "yes",
  };
  assert.equal(outcome(readings, "S02", "s02_kitchen_all").state, "pending");
  readings.d03_hardware = "yes";
  assert.equal(outcome(readings, "S02", "s02_kitchen_all").state, "pass");
});

test("the two-door segment requires both widths, actual order, and a continuous walk", () => {
  const readings = {
    d07_top: 650, d07_middle: 651, d07_bottom: 650,
    d08_top: 651, d08_middle: 652, d08_bottom: 650,
    d07_walk: "yes", d08_walk: "yes",
  };
  assert.equal(outcome(readings, "S05", "s05_pair").state, "pending");
  readings.d07_d08_walk = "yes";
  assert.equal(outcome(readings, "S05", "s05_pair").state, "pending");
  readings.d07_d08_sequence = "先开 D07，再开 D08";
  assert.equal(outcome(readings, "S05", "s05_pair").state, "pass");
  readings.d07_d08_walk = "no";
  assert.equal(outcome(readings, "S05", "s05_pair").state, "fail");
});

test("the bedroom minimum includes handle height, and cabinet retreat has its own prerequisites", () => {
  const bedroom = {d01_top: 628, d01_waist: 630, d01_bottom: 625, d01_walk: "yes"};
  assert.equal(outcome(bedroom, "S06", "s06_bedroom").state, "pending");
  bedroom.d01_handle_width = 624;
  assert.equal(outcome(bedroom, "S06", "s06_bedroom").state, "fail");
  bedroom.d01_handle_width = 625;
  assert.equal(outcome(bedroom, "S06", "s06_bedroom").state, "pass");

  const cabinet = {cabinet_retreat: 300, cabinet_independent: "yes", cabinet_restorable: "yes"};
  assert.equal(outcome(cabinet, "S03", "s03_test_ready").state, "pending");
  cabinet.cabinet_no_services = "yes";
  assert.equal(outcome(cabinet, "S03", "s03_test_ready").state, "pass");
  cabinet.cabinet_restorable = "no";
  assert.equal(outcome(cabinet, "S03", "s03_test_ready").state, "fail");
});

test("each dining route requires four chairs pulled out", () => {
  assert.equal(outcome({t03_walk: "yes"}, "S07", "s07_t03").state, "pending");
  assert.equal(outcome({chair_setup: "no", t03_walk: "yes"}, "S07", "s07_t03").state, "fail");
  assert.equal(outcome({chair_setup: "yes", t03_walk: "yes"}, "S07", "s07_t03").state, "pass");
  assert.equal(outcome({t03_walk: "no"}, "S07", "s07_all").state, "fail");
});

test("JSON round-trip retains raw IDs, versions, notes, and recomputes conclusions", () => {
  const input = {date: "2026-12-07", d10_min_width: 750, d10_template: "yes", site_notes: "  复尺\n第二行“备注”  "};
  const {ok, record} = parseJson(config, serialize(config, input));
  assert.equal(ok, true);
  assert.deepEqual(record, {project: "162furnish", format_version: 1, plan_version: "R03", readings: input});
  assert.equal(outcome(record.readings, "S00", "s00_t01").state, "pass");
  assert.equal(parseJson(config, serialize(config, {})).ok, true);

  for (const invalid of [
    {...record, format_version: 2},
    {...record, project: "other"},
    {...record, plan_version: "R02"},
    {...record, checks: {s00_t01: "pass"}},
    {...record, readings: {unknown: 750}},
    {...record, readings: {d10_min_width: "750"}},
    {...record, readings: {d10_min_width: -1}},
    {...record, readings: {d10_template: "maybe"}},
    {...record, readings: {date: "2026-02-29"}},
  ]) {
    assert.equal(parseJson(config, JSON.stringify(invalid)).ok, false);
  }
});

test("CSV includes UTF-8 BOM, units, live results, and escaped Chinese multiline notes", () => {
  const output = csv(config, {d10_min_width: 750, d10_template: "yes", site_notes: '实测,"入口"\n第二行', recorder: "=1+1"});
  assert.ok(output.startsWith("\uFEFF"));
  assert.ok(output.includes('"实测,""入口""\n第二行"'));
  assert.ok(output.includes('"750","mm"'));
  assert.ok(output.includes("本次实测达到目标"));
  assert.ok(output.includes('"' + "'=1+1" + '"'));
  assert.ok(output.endsWith("\r\n"));
});
