"""Stage and validate the private Batch 04 native report without modifying the model."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import urldefrag, urljoin
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artifacts/batch04"
REPORT = ART / "Building Energy Intelligence.Report"
MODEL = ART / "Building Energy Intelligence.SemanticModel"
THEME = ROOT / "powerbi/theme.json"
SCHEMAS = ART / "pbir_schema_cache"
THEME_PATH = Path("StaticResources/RegisteredResources/BuildingEnergyIntelligence.json")
SCHEMA_BASE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
VISUAL_SCHEMA = SCHEMA_BASE + "visualContainer/2.9.0/schema.json"
NAVY, BLUE, GREEN, CYAN, AMBER = "#08338F", "#0554A3", "#29B582", "#00B8E0", "#D97706"
WHITE, MUTED, BORDER = "#FFFFFF", "#475569", "#DCE5EF"
PAGE_NAMES = (
    "Executive Overview", "Energy Performance", "Expected Consumption & Model Performance",
    "Anomaly Investigation", "Methodology & Data Quality",
)
NAV_LABELS = ("Executive Overview", "Energy Performance", "Expected & Model", "Anomaly Investigation", "Methodology & Data Quality")
WIDTH, HEIGHT = 1600, 900

OBS = "ObservationHour"
CAL = "Calendar"
BLD = "Building"
EP = "Episode"
MET = "ModelMetrics"
TAIL = "ModelErrorTail"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def stable(*parts):
    return sha256("|".join(parts).encode()).hexdigest()[:20]


def literal_value(value):
    if isinstance(value, str):
        return "'" + value.replace("'", "''") + "'"
    if isinstance(value, bool):
        return str(value).lower()
    if value is None:
        return "null"
    if isinstance(value, float):
        return str(value) + "D"
    return str(value) + "L"


def literal(value):
    return {"expr": {"Literal": {"Value": literal_value(value)}}}


def fill(color):
    return {"solid": {"color": literal(color)}}


def field(table, name, kind="Column"):
    return {kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}


def projection(table, name, label=None, kind="Column", average=False):
    binding = field(table, name, kind)
    ref = f"{table}.{name}"
    if average:
        binding = {"Aggregation": {"Expression": binding, "Function": 1}}
        ref = f"Avg({ref})"
    return {"field": binding, "queryRef": ref, "nativeQueryRef": name,
            "displayName": label or name}


def measure(name, label=None, table=OBS):
    return projection(table, name, label, "Measure")


def measure_fields(names):
    return [measure(name) for name in names]


def categorical(table, name, values, exclude=False):
    column = {"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": name}}
    selected = {"In": {"Expressions": [column],
                       "Values": [[{"Literal": {"Value": literal_value(value)}}] for value in values]}}
    return {"Version": 2, "From": [{"Name": "s", "Entity": table, "Type": 0}],
            "Where": [{"Condition": {"Not": {"Expression": selected}} if exclude else selected}]}


def style(title, background, color):
    result = {"background": [{"properties": {"show": literal(True), "color": fill(background),
                                              "transparency": literal(0.0)}}],
              "border": [{"properties": {"show": literal(True), "color": fill(BORDER), "radius": literal(6)}}]}
    if title:
        result["title"] = [{"properties": {"show": literal(True), "text": literal(title),
                                           "fontColor": fill(color), "fontFamily": literal("Segoe UI"),
                                           "fontSize": literal(13.0), "bold": literal(True)}}]
    return result


class Page:
    def __init__(self, root, page_ids, index, page_schema, subtitle):
        self.name = PAGE_NAMES[index]
        self.id = page_ids[index]
        self.root = root / "definition/pages" / self.id
        self.visuals = []
        self.page = {"$schema": page_schema, "name": self.id, "displayName": self.name,
                     "displayOption": "FitToPage", "height": HEIGHT, "width": WIDTH}
        self.text("identity", (32, 16, 1536, 50), "Building Energy Intelligence  |  " + self.name,
                  background=NAVY, color=WHITE, size=22, bold=True)
        for nav_index, target in enumerate(page_ids):
            self.nav(NAV_LABELS[nav_index], (32 + nav_index * 309, 78, 300, 42),
                     target, nav_index == index)
        self.text("scope", (32, 130, 1536, 39), subtitle, color=MUTED, size=13)

    def add(self, key, visual_type, box, title=None, roles=None, filters=(), objects=None,
            sort=None, background=WHITE, color=NAVY):
        x, y, width, height = box
        order = len(self.visuals) + 1
        visual_id = stable(self.id, key)
        visual = {"visualType": visual_type, "visualContainerObjects": style(title, background, color)}
        if roles:
            visual["query"] = {"queryState": {role: {"projections": items} for role, items in roles.items()}}
        if sort:
            binding, direction = sort
            visual["query"]["sortDefinition"] = {"sort": [{"field": binding["field"], "direction": direction}]}
        if objects:
            visual["objects"] = objects
        record = {"$schema": VISUAL_SCHEMA, "name": visual_id,
                  "position": {"x": x, "y": y, "z": order * 1000, "width": width,
                               "height": height, "tabOrder": order * 1000}, "visual": visual}
        if filters:
            record["filterConfig"] = {"filters": [
                {"name": stable(visual_id, str(i)), "field": field(table, column), "type": "Categorical",
                 "filter": categorical(table, column, values, exclude)}
                for i, (table, column, values, exclude) in enumerate(filters)]}
        self.visuals.append(record)
        return visual_id

    def nav(self, label, box, target, selected):
        background = BLUE if selected else NAVY
        default = {"id": "default"}
        objects = {
            "icon": [{"properties": {"show": literal(False)}},
                     {"selector": default, "properties": {"placement": literal("left")}}],
            "text": [{"properties": {"show": literal(True)}},
                     {"selector": default, "properties": {
                         "text": literal(label), "fontColor": fill(WHITE), "fontFamily": literal("Segoe UI"),
                         "fontSize": literal(14.0), "horizontalAlignment": literal("center"),
                     }}],
            "fill": [{"properties": {"show": literal(True)}},
                     {"selector": default, "properties": {
                         "fillColor": fill(background), "transparency": literal(0.0),
                     }}],
            "shape": [{"selector": default, "properties": {
                "tileShape": literal("rectangleRounded"), "roundEdge": literal(6),
            }}],
        }
        visual_id = self.add("nav-" + target, "actionButton", box, objects=objects, background=background)
        nav = self.visuals[-1]["visual"]["visualContainerObjects"]
        nav["background"][0]["properties"]["show"] = literal(False)
        nav["border"][0]["properties"]["show"] = literal(False)
        nav["visualLink"] = [{"properties": {
            "show": literal(True), "type": literal("PageNavigation"), "navigationSection": literal(target),
        }}]
        return visual_id

    def text(self, key, box, content, *, title=None, background=WHITE, color=NAVY, size=14, bold=False):
        text_style = {"fontFamily": "Segoe UI", "fontSize": f"{size}pt", "color": color}
        if bold:
            text_style["fontWeight"] = "bold"
        paragraphs = [{"textRuns": [{"value": line, "textStyle": text_style}]} for line in content.split("\n")]
        return self.add(key, "textbox", box, title, background=background, color=color,
                        objects={"general": [{"properties": {"paragraphs": paragraphs}}]})

    def slicer(self, key, box, table, column, title, *, selected=None, single=False):
        objects = {"data": [{"properties": {"mode": literal("Dropdown")}}],
                   "header": [{"properties": {"show": literal(True), "text": literal(title),
                                              "fontColor": fill(NAVY), "textSize": literal(12)}}],
                   "selection": [{"properties": {"singleSelect": literal(single),
                                                 "selectAllCheckboxEnabled": literal(False)}}]}
        if selected is not None:
            objects["general"] = [{"properties": {"filter": {"filter": categorical(table, column, [selected])}}}]
        return self.add(key, "slicer", box, roles={"Values": [projection(table, column, title)]}, objects=objects)

    def card(self, key, box, title, binding):
        return self.add(key, "cardVisual", box, title, {"Data": [binding]})

    def chart(self, key, visual_type, box, title, category, series, colors, *, tools=(), sort=None):
        roles = {"Category": [category], "Y": series}
        if tools:
            roles["Tooltips"] = measure_fields(tools)
        objects = {"dataPoint": [{"properties": {"fill": fill(colors[0])}}] + [
            {"selector": {"metadata": binding["queryRef"]}, "properties": {"fill": fill(color)}}
            for binding, color in zip(series, colors, strict=True)]}
        if visual_type == "lineChart":
            objects["markers"] = [{"properties": {"show": literal(True)}}]
        return self.add(key, visual_type, box, title, roles, sort=sort, objects=objects)

    def table(self, key, box, title, fields, *, sort=None, filters=()):
        return self.add(key, "tableEx", box, title, {"Values": fields}, sort=sort, filters=filters)

    def interactions(self, disabled):
        self.page["visualInteractions"] = [
            {"source": source, "target": target, "type": "NoFilter"}
            for source, target in disabled if source != target]

    def save(self):
        write(self.root / "page.json", self.page)
        for visual in self.visuals:
            write(self.root / "visuals" / visual["name"] / "visual.json", visual)


def common_slicers(page, *, date=False, tariff=False, default_year=None):
    a = page.slicer("time", (32, 174, 370, 76), CAL, "date" if date else "year",
                    "Date" if date else "Year", selected=default_year, single=default_year is not None)
    b = page.slicer("building", (414, 174, 370, 76), BLD, "building_id", "Building")
    c = page.slicer("hour", (796, 174, 370, 76), "Hour", "nominal_hour_label", "Nominal hour")
    if tariff:
        page.slicer("tariff", (1178, 174, 390, 76), "Tariff", "scenario", "Hypothetical tariff",
                    selected="Reference illustrative", single=True)
    return a, b, c


MONTH = projection(CAL, "month_start", "Month")
HOUR = projection("Hour", "nominal_hour_label", "Nominal hour")
BUILDING = projection(BLD, "building_id", "Building")
COVERAGE = ("Observed Electricity Hours", "Nominal Building Hours")
COOLING_COVERAGE = ("Observed Cooling Hours", "Nominal Building Hours")
EXCESS = measure("Potential Excess Electricity kWh", "Potential excess (kWh)")
PEAK = measure("Complete Coincident Peak kW", "Complete-hour peak (kW)")
COMPLETE = measure("Complete Electricity Site Hours", "Complete site-hours")
ELECTRICITY = measure("Observed Electricity kWh", "Observed electricity (kWh)")
COOLING = measure("Cooling Thermal kWh", "Cooling thermal energy (kWh)")
EUI = measure("Electricity EUI kWh per m2", "Electricity EUI (kWh/m²)")
RANK = measure("Investigation Priority", "Priority", EP)
COST = measure("Hypothetical Excess Cost USD", "Hypothetical hourly cost (USD)")
COMMON_METRICS = ((MET, "population", ("common",), False),)
COMMON_TAIL = ((TAIL, "population", ("common",), False),)


def episode_fields():
    return [RANK, projection(EP, "episode_key", "Episode key"), projection(EP, "building_id", "Building"),
            projection(EP, "start_nominal", "Start (nominal)"), projection(EP, "end_nominal", "End (nominal)"),
            projection(EP, "sign", "Sign"), projection(EP, "hours", "Duration (h)"),
            projection(EP, "potential_excess_kwh", "Full episode excess (kWh)"),
            measure("Episode Hypothetical Cost USD", "Hypothetical episode cost (USD)", EP)]


def executive(page):
    common_slicers(page, tariff=True, default_year=2017)
    for index, (label, binding) in enumerate((
        ("Observed electricity (kWh)", ELECTRICITY), ("Electricity EUI (kWh/m²)", EUI),
        ("Complete coincident peak (kW)", PEAK), ("Cooling thermal energy (kWh)", COOLING),
        ("Potential excess (kWh)", EXCESS), ("Anomaly rate", measure("Anomaly Rate")),
        ("Hypothetical hourly cost (USD)", COST),
    )):
        first_row = index < 4
        position = index if first_row else index - 4
        page.card(f"kpi-{index}", (32 + position * (387 if first_row else 516),
                                   256 if first_row else 336, 375 if first_row else 504, 70), label, binding)
    page.chart("monthly-electric", "lineChart", (32, 416, 760, 201), "Observed electricity by month · kWh",
               MONTH, [ELECTRICITY], [BLUE], tools=COVERAGE, sort=(MONTH, "Ascending"))
    page.chart("monthly-thermal", "lineChart", (804, 416, 764, 201), "Cooling thermal energy by month · thermal kWh",
               MONTH, [COOLING], [CYAN], tools=COOLING_COVERAGE, sort=(MONTH, "Ascending"))
    page.table("building-excess", (32, 628, 562, 206), "Potential hourly excess by building",
               [BUILDING, EXCESS, COST], sort=(EXCESS, "Descending"))
    page.table("priorities", (606, 628, 962, 206), "Investigation priorities · full episodes starting in scope",
               episode_fields(), sort=(RANK, "Ascending"))
    page.text("footer", (32, 846, 1536, 40),
              "EUI uses provisional reported area. Potential excess is an investigation signal. Tariffs and costs are hypothetical.",
              size=12, color=MUTED)


def energy(page, exports):
    time, building, hour = common_slicers(page)
    page.card("peak", (1178, 174, 190, 76), "Coincident peak (kW)", PEAK)
    page.card("hours", (1380, 174, 188, 76), "Complete site-hours", COMPLETE)
    left, right = 32, 804
    for key, box, title, binding in (
        ("building-electric", (left, 256, 760, 188), "Observed electricity by building · kWh", ELECTRICITY),
        ("building-eui", (left, 456, 760, 188), "Electricity EUI · kWh per provisional reported m²", EUI),
    ):
        page.chart(key, "clusteredBarChart", box, title, BUILDING, [binding], [BLUE],
                   tools=COVERAGE, sort=(binding, "Descending"))
    page.chart("monthly", "lineChart", (right, 256, 764, 188), "Observed electricity by month · kWh",
               MONTH, [ELECTRICITY], [BLUE], tools=COVERAGE, sort=(MONTH, "Ascending"))
    page.chart("hourly", "lineChart", (right, 456, 764, 188), "Observed electricity by nominal hour · kWh",
               HOUR, [ELECTRICITY], [BLUE], tools=COVERAGE, sort=(HOUR, "Ascending"))
    page.chart("cooling", "lineChart", (left, 656, 760, 182), "Cooling trend · thermal kWh",
               MONTH, [COOLING], [CYAN], tools=COOLING_COVERAGE, sort=(MONTH, "Ascending"))
    with (exports / "building.csv").open(encoding="utf-8-sig", newline="") as handle:
        sample_building = min(row["building_id"] for row in csv.DictReader(handle))
    with (exports / "date.csv").open(encoding="utf-8-sig", newline="") as handle:
        days = [int(row["date_key"]) for row in csv.DictReader(handle) if "2016-02-01" <= row["date"][:10] <= "2016-02-07"]
    require(len(days) == 7, "Scatter demonstration dates are absent")
    scatter = page.add("temperature", "scatterChart", (right, 656, 764, 182),
                       "Temperature (°C) vs electricity (kWh) · one building, 1–7 Feb 2016",
                       {"Category": [projection(OBS, "nominal_timestamp", "Nominal hour label")],
                        "X": [projection(OBS, "air_temperature_c", "Temperature (°C)", average=True)],
                        "Y": [projection(OBS, "electricity_kwh", "Observed electricity (kWh)", average=True)]},
                       filters=((BLD, "building_id", (sample_building,), False),
                                (CAL, "date_key", days, False), (OBS, "air_temperature_c", (None,), True),
                                (OBS, "electricity_kwh", (None,), True)),
                       objects={"dataPoint": [{"properties": {"fill": fill(BLUE)}}]})
    page.interactions((source, scatter) for source in (time, building, hour))
    page.text("footer", (32, 848, 1536, 38),
              "Peak uses complete coincident nominal hours. The fixed scatter uses paired observations on nominal labels and is independent of the page slicers.",
              color=MUTED, size=12)


def modeling(page):
    common_slicers(page)
    page.card("expected", (1178, 174, 390, 76), "Expected electricity · evaluable hours (kWh)",
              measure("Expected Electricity kWh"))
    paired = measure("Paired Observed Electricity kWh", "Observed electricity on paired hours")
    expected = measure("Expected Electricity kWh", "Expected electricity")
    page.chart("paired", "lineChart", (32, 256, 760, 259),
               "Paired observed and expected electricity by month · kWh", MONTH, [paired, expected], [BLUE, GREEN],
               tools=("Evaluable Building Hours", "Nominal Building Hours"), sort=(MONTH, "Ascending"))
    nominal = projection(OBS, "nominal_timestamp", "Nominal hour label")
    residual = projection(OBS, "residual_kwh", "Mean residual (kWh)", average=True)
    page.chart("residual", "lineChart", (804, 256, 764, 259),
               "Mean hourly residual across evaluable buildings · observed minus expected (kWh)",
               nominal, [residual], [BLUE], tools=("Evaluable Building Hours",), sort=(nominal, "Ascending"))
    metrics_filter = page.slicer("metrics-fold", (32, 526, 760, 76), MET, "partition", "Frozen metrics partition",
                                 selected="holdout", single=True)
    tail_filter = page.slicer("tail-fold", (804, 526, 764, 76), TAIL, "partition", "Frozen error-tail partition",
                              selected="holdout", single=True)
    model_id = projection(MET, "model_id", "Model")
    metrics = page.table("metrics", (32, 610, 760, 189), "Frozen scores · common evaluation population",
                         [model_id, projection(MET, "rows", "Evaluable rows"),
                          measure("MAE kWh", "MAE (kWh)", MET), measure("RMSE kWh", "RMSE (kWh)", MET),
                          measure("WAPE", "WAPE", MET), measure("Model Coverage", "Coverage", MET)],
                         sort=(model_id, "Ascending"), filters=COMMON_METRICS)
    tail = page.table("tail", (804, 610, 764, 189), "Squared-error concentration · common population",
                      [projection(TAIL, "model_id", "Model"), projection(TAIL, "max_absolute_error_kwh", "Max error (kWh)"),
                       measure("Top One Percent Squared Error Share", "Largest 1% share", TAIL),
                       projection(TAIL, "leading_building_squared_error_share", "Leading building share")],
                      filters=COMMON_TAIL)
    page.interactions([(metrics, tail), (tail, metrics), (metrics_filter, tail), (tail_filter, metrics)])
    page.text("footer", (32, 811, 1536, 75),
              "Ridge did not improve holdout MAE or WAPE over either reference. Extreme observed readings dominate squared errors.\n"
              "Frozen scores use their own partition selectors. Building, year and hour filters change the paired charts only.", color=MUTED, size=13)


def anomalies(page):
    common_slicers(page, date=True, tariff=True)
    positive = measure("Positive Episodes Starting in Scope", "Positive episodes", EP)
    negative = measure("Negative Episodes Starting in Scope", "Negative episodes", EP)
    for index, (title, binding) in enumerate((("Positive episodes starting in scope", positive),
                                             ("Negative episodes starting in scope", negative),
                                             ("Anomaly rate · hourly scope", measure("Anomaly Rate")),
                                             ("Hypothetical cost · hourly scope", COST))):
        page.card("kpi-" + str(index), (32 + index * 387, 256, 375, 76), title, binding)
    day = projection(CAL, "date", "Start date")
    page.chart("starts", "clusteredColumnChart", (32, 344, 760, 226),
               "Episodes by nominal start date · positive and negative", day, [positive, negative],
               [AMBER, "#64748B"], sort=(day, "Ascending"))
    page.chart("concentration", "clusteredBarChart", (804, 344, 764, 226),
               "Positive hourly potential excess by building · kWh", BUILDING, [EXCESS], [AMBER],
               tools=("Flagged Building Hours", "Evaluable Building Hours"), sort=(EXCESS, "Descending"))
    page.table("episodes", (32, 582, 1536, 246), "Investigation queue · full episodes starting in scope",
               episode_fields(), sort=(RANK, "Ascending"))
    page.text("footer", (32, 840, 1536, 46),
              "Hourly totals follow the selected hours. Episode totals include the full episode if its start is selected. Signals warrant investigation. Costs use hypothetical tariffs.",
              color=MUTED, size=12)


def methodology(page):
    page.text("source", (32, 180, 760, 72),
              "BDG2 revision 9b97ccbe90096aff42ed4fd6493bf7ae692d7118 · 20 locked Bull / Education buildings",
              title="Pinned source and cohort", size=13)
    page.text("alignment-warning", (804, 180, 764, 72),
              "Physical timestamp alignment is unverified. Weather joins match exact site and nominal hour labels.",
              title="Time alignment limitation", size=13)
    year = projection(CAL, "year", "Year")
    page.table("coverage", (32, 264, 1536, 152), "Observed and paired coverage by calendar year · building-hours",
               [year, *measure_fields(("Nominal Building Hours", "Observed Electricity Hours", "Observed Cooling Hours",
                                       "Evaluable Building Hours", "Flagged Building Hours"))],
               sort=(year, "Ascending"))
    panels = [
        ("folds", "Chronological folds and missingness",
         "Training: Jan–Sep 2016. Validation: Oct–Dec 2016. Holdout: 2017.\n"
         "Observed zero is a reading. Missing values remain blank.\n"
         "Expected electricity and anomaly flags are absent from training hours."),
        ("units", "Units and floor area",
         "Electricity uses kWh. Cooling uses thermal kWh on its own scale.\n"
         "Peak is the highest complete coincident hourly-average kW.\n"
         "EUI uses reported floor area. The area definition remains provisional."),
        ("dst", "Nominal time and DST",
         "Source labels retain their original clock representation.\n"
         "Potential DST transition labels are excluded from weather-sensitive evaluation.\n"
         "Interval start/end and weather sampling conventions remain unresolved."),
        ("evidence", "Frozen evidence and extreme observations",
         "The Model Performance page reports common-population errors and the largest 1% share.\n"
         "Extreme observed readings were retained. Ridge trailed the baseline references on holdout.\n"
         "See HANDOFF.md for the locked cohort and frozen policy receipts."),
        ("interpret", "Research interpretation",
         "Anomaly episodes are investigation candidates. Potential excess is an estimate.\n"
         "Tariffs are hypothetical scenarios. Actual bills, confirmed waste and savings require independent evidence."),
        ("rights", "Data governance",
         "Redistribution rights remain unresolved. Keep this report, detailed evidence and source-derived records local.\n"
         "This portfolio analysis is an independent research project."),
    ]
    for index, (key, title, content) in enumerate(panels):
        page.text(key, (32 + (index % 2) * 772, 428 + (index // 2) * 150, 760, 138),
                  content, title=title, color=MUTED, size=14)

def verify_model(receipt):
    expected = read(receipt)
    actual = {p.relative_to(MODEL).as_posix(): digest(p) for p in MODEL.rglob("*")
              if p.is_file() and ".pbi" not in p.relative_to(MODEL).parts}
    require(expected == actual, "Semantic model definitions differ from the pre-authoring hashes")
    bindings = {}
    tables = MODEL / "definition/tables"
    for path in tables.glob("*.tmdl"):
        body = path.read_text(encoding="utf-8-sig")
        bindings[path.stem] = {"Column": set(), "Measure": set()}
        for kind, quoted, bare in re.findall(r"(?mi)^\t(column|measure)\s+(?:'([^']+)'|([^\s=]+))", body):
            bindings[path.stem][kind.capitalize()].add(quoted or bare)
    relpath = MODEL / "definition/relationships.tmdl"
    relationships = len(re.findall(r"(?m)^relationship ", relpath.read_text(encoding="utf-8-sig")))
    counts = len(bindings), relationships, sum(len(fields["Measure"]) for fields in bindings.values())
    require(counts == (8, 6, 26), f"Unexpected semantic model object counts: {counts}")
    return bindings


def bundle_schemas():
    require((SCHEMAS / "index.json").is_file(), "Missing cached official PBIR schemas")
    index = read(SCHEMAS / "index.json")
    aliases = {url: "source" + str(number) for number, url in enumerate(index)}

    def remap(value, origin):
        if isinstance(value, list):
            return [remap(item, origin) for item in value]
        if not isinstance(value, dict):
            return value
        result = {}
        for key, item in value.items():
            if key == "$ref":
                target, pointer = urldefrag(urljoin(origin, item))
                require(target in aliases, "Uncached schema dependency")
                result[key] = "#/definitions/" + aliases[target] + pointer
            else:
                result[key] = remap(item, origin)
        return result

    documents = {aliases[url]: remap({k: v for k, v in read(SCHEMAS / path).items() if k not in ("$schema", "$id")}, url) for url, path in index.items()}
    bundles = {}
    for url, alias in aliases.items():
        path = SCHEMAS / "bundled" / (alias + ".json")
        write(path, {"$schema": "http://json-schema.org/draft-07/schema#", "$ref": "#/definitions/" + alias,
                     "definitions": documents})
        bundles[url] = str(path)
    return bundles


def validate_schemas(paths):
    bundles = bundle_schemas()
    cases = [{"document": str(path), "schema": bundles[read(path)["$schema"]]} for path in paths]
    receipt_path = ART / "pbir_schema_validation_cases.json"
    write(receipt_path, cases)
    command = (
        "$ErrorActionPreference='Stop'; "
        "$cases=Get-Content -Raw -LiteralPath $env:BEI_PBIR_SCHEMA_CASES | ConvertFrom-Json; "
        "foreach($c in $cases){"
        "if(!(Test-Json -Json (Get-Content -Raw -LiteralPath $c.document) -SchemaFile $c.schema)){"
        "throw ('Schema validation failed: ' + $c.document)}}; "
        "Write-Output ('PBIR schema documents passed: ' + $cases.Count)"
    )
    shell = shutil.which("pwsh")
    require(shell, "PowerShell 7 Test-Json is needed for official schema validation")
    subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command", command], check=True,
                   env={**os.environ, "BEI_PBIR_SCHEMA_CASES": str(receipt_path)})


def visit(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from visit(item)
    elif isinstance(value, list):
        for item in value:
            yield from visit(item)


def verify_filter(spec, expected_field):
    require(spec["Version"] == 2 and len(spec["From"]) == len(spec["Where"]) == 1, "Invalid filter definition")
    source = spec["From"][0]
    condition = spec["Where"][0]["Condition"]
    scope = condition.get("In") or condition["Not"]["Expression"]["In"]
    current = dict(scope["Expressions"][0]["Column"])
    require(current["Expression"]["SourceRef"] == {"Source": source["Name"]}, "Invalid filter alias")
    current["Expression"] = {"SourceRef": {"Entity": source["Entity"]}}
    require({"Column": current} == expected_field, "Filter field does not match its semantic expression")
    require(all(len(row) == 1 and "Literal" in row[0] for row in scope["Values"]), "Invalid filter literals")


def verify_report(root, bindings):
    definition = root / "definition"
    pages = read(definition / "pages/pages.json")
    expected_pages = pages["pageOrder"]
    require(len(set(expected_pages)) == len(PAGE_NAMES) and pages["activePageName"] in expected_pages,
            "Unexpected page order or opening page")
    require({p.name for p in (definition / "pages").iterdir() if p.is_dir()} == set(expected_pages),
            "Unexpected report page folders")
    theme_record = read(definition / "report.json")
    custom = theme_record["themeCollection"]["customTheme"]
    registered = [item for package in theme_record["resourcePackages"] if package["type"] == custom["type"]
                  for item in package["items"] if item["type"] == "CustomTheme"]
    require(registered == [{"name": custom["name"], "path": THEME_PATH.name, "type": "CustomTheme"}]
            and read(root / THEME_PATH) == read(THEME), "Custom report theme differs from the approved theme")
    counts = {}
    bound = set()
    observed_expected = {"Paired Observed Electricity kWh", "Expected Electricity kWh"}
    paired_chart_found = False
    filter_count = 0
    for page_id, page_name in zip(expected_pages, PAGE_NAMES, strict=True):
        folder = definition / "pages" / page_id
        page = read(folder / "page.json")
        require(page["name"] == page_id and page["displayName"] == page_name, "Page metadata mismatch")
        visuals = []
        for path in sorted(folder.glob("visuals/*/visual.json")):
            visual = read(path)
            require(visual["name"] == path.parent.name, "Visual path mismatch")
            visuals.append(visual)
        ids = {v["name"] for v in visuals}
        require(len(ids) == len(visuals), "Duplicate visual names")
        destinations = set()
        prior = []
        for v in visuals:
            p = v["position"]
            x, y, w, h = (p[key] for key in ("x", "y", "width", "height"))
            require(x >= 0 and y >= 0 and w > 0 and h > 0 and x + w <= page["width"] and y + h <= page["height"],
                    f"Out-of-bounds visual on {page_name}")
            require(not any(x < x0 + w0 - 1e-6 and x0 < x + w - 1e-6 and y < y0 + h0 - 1e-6 and y0 < y + h - 1e-6
                            for x0, y0, w0, h0 in prior), f"Overlapping visuals on {page_name}")
            prior.append((x, y, w, h))
            container = v["visual"]
            queried = container.get("query", {})
            projections = [p for item in queried.get("queryState", {}).values() for p in item["projections"]]
            for sort_record in queried.get("sortDefinition", {}).get("sort", []):
                require(sort_record["field"] in [p["field"] for p in projections], "Sort field is absent from the visual")
            nav = container["visualContainerObjects"].get("visualLink", [])
            if nav:
                require(container["visualType"] == "actionButton", "Page navigation requires a native button")
                for item in nav:
                    link = item["properties"]
                    require(link["type"] == literal("PageNavigation"), "Unexpected navigation action")
                    destinations.add(link["navigationSection"]["expr"]["Literal"]["Value"].strip("'"))
            for item in visit(v):
                for kind in ("Column", "Measure"):
                    if kind not in item:
                        continue
                    definition_field = item[kind]
                    ref = definition_field["Expression"]["SourceRef"]
                    if "Entity" in ref:
                        table, name = ref["Entity"], definition_field["Property"]
                        require(name in bindings.get(table, {}).get(kind, set()), "Unknown TMDL field binding")
                        if kind == "Measure":
                            bound.add(name)
            for filter_record in v.get("filterConfig", {}).get("filters", []):
                verify_filter(filter_record["filter"], filter_record["field"])
                filter_count += 1
            if container["visualType"] == "slicer":
                for item in container.get("objects", {}).get("general", []):
                    if "filter" in item["properties"]:
                        verify_filter(item["properties"]["filter"]["filter"], projections[0]["field"])
                        filter_count += 1
            if container["visualType"] == "lineChart" and observed_expected == {
                p["field"].get("Measure", {}).get("Property") for p in queried["queryState"]["Y"]["projections"]
            }:
                paired_chart_found = True
        require(destinations == set(expected_pages), "Page navigation does not cover all report pages")
        for change in page.get("visualInteractions", []):
            require({change["source"], change["target"]} <= ids, "Invalid visual interaction endpoint")
        counts[page_name] = {"visuals": len(visuals), "data_bound": sum("query" in v["visual"] for v in visuals)}
    kpis = {"Observed Electricity kWh", "Electricity EUI kWh per m2", "Complete Coincident Peak kW",
            "Cooling Thermal kWh", "Expected Electricity kWh", "Potential Excess Electricity kWh",
            "Anomaly Rate", "Hypothetical Excess Cost USD", "Investigation Priority"}
    require(kpis <= bound and paired_chart_found, "Missing KPI or comparable paired trend")
    return counts, filter_count


def backup_report(backup):
    with ZipFile(backup / "project.zip") as archive:
        return {name.split("/", 1)[1]: archive.read(name) for name in archive.namelist()
                if name.startswith(REPORT.name + "/") and not name.endswith("/")}


def stage_report(destination, backup):
    require(not destination.exists(), "Staging directory already exists")
    original = backup_report(backup)
    pages = json.loads(original["definition/pages/pages.json"].decode("utf-8-sig"))
    require(len(pages["pageOrder"]) == 1, "Expected exactly one blank source report page")
    page_id = pages["pageOrder"][0]
    original_page = f"definition/pages/{page_id}/page.json"
    baseline_page = json.loads(original[original_page].decode("utf-8-sig"))
    require(baseline_page["displayName"] == "Page 1"
            and not any(name.startswith(f"definition/pages/{page_id}/visuals/") for name in original),
            "Source report already contains authored work")
    stage_definition = destination / "definition"
    page_ids = [page_id, *(stable("building-energy-intelligence", name) for name in PAGE_NAMES[1:])]
    pages.update(pageOrder=page_ids, activePageName=page_id)
    write(stage_definition / "pages/pages.json", pages)
    (stage_definition / "version.json").write_bytes(original["definition/version.json"])
    page_schema = baseline_page["$schema"]
    subtitles = (
        "Portfolio indicators for the locked education cohort · select year, building, nominal hour and hypothetical tariff",
        "Compare electrical performance and thermal cooling on separate scales · meter-only coverage remains visible",
        "Paired nominal observations and retrospective expected electricity · frozen validation and holdout evidence",
        "Review research-level deviation signals · select date, building, nominal hour and hypothetical tariff",
        "Research scope, coverage and interpretation for two years of nominal hourly building observations",
    )
    exports = ROOT / "data/processed/batch04"
    builders = (executive, lambda p: energy(p, exports), modeling, anomalies, methodology)
    for index, builder in enumerate(builders):
        page = Page(destination, page_ids, index, page_schema, subtitles[index])
        builder(page)
        page.save()
    report = json.loads(original["definition/report.json"].decode("utf-8-sig"))
    custom_theme = {"name": THEME_PATH.name, "type": "RegisteredResources",
                    "reportVersionAtImport": report["themeCollection"]["baseTheme"]["reportVersionAtImport"]}
    require("customTheme" not in report["themeCollection"], "A pre-existing custom report theme needs review")
    require(not any(package["type"] == "RegisteredResources" for package in report["resourcePackages"]),
            "A pre-existing registered package needs review")
    report["themeCollection"]["customTheme"] = custom_theme
    report["resourcePackages"].append({
        "name": "RegisteredResources", "type": "RegisteredResources",
        "items": [{"name": THEME_PATH.name, "path": THEME_PATH.name, "type": "CustomTheme"}],
    })
    report["settings"]["exportDataMode"] = "None"
    write(stage_definition / "report.json", report)
    (destination / THEME_PATH).parent.mkdir(parents=True)
    shutil.copyfile(THEME, destination / THEME_PATH)



# Display-only refinements for the owner-tested report.
DEEP, PRIMARY, THERMAL, EXPECTED = "#003B70", "#0072CE", "#00A9CE", "#00A878"
INK, SECONDARY, HAIRLINE, CANVAS = "#24364B", "#52667B", "#DCE5EF", "#F3F6FA"
SOFT_BLUE, SOFT_AMBER, DARK_AMBER = "#EAF3FB", "#FFF5E6", "#92400E"
EXPLICIT_FORMATS = {
    "month_start": "MMM yy", "date": "MMM d, yy", "Anomaly Rate": "0.00%",
    "WAPE": "0.00%", "Model Coverage": "0.00%", "Top One Percent Squared Error Share": "0.00%",
    "leading_building_squared_error_share": "0.00%", "Hypothetical Excess Cost USD": "$#,##0.00",
    "Episode Hypothetical Cost USD": "$#,##0.00", "Investigation Priority": "#,##0",
    "Electricity EUI kWh per m2": "#,##0.00", "max_absolute_error_kwh": "#,##0.00",
    "MAE kWh": "#,##0.00", "RMSE kWh": "#,##0.00",
}


def columns(items, y, height, left=36, width=1528, gap=16):
    step, remainder = divmod(width - (len(items) - 1) * gap, len(items))
    return {key: (left + n * (step + gap), y, step + (remainder if n == len(items) - 1 else 0), height)
            for n, key in enumerate(items)}


def page_grid(page, ids):
    base = {"identity": (36, 12, 1528, 76), "scope": (36, 145, 1528, 33)}
    base.update(columns(["nav-" + page_id for page_id in ids], 93, 43))
    filters = ("time", "building", "hour", "tariff")
    halves = lambda a, b, y, h: columns((a, b), y, h)
    if page == PAGE_NAMES[0]:
        return base | columns(filters, 184, 76) | columns(
            ("kpi-0", "kpi-1", "kpi-2", "kpi-3"), 273, 111) | columns(
            ("kpi-4", "kpi-5", "kpi-6"), 396, 98) | halves("monthly-electric", "monthly-thermal", 506, 176) | {
            "building-excess": (36, 694, 468, 154), "priorities": (520, 694, 1044, 154),
            "footer": (36, 854, 1528, 34)}
    if page == PAGE_NAMES[1]:
        return base | columns(filters[:3], 184, 76, width=813) | columns(
            ("peak", "hours"), 184, 102, left=865, width=699) | halves(
            "building-electric", "monthly", 298, 174) | halves("building-eui", "hourly", 484, 174) | halves(
            "cooling", "temperature", 670, 172) | {"footer": (36, 851, 1528, 35)}
    if page == PAGE_NAMES[2]:
        return base | columns(filters[:3], 184, 76, width=974) | {"expected": (1026, 184, 538, 102)} | halves(
            "paired", "residual", 298, 244) | halves("metrics-fold", "tail-fold", 553, 76) | halves(
            "metrics", "tail", 641, 168) | {"footer": (36, 819, 1528, 68)}
    if page == PAGE_NAMES[3]:
        return base | columns(filters, 184, 76) | columns(
            ("kpi-0", "kpi-1", "kpi-2", "kpi-3"), 273, 103) | halves(
            "starts", "concentration", 388, 201) | {
            "episodes": (36, 601, 1528, 246), "footer": (36, 854, 1528, 36)}
    return base | halves("source", "alignment-warning", 184, 86) | {
        "coverage": (36, 282, 1528, 144)} | halves("folds", "units", 438, 133) | halves(
        "dst", "evidence", 583, 133) | halves("interpret", "rights", 728, 133)


TITLES = {
    "monthly-electric": "Monthly electricity (kWh)", "monthly-thermal": "Monthly cooling (thermal kWh)",
    "building-excess": "Hourly excess by building", "priorities": "Investigation priorities · episode starts",
    "building-electric": "Electricity by building (kWh)", "building-eui": "Electricity EUI (kWh/m²)",
    "monthly": "Monthly electricity (kWh)", "hourly": "Electricity by nominal hour (kWh)",
    "cooling": "Monthly cooling (thermal kWh)", "temperature": "Temperature vs electricity · 1–7 Feb 2016",
    "paired": "Paired observed and expected electricity (kWh)", "residual": "Mean residual by nominal hour (kWh)",
    "metrics": "Frozen model scores · common population", "tail": "Extreme errors · common population",
    "starts": "Episodes by nominal start date", "concentration": "Hourly excess by building (kWh)",
    "episodes": "Investigation queue · full episodes starting in scope",
    "coverage": "Observed and paired coverage by year (building-hours)",
}
CARD_LABELS = {
    PAGE_NAMES[0]: (
        ("Observed electricity (kWh)", PRIMARY), ("Electricity EUI (kWh/m²)", DEEP),
        ("Complete coincident peak (kW)", DEEP), ("Cooling energy (thermal kWh)", DEEP),
        ("Potential excess (kWh)", DARK_AMBER), ("Anomaly rate", DARK_AMBER),
        ("Hypothetical hourly cost (USD)", DARK_AMBER)),
    PAGE_NAMES[3]: (
        ("Positive episode starts", DARK_AMBER), ("Negative episode starts", INK),
        ("Anomaly rate · hourly", DARK_AMBER), ("Hypothetical hourly cost (USD)", DARK_AMBER)),
}
CARD_LABELS[PAGE_NAMES[1]] = {"peak": ("Complete coincident peak (kW)", DEEP),
                             "hours": ("Complete site-hours", INK)}
CARD_LABELS[PAGE_NAMES[2]] = {"expected": ("Expected electricity · paired hours (kWh)", DEEP)}
EPISODE_LABELS = ("Priority", "Episode key", "Building", "Start (nominal)", "End (nominal)", "Sign",
                  "Hours", "Excess (kWh)", "Hypothetical USD")
TABLE_LAYOUT = {
    "building-excess": (("Building", "Excess (kWh)", "Hypothetical USD"), (147, 130, 145)),
    "priorities": (EPISODE_LABELS, (67, 174, 91, 139, 139, 72, 55, 98, 140)),
    "episodes": (EPISODE_LABELS, (82, 279, 152, 169, 169, 95, 78, 178, 220)),
    "metrics": (("Model", "Paired rows", "MAE (kWh)", "RMSE (kWh)", "WAPE", "Coverage"), (193, 107, 107, 112, 89, 107)),
    "tail": (("Model", "Max abs. error (kWh)", "Largest 1% share", "Leading building share"), (200, 171, 156, 181)),
    "coverage": (("Year", "Nominal hours", "Electricity observed", "Cooling observed", "Evaluable hours", "Flagged hours"),
                 (118, 232, 257, 257, 256, 256)),
}
SCOPE_COPY = (
    "Locked education portfolio · year, building, nominal hour and tariff filters",
    "Electrical and thermal energy use separate scales. Peak demand uses complete coincident hours.",
    "Compare paired nominal-hour electricity and review frozen model evidence by period.",
    "Screen deviations for investigation using nominal time and hypothetical tariffs.",
    "Source coverage, analytical conventions and limits of interpretation.",
)
METHOD_COPY = {
    "source": ("Pinned source and locked cohort",
               "BDG2 revision 9b97ccbe90096aff42ed4fd6493bf7ae692d7118\n20 buildings in the Bull / Education cohort"),
    "alignment-warning": ("Physical time alignment is unverified",
                          "Weather is joined by exact site and nominal hour label."),
    "folds": ("Chronological folds and missingness",
              "Training: Jan–Sep 2016 · Validation: Oct–Dec 2016 · Holdout: 2017.\n"
              "Zero is an observation. Missing readings remain blank.\n"
              "Expected energy and anomaly flags are absent from training hours."),
    "units": ("Units and floor area",
              "Electricity is measured in kWh. Cooling uses thermal kWh.\n"
              "Peak is the highest complete coincident hourly-average kW.\n"
              "Electricity EUI uses provisional reported floor area."),
    "dst": ("Nominal time and daylight saving",
            "Source hour labels retain their original clock representation.\n"
            "Potential DST transition labels are excluded from weather-sensitive evaluation.\n"
            "Meter interval boundaries and weather sampling conventions remain unresolved."),
    "evidence": ("Frozen model evidence and extremes",
                 "Ridge trailed the references on holdout MAE and WAPE.\n"
                 "Extreme readings were retained and dominate squared errors.\n"
                 "See the model page for frozen errors and the largest 1% share."),
    "interpret": ("Interpretation and tariff limits",
                  "Anomaly episodes are research-level investigation candidates.\n"
                  "Potential excess is estimated. Confirmed waste requires independent evidence.\n"
                  "Tariffs are hypothetical. Costs do not represent bills or guaranteed savings."),
    "rights": ("Data governance",
               "Redistribution rights remain unresolved. Keep the report and source-derived evidence local.\n"
               "This independent research project uses the frozen cohort and policies recorded in HANDOFF.md."),
}
FOOTER_COPY = {
    PAGE_NAMES[0]: "EUI uses provisional reported area. Potential excess warrants investigation. Costs use a hypothetical tariff.",
    PAGE_NAMES[1]: "The fixed scatter uses paired observations for one building and is independent of the page slicers. Physical time alignment is unverified.",
    PAGE_NAMES[2]: "Residual = observed − expected. Extreme observed readings are retained and can compress the chart at broad scope.\n"
                   "Ridge did not improve holdout MAE or WAPE. Use the separate partition slicers to review frozen common-population scores.",
    PAGE_NAMES[3]: "Hourly totals follow selected hours. A qualifying episode includes its full duration and cost when its start falls in scope.",
}


def fmt_props(**entries):
    return {key: literal(value) for key, value in entries.items()}


def obj(properties, selector=None):
    return {"properties": properties} if selector is None else {"properties": properties, "selector": selector}


def set_display(container, key, **properties):
    target = container.setdefault("visualContainerObjects", {}).setdefault(key, [obj({})])
    target[0]["properties"].update(properties)


def text_runs(text, size, color, bold=False):
    formatting = {"fontFamily": "Segoe UI", "fontSize": f"{size}pt", "color": color}
    if bold:
        formatting["fontWeight"] = "bold"
    return [{"textRuns": [{"value": line, "textStyle": formatting}]} for line in text.split("\n")]


def refine_text(container, key, page_index):
    page = PAGE_NAMES[page_index]
    background = CANVAS if key in {"identity", "scope", "footer"} else WHITE
    color = DARK_AMBER if key == "alignment-warning" else DEEP
    if key == "identity":
        paragraphs = text_runs("Building Energy Intelligence", 12, SECONDARY, True)
        paragraphs += text_runs(PAGE_NAMES[page_index], 23, DEEP, True)
    elif key == "scope":
        paragraphs = text_runs(SCOPE_COPY[page_index], 12, SECONDARY)
    elif key == "footer":
        paragraphs = text_runs(FOOTER_COPY[page], 11, SECONDARY)
    else:
        heading, text = METHOD_COPY[key]
        paragraphs = text_runs(heading, 15, color, True) + text_runs(text, 12, INK)
        if key == "alignment-warning":
            background = SOFT_AMBER
    objects = container["objects"]
    objects["general"][0]["properties"]["paragraphs"] = paragraphs
    panel = key in METHOD_COPY
    set_display(container, "title", show=literal(False))
    set_display(container, "background", show=literal(panel), color=fill(background), transparency=literal(0.0))
    set_display(container, "border", show=literal(panel), color=fill(HAIRLINE), radius=literal(5.0))
    pad = 12 if panel else 3
    set_display(container, "padding", **fmt_props(top=pad, bottom=pad, left=pad, right=pad))


def refine_button(container, selected):
    default = {"id": "default"}
    hover = {"id": "hover"}
    main_fill = DEEP if selected else WHITE
    text_color = WHITE if selected else DEEP
    container["objects"].update({
        "icon": [obj(fmt_props(show=False)), obj(fmt_props(placement="left"), default)],
        "text": [obj(fmt_props(show=True)),
                 obj(fmt_props(fontFamily="Segoe UI", fontSize=12.0, bold=selected, horizontalAlignment="center")
                     | {"text": container["objects"]["text"][1]["properties"]["text"], "fontColor": fill(text_color)}, default),
                 obj({"fontColor": fill(WHITE if selected else DEEP)}, hover)],
        "fill": [obj(fmt_props(show=True)),
                 obj({"fillColor": fill(main_fill), "transparency": literal(0.0)}, default),
                 obj({"fillColor": fill(DEEP if selected else SOFT_BLUE), "transparency": literal(0.0)}, hover)],
        "outline": [obj(fmt_props(show=not selected)), obj({"lineColor": fill(HAIRLINE), "weight": literal(1.0)}, default)],
    })


def projected_items(container, role):
    return container.get("query", {}).get("queryState", {}).get(role, {}).get("projections", [])


def field_name(projection_record):
    node = projection_record["field"]
    if "Aggregation" in node:
        node = node["Aggregation"]["Expression"]
    return next(iter(node.values()))["Property"]


def refine_card(container, page, key):
    labels = CARD_LABELS[page]
    label, color = labels[int(key[4:])] if isinstance(labels, tuple) else labels[key]
    highlight = page == PAGE_NAMES[0]
    emphasis = highlight and key in {"kpi-0", "kpi-1", "kpi-2", "kpi-3"}
    set_display(container, "title", **(fmt_props(text=label, fontSize=12.0, titleWrap=False) | {"fontColor": fill(INK)}))
    set_display(container, "padding", **fmt_props(top=4, bottom=4, left=14, right=14))
    binding = projected_items(container, "Data")[0]
    name = field_name(binding)
    number = EXPLICIT_FORMATS.get(name, "#,##0" if name.endswith("Site Hours") else "#,##0.00")
    selector = {"id": "default"}
    amount_needs_more_width = name in {"Observed Electricity kWh", "Cooling Thermal kWh"}
    size = 30.0 if emphasis and amount_needs_more_width else 32.0 if emphasis else 28.0 if highlight else 25.0
    value = fmt_props(fontFamily="Segoe UI", fontSize=size,
                      bold=True, textWrap=False, horizontalAlignment="left", verticalAlignment="middle",
                      labelDisplayUnits=1.0, customFormatString=number) | {"fontColor": fill(color)}
    container.setdefault("objects", {}).update({
        "value": [obj(value), obj(value, selector)],
        "label": [obj(fmt_props(show=False)), obj(fmt_props(show=False), selector)],
        "cardCalloutArea": [obj(fmt_props(paddingUniform=3.0))],
    })
    if emphasis:
        set_display(container, "border", color=fill("#C3D8EC"))


def refine_chart(container, key):
    chart_type = container["visualType"]
    objects = container.setdefault("objects", {})
    roles = container["query"]["queryState"]
    axes = fmt_props(showAxisTitle=False, fontFamily="Segoe UI", fontSize=10.0) | {"labelColor": fill(SECONDARY)}
    objects["categoryAxis"] = [obj(axes.copy())]
    objects["valueAxis"] = [obj(axes | {"gridlineColor": fill(HAIRLINE)})]
    if key == "temperature":
        objects["categoryAxis"][0]["properties"].update(fmt_props(showAxisTitle=True, titleText="Temperature (°C)"))
        objects["valueAxis"][0]["properties"].update(fmt_props(showAxisTitle=True, titleText="Electricity (kWh)"))
    series = roles["Y"]["projections"]
    colors = (
        (PRIMARY, EXPECTED) if key == "paired" else
        (AMBER, SECONDARY) if key == "starts" else
        (AMBER,) if key == "concentration" else
        (THERMAL,) if key in {"monthly-thermal", "cooling"} else (PRIMARY,)
    )
    objects["dataPoint"] = [obj({"fill": fill(colors[0])})] + [
        obj({"fill": fill(color)}, {"metadata": series_item["queryRef"]})
        for series_item, color in zip(series, colors, strict=True)]
    if chart_type == "lineChart":
        objects["markers"] = [obj(fmt_props(show=False))]
        line = fmt_props(strokeWidth=1.4 if key == "residual" else 2.4, showMarker=False, showMarkerByDefault=False)
        objects["lineStyles"] = [obj(line)] + [
            obj(line | {"strokeColor": fill(color)}, {"metadata": series_item["queryRef"]})
            for series_item, color in zip(series, colors, strict=True)]
    if key == "paired":
        for projection_record, label in zip(series, ("Observed · paired", "Expected"), strict=True):
            projection_record["displayName"] = label
    if key in {"paired", "starts"}:
        objects["legend"] = [obj(fmt_props(show=True, position="Top", showTitle=False, fontSize=11.0,
                                          fontFamily="Segoe UI") | {"labelColor": fill(INK)})]
    for role in roles.values():
        for projection_record in role["projections"]:
            name = field_name(projection_record)
            if name in EXPLICIT_FORMATS:
                projection_record["format"] = EXPLICIT_FORMATS[name]
    set_display(container, "padding", **fmt_props(top=6, bottom=6, left=8, right=8))


def refine_table(container, key, width):
    fields = projected_items(container, "Values")
    names, widths = TABLE_LAYOUT[key]
    require(sum(widths) <= width - 20, "Table column budget leaves no gutter")
    cell_styles = []
    column_widths = []
    for projection_record, label, pixels in zip(fields, names, widths, strict=True):
        name = field_name(projection_record)
        projection_record["displayName"] = label
        selector = {"metadata": projection_record["queryRef"]}
        column_widths.append(obj(fmt_props(value=float(pixels)), selector))
        if name in EXPLICIT_FORMATS:
            projection_record["format"] = EXPLICIT_FORMATS[name]
        elif name.endswith(("Hours", "kWh")) or name in {"rows", "hours", "potential_excess_kwh"}:
            projection_record["format"] = "#,##0.00" if name.endswith("kWh") or name == "potential_excess_kwh" else "#,##0"
        if name == "sign":
            comparison = {"Comparison": {"ComparisonKind": 0, "Left": field(EP, "sign"),
                                         "Right": {"Literal": {"Value": literal_value("positive")}}}}
            warning = {"Conditional": {"Cases": [{"Condition": comparison, "Value": {"Literal": {
                "Value": literal_value(DARK_AMBER)}}}], "DefaultValue": {"Literal": {"Value": literal_value(INK)}}}}
            cell_styles.append(obj({"fontColor": {"solid": {"color": {"expr": warning}}}},
                                   selector | {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}))
    container.setdefault("objects", {}).update({
        "columnHeaders": [obj(fmt_props(fontSize=10.0, fontFamily="Segoe UI", bold=True, wordWrap=True,
                                        autoSizeColumnWidth=False) | {"backColor": fill(SOFT_BLUE),
                                                                      "fontColor": fill(DEEP)})],
        "values": [obj(fmt_props(fontSize=10.0, fontFamily="Segoe UI", wordWrap=key in {"episodes", "priorities"})
                       | {"fontColorPrimary": fill(INK), "fontColorSecondary": fill(INK),
                          "backColorPrimary": fill(WHITE), "backColorSecondary": fill("#F7F9FC")}), *cell_styles],
        "grid": [obj(fmt_props(rowPadding=5, gridVertical=False, gridHorizontal=True)
                     | {"gridHorizontalColor": fill(HAIRLINE)})],
        "columnWidth": column_widths,
    })
    set_display(container, "padding", **fmt_props(left=5, right=5, top=3, bottom=3))


def refine_visual(record, key, page_index, box, active):
    x, y, width, height = box
    record["position"].update(x=x, y=y, width=width, height=height)
    container = record["visual"]
    kind = container["visualType"]
    if kind == "actionButton":
        refine_button(container, selected=key == "nav-" + active)
        return
    set_display(container, "border", color=fill(HAIRLINE), radius=literal(5.0))
    set_display(container, "title", fontColor=fill(DEEP), fontFamily=literal("Segoe UI"), fontSize=literal(13.0))
    if key in TITLES:
        set_display(container, "title", text=literal(TITLES[key]), titleWrap=literal(False))
    if kind == "textbox":
        refine_text(container, key, page_index)
    elif kind == "cardVisual":
        refine_card(container, PAGE_NAMES[page_index], key)
    elif kind == "slicer":
        header = container["objects"]["header"][0]["properties"]
        header.update(fmt_props(fontFamily="Segoe UI", textSize=11.0, bold=True) | {"fontColor": fill(INK)})
        set_display(container, "title", show=literal(False))
    elif kind == "tableEx":
        refine_table(container, key, width)
    else:
        refine_chart(container, key)

def unstyled_query(query):
    result = json.loads(json.dumps(query))
    for state in result.get("queryState", {}).values():
        for projection_record in state.get("projections", []):
            projection_record.pop("displayName", None)
            projection_record.pop("format", None)
    return result


def visual_behavior(visual_record):
    record = {key: value for key, value in visual_record.items() if key not in {"position", "visual"}}
    position = visual_record["position"]
    record["layer_and_tab_order"] = {key: value for key, value in position.items()
                                     if key not in {"x", "y", "width", "height"}}
    visual = visual_record["visual"]
    record["visual"] = {key: value for key, value in visual.items()
                        if key not in {"query", "objects", "visualContainerObjects"}}
    record["query"] = unstyled_query(visual.get("query", {}))
    record["navigation"] = visual.get("visualContainerObjects", {}).get("visualLink")
    if visual["visualType"] == "slicer":
        record["slicer_behavior"] = {key: value for key, value in visual["objects"].items() if key != "header"}
    return record


def verify_refinement(root, backup, *, expect_all_changed=True):
    original = {name: content for name, content in backup_report(backup).items()
                if name.startswith("definition/") and name.endswith(".json")}
    current = {path.relative_to(root).as_posix(): path for path in (root / "definition").rglob("*.json")}
    require(set(current) == set(original), "Refinement changed the report document inventory")
    visuals = 0
    changed = 0
    for name, path in current.items():
        if path.name == "visual.json":
            old, new = json.loads(original[name]), read(path)
            require(visual_behavior(old) == visual_behavior(new), "Refinement changed a visual's behavior")
            visuals += 1
            changed += old != new
        else:
            require(original[name] == path.read_bytes(), "Refinement changed report or page metadata")
    if expect_all_changed:
        require(changed == visuals, "Some existing visuals were not refined")
    return {"visual_behavior_matches": visuals, "visual_definitions_refined": changed,
            "navigation_and_page_metadata_unchanged": True, "slicer_defaults_and_interactions_unchanged": True}


def verify_model_cache(backup):
    expected = read(backup / "semantic-all-sha256.json")
    actual = {path.relative_to(MODEL).as_posix(): digest(path) for path in MODEL.rglob("*") if path.is_file()}
    require(expected == actual, "A semantic model or local cache file changed")
    return len(actual)


def stage_refinement(destination, backup):
    require(not destination.exists(), "Staging directory already exists")
    original = backup_report(backup)
    order = json.loads(original["definition/pages/pages.json"])["pageOrder"]
    require(len(order) == len(PAGE_NAMES), "Refinement requires the existing five-page report")
    for name, contents in original.items():
        if name.startswith("definition/") and name.endswith(".json"):
            path = destination / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(contents)
    for index, (page_id, page_name) in enumerate(zip(order, PAGE_NAMES, strict=True)):
        folder = destination / "definition/pages" / page_id
        base_page = read(folder / "page.json")
        require(base_page["displayName"] == page_name and (base_page["width"], base_page["height"]) == (WIDTH, HEIGHT),
                "Unexpected report page or canvas")
        grid = page_grid(page_name, order)
        paths = {path.parent.name: path for path in folder.glob("visuals/*/visual.json")}
        require(set(paths) == {stable(page_id, key) for key in grid}, "The existing visual inventory changed")
        for key, box in grid.items():
            path = paths[stable(page_id, key)]
            record = read(path)
            refine_visual(record, key, index, box, page_id)
            write(path, record)
    (destination / THEME_PATH).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(THEME, destination / THEME_PATH)




# Final polish overlays the reviewed Desktop snapshot and retains its precise positions.
FINAL_POLISH = {
    PAGE_NAMES[0]: ("monthly-electric", "monthly-thermal", "building-excess", "priorities"),
    PAGE_NAMES[1]: ("hourly", "temperature"),
    PAGE_NAMES[2]: ("scope", "expected", "residual", "metrics", "tail"),
    PAGE_NAMES[3]: ("episodes",),
    PAGE_NAMES[4]: ("source", "alignment-warning", "folds", "units", "dst", "evidence", "interpret", "rights"),
}
PRESERVED_MODEL_LAYOUT = ("paired", "residual", "metrics-fold", "tail-fold", "metrics", "tail")


def polish_table(container, key):
    objects = container["objects"]
    objects["values"][0]["properties"].update(fmt_props(wordWrap=False, fontSize=10.5))
    objects["columnHeaders"][0]["properties"].update(fmt_props(wordWrap=False, fontSize=10.5))
    objects["grid"][0]["properties"]["rowPadding"] = literal(2)
    if key in {"metrics", "tail"}:
        objects.setdefault("general", [obj({})])[0]["properties"]["totals"] = literal(False)
        return
    if key == "building-excess":
        widths = (171, 110, 145)
        labels = ("Building", "Excess (kWh)", "Hypothetical USD")
    elif key == "priorities":
        widths = (62, 254, 139, 131, 131, 62, 50, 89, 103)
        labels = ("Priority", "Episode ID", "Building", "Start (nominal)", "End (nominal)", "Sign",
                  "Hours", "Excess (kWh)", "Hyp. USD")
    else:
        widths = (76, 381, 168, 149, 149, 74, 65, 153, 245)
        labels = ("Priority", "Full episode ID", "Building", "Start (nominal)", "End (nominal)", "Sign",
                  "Hours", "Excess (kWh)", "Hypothetical USD")
    fields = projected_items(container, "Values")
    widths_with_fields = zip(fields, widths, labels, strict=True)
    objects["columnWidth"] = []
    for item, width, label in widths_with_fields:
        item["displayName"] = label
        objects["columnWidth"].append(obj(fmt_props(value=float(width)), {"metadata": item["queryRef"]}))


def polish_axis(container, key):
    objects = container["objects"]
    category = objects["categoryAxis"][0]["properties"]
    category.update(fmt_props(fontSize=10.0, fontFamily="Segoe UI", showAxisTitle=True,
                              titleFontSize=10.0, titleFontFamily="Segoe UI", titleBold=False)
                    | {"titleColor": fill(INK), "labelColor": fill(INK)})
    title = {"hourly": "Nominal hour (HH:mm)", "residual": "Nominal timestamp (source label)",
             "temperature": "Air temperature (°C)"}
    category["titleText"] = literal(title[key])
    if key == "residual":
        # Power BI handles collision avoidance for the original text labels.
        # Supplying labelled hourly categories preserves selection and tooltips.
        category.update(fmt_props(fontSize=9.0, maxMarginFactor=0.24))
    if key == "temperature":
        objects["valueAxis"][0]["properties"].update(
            fmt_props(showAxisTitle=True, titleText="Observed electricity (kWh)", titleFontSize=10.0,
                      titleFontFamily="Segoe UI") | {"titleColor": fill(INK), "labelColor": fill(INK)})
        set_display(container, "title", text=literal("Paired temperature and electricity · 1–7 Feb 2016"))


def polish_method_panel(container, key):
    heading, prose = METHOD_COPY[key]
    color = DARK_AMBER if key == "alignment-warning" else DEEP
    paragraphs = text_runs(heading, 14, color, True) + text_runs(prose, 11, INK)
    container["objects"]["general"][0]["properties"]["paragraphs"] = paragraphs
    set_display(container, "padding", **fmt_props(top=4, bottom=4, left=12, right=12))


def polish_visual(record, key, page):
    container = record["visual"]
    position = record["position"]
    if key in {"monthly-electric", "monthly-thermal"}:
        position["height"] -= 12
    elif key in {"building-excess", "priorities"}:
        position.update(y=position["y"] - 12, height=position["height"] + 12)
        polish_table(container, key)
    elif key in {"hourly", "temperature", "residual"}:
        polish_axis(container, key)
    elif key == "scope":
        position["width"] = 974
    elif key == "expected":
        position.update(y=165, height=100)
    elif key in {"metrics", "tail", "episodes"}:
        polish_table(container, key)
    elif page == PAGE_NAMES[4]:
        if key in {"folds", "units"}:
            position.update(y=position["y"] + 11, height=position["height"] - 11)
        polish_method_panel(container, key)


def final_polish_locations(report):
    orders = read(report / "definition/pages/pages.json")["pageOrder"]
    require(len(orders) == len(PAGE_NAMES), "Final polish requires the owner-reviewed five-page report")
    paths = {}
    for page, page_id in zip(PAGE_NAMES, orders, strict=True):
        page_folder = Path("definition/pages") / page_id
        require(read(report / page_folder / "page.json")["displayName"] == page, "Unexpected saved page order")
        paths[page] = {key: page_folder / "visuals" / stable(page_id, key) / "visual.json"
                       for key in FINAL_POLISH[page]}
        if page == PAGE_NAMES[2]:
            model_positions = {key: page_folder / "visuals" / stable(page_id, key) / "visual.json"
                               for key in PRESERVED_MODEL_LAYOUT}
    return paths, model_positions


def stage_final_polish(destination, backup):
    require(not destination.exists(), "Staging directory already exists")
    for name, contents in backup_report(backup).items():
        if (name.startswith("definition/") and name.endswith(".json")) or name == THEME_PATH.as_posix():
            path = destination / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(contents)
    targets, _ = final_polish_locations(destination)
    for page, visuals in targets.items():
        for key, relative in visuals.items():
            path = destination / relative
            record = read(path)
            polish_visual(record, key, page)
            # Keep byte-identical documents for the geometry anchor and any unchanged formatting.
            original = read(path)
            if record != original:
                write(path, record)



def verify_final_polish(report, backup):
    targets, manual_layout = final_polish_locations(report)
    original = backup_report(backup)
    require((report / THEME_PATH).read_bytes() == original[THEME_PATH.as_posix()], "Final polish changed the saved theme")
    changed = {path.relative_to(report).as_posix() for path in (report / "definition").rglob("*.json")
               if path.read_bytes() != original.get(path.relative_to(report).as_posix())}
    allowed = {path.as_posix() for page in targets.values() for path in page.values()}
    require(changed <= allowed, "Final polish modified an unrelated report file")
    for name in allowed:
        require((report / name).is_file(), "A final polish visual is missing")
    for path in manual_layout.values():
        require(json.loads(original[path.as_posix()])["position"] == read(report / path)["position"],
                "A saved manual chart, table, or partition slicer position changed")
    model_targets = targets[PAGE_NAMES[2]]
    kpi = read(report / model_targets["expected"])["position"]
    chart_tops = [read(report / manual_layout[key])["position"]["y"] for key in ("paired", "residual")]
    gap = min(chart_tops) - kpi["y"] - kpi["height"]
    require(gap >= 8, "Expected electricity card has insufficient clearance from chart row")
    for key in ("metrics", "tail"):
        totals = read(report / model_targets[key])["visual"]["objects"]["general"][0]["properties"]["totals"]
        require(totals == literal(False), "An evidence table still shows a total row")
    preserved = verify_refinement(report, backup, expect_all_changed=False)
    return preserved | {"manual_model_positions_preserved": len(manual_layout), "expected_card_gap_px": round(gap, 2),
                        "evidence_totals_hidden": 2}



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path, help="Ignored pre-authoring backup directory")
    parser.add_argument("--stage", type=Path, default=ART / "pbir_staging", help="Ignored candidate report directory")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--final-polish", action="store_true", help="Polish the owner-reviewed saved layout")
    mode.add_argument("--refine-design", action="store_true", help="Restyle the backed-up existing report")
    parser.add_argument("--apply", action="store_true", help="Revalidate and apply pre-staged report to the actual PBIP")
    parser.add_argument("--previous-stage", type=Path, help="Previously applied candidate, if replacing one")
    args = parser.parse_args()
    require(not (args.final_polish and args.previous_stage), "Final polish must apply against its Desktop snapshot")
    require((ART / "Building Energy Intelligence.pbip").is_file(), "Native PBIP project is missing")
    require(args.stage.resolve().is_relative_to(ART.resolve()), "Staging must stay under the ignored Batch 04 directory")
    bindings = verify_model(args.backup / "semantic-sha256.json")
    model_file_count = verify_model_cache(args.backup) if args.refine_design or args.final_polish else None
    if not args.apply:
        if args.final_polish:
            stage_final_polish(args.stage, args.backup)
        elif args.refine_design:
            stage_refinement(args.stage, args.backup)
        else:
            stage_report(args.stage, args.backup)
    refinement = verify_refinement(args.stage, args.backup) if args.refine_design else None
    if args.final_polish:
        refinement = verify_final_polish(args.stage, args.backup)
    paths = sorted((args.stage / "definition").rglob("*.json"))
    require(paths, "Candidate report definition is missing")
    counts, filter_count = verify_report(args.stage, bindings)
    validate_schemas(paths)
    if args.apply:
        subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command",
                        "if (Get-Process -Name PBIDesktop,msmdsrv -ErrorAction SilentlyContinue) { exit 1 }"], check=True)
        previous = backup_report(args.backup)
        if args.previous_stage:
            require(args.previous_stage.resolve().is_relative_to(ART.resolve()), "Previous stage must be local")
            require(args.previous_stage.is_dir(), "Previous stage is missing")
            verify_report(args.previous_stage, bindings)
            if args.refine_design:
                verify_refinement(args.previous_stage, args.backup)
            previous.update({path.relative_to(args.previous_stage).as_posix(): path.read_bytes()
                             for path in args.previous_stage.rglob("*") if path.is_file()})
        require(previous and all((REPORT / name).is_file() and (REPORT / name).read_bytes() == content
                                 for name, content in previous.items()), "Live report differs from the expected checkpoint")
        files = sorted(p.relative_to(args.stage) for p in args.stage.rglob("*") if p.is_file())
        require(all(not (REPORT / path).exists() or path.as_posix() in previous for path in files),
                "Unbacked destination file already exists")
        try:
            for path in files:
                target = REPORT / path
                if target.is_file() and target.read_bytes() == (args.stage / path).read_bytes():
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(args.stage / path, target)
            require(all(digest(REPORT / path) == digest(args.stage / path) for path in files), "Live report checksum mismatch")
            verify_report(REPORT, bindings)
            verify_model(args.backup / "semantic-sha256.json")
            if args.refine_design:
                verify_refinement(REPORT, args.backup)
                verify_model_cache(args.backup)
            elif args.final_polish:
                verify_final_polish(REPORT, args.backup)
                verify_model_cache(args.backup)
        except BaseException:
            for path in files:
                target = REPORT / path
                if path.as_posix() in previous:
                    target.write_bytes(previous[path.as_posix()])
                elif target.is_file():
                    target.unlink()
            raise
    result = {"applied_to_pbip": args.apply, "pages": counts, "schema_documents": len(paths),
              "semantic_model": {"tables": 8, "relationships": 6, "measures": 26, "definitions_unchanged": True},
              "checked_filter_definitions": filter_count, "desktop_rendering_tested": False}
    receipt_name = "pbir_authoring_validation.json"
    if args.refine_design:
        result["refinement"] = refinement | {"unchanged_model_and_cache_files": model_file_count}
        receipt_name = "pbir_visual_refinement_validation.json"
    if args.final_polish:
        result["final_polish"] = refinement | {"unchanged_model_and_cache_files": model_file_count}
        receipt_name = "pbir_final_polish_validation.json"
    write(ART / receipt_name, result)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
