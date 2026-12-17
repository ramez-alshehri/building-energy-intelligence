# Business Requirements

## 1. Business problem

Facility teams have limited time to review building electricity use. They need context for high consumption and a consistent way to prioritize sustained deviations for investigation. This independent portfolio project is not affiliated with Johnson Controls or any other manufacturer.

## 2. Project objectives

- Describe electricity use across comparable buildings, hours, weekdays and seasons.
- Examine associations with weather and separately measured thermal cooling energy.
- Evaluate transparent baselines on later periods and screen for sustained positive deviations.
- Estimate hypothetical electricity cost exposure and support review prioritization.

## 3. Stakeholders and decisions

| Stakeholder | Decision supported |
|---|---|
| Facilities manager | Which building and period should be reviewed first? |
| Energy analyst | Which comparisons and baseline estimates are credible given coverage and context? |
| Operations team | Which flagged periods warrant checking schedules or meter records? |
| Portfolio manager | Where should limited review capacity be allocated across buildings? |

## 4. Business questions

1. How does electricity use vary by building, area, hour, weekday and season?
2. How are outdoor weather conditions associated with electricity and thermal cooling energy?
3. How well do simple baselines estimate electricity consumption on later periods?
4. Which sustained positive deviations merit investigation, and what is their hypothetical electricity cost?

## 5. KPI definitions

All definitions are proposed. Source availability, units, interval semantics and coverage require verification before calculation. Aggregate only valid, non-overlapping intervals and disclose coverage and exclusions.

### Total Electricity Consumption
- Formula: sum of valid electricity interval energy over the selected scope and period.
- Unit: kWh electrical.
- Required data: building, timestamp, electricity meter readings, verified units and interval duration if converting average power.
- Interpretation: measured electricity used in the selected period.
- Limitations: missing intervals reduce observed totals; meter boundaries and duplicate readings must be checked.

### Energy Use Intensity
- Formula: total electricity consumption / verified floor area for the same building scope and reporting period.
- Unit: kWh electrical/m² per reporting period.
- Required data: electricity interval energy, building ID, verified floor area in m² and coverage.
- Interpretation: area-normalized electricity use for comparable periods.
- Limitations: area definitions, occupancy, use and incomplete coverage affect comparability. Portfolio intensity uses total energy divided by total corresponding area, counting each building once.

### Peak Electrical Demand (hourly average)
- Formula: maximum of hourly electricity energy (kWh) / 1 hour across valid complete hours in the selected scope. For a portfolio peak, sum coincident building loads before taking the maximum, using only hours with complete valid readings for all buildings in the selected portfolio.
- Unit: kW electrical.
- Required data: electricity interval energy, timestamps, interval duration and coverage.
- Interpretation: highest observed average electrical power over an hour.
- Limitations: does not capture instantaneous or shorter billing peaks; incomplete hours and time alignment can distort comparisons.

### Cooling Energy Consumption
- Formula: sum of valid chilled-water thermal interval energy after verified conversion.
- Unit: kWh thermal (kWh_th).
- Required data: chilled-water meter readings, units, interval semantics and timestamps.
- Interpretation: measured thermal cooling delivered at the meter boundary.
- Limitations: availability and boundaries are unverified. Thermal energy is separate from electricity and cannot establish equipment efficiency without matched power and cooling measurements.

### Expected Consumption
- Formula: baseline model estimate of electricity interval energy from available predictors, aggregated over matching intervals when needed.
- Unit: kWh electrical per interval or selected period.
- Required data: historical electricity, timestamps, building ID and verified predictors such as weather when available.
- Interpretation: estimated typical consumption conditional on the selected baseline and inputs.
- Limitations: model error and unobserved occupancy matter. Fit preprocessing on training data only. Observed contemporaneous weather supports retrospective estimation; operational forecasting requires inputs available at prediction time.

### Potential Excess Energy
- Formula: sum of max(actual electricity − expected electricity, 0) over valid paired intervals in flagged sustained episodes.
- Unit: kWh electrical.
- Required data: paired actual and expected electricity, timestamps and validation-derived flag rules.
- Interpretation: positive deviation volume associated with periods selected for review.
- Limitations: depends on baseline and thresholds; deviations do not establish waste or confirmed faults. Missing pairs are excluded and reported.

### Anomaly Rate
- Formula: 100 × number of flagged valid paired hourly intervals / number of valid paired hourly intervals.
- Unit: %.
- Required data: paired hourly actual and expected electricity, timestamps, thresholds and sustained-episode rule.
- Interpretation: share of evaluable hours flagged for investigation.
- Limitations: depends on the flag rule and data coverage; undefined with no valid pairs. For multiple buildings, aggregate flagged building-hours over evaluable building-hours. It is not a fault prevalence estimate.

### Potential Excess Cost
- Formula: potential excess electrical energy × hypothetical electricity tariff in currency/kWh; sum interval costs if scenario rates vary.
- Unit: scenario currency.
- Required data: potential excess energy and explicitly labeled hypothetical tariff with currency, units and scenario assumptions.
- Interpretation: illustrative cost exposure of flagged positive deviations.
- Limitations: hypothetical tariffs do not represent verified bills or guaranteed savings; excludes demand charges, taxes and operational feasibility unless separately specified.

### Investigation Priority
- Formula: rank flagged episodes by descending potential excess cost under a common tariff scenario, then duration, then stable building ID and start time for ties.
- Unit: ordinal rank.
- Required data: flagged episodes, duration, scenario cost, building ID and start time.
- Interpretation: transparent proposed ordering for limited review capacity.
- Limitations: ranking is a triage aid and omits operational criticality and safety context. A common positive flat tariff changes costs but not their ranking. Different applicable tariff structures may alter ordering; human review is required.

## 6. Expected business value

The proposed workflow can make comparisons and review queues more consistent, expose uncertainty and help focus investigation resources. Value is prospective and has not been measured.

## 7. Project success criteria

- Deliver reproducible, unit-consistent definitions and documented data quality checks.
- Compare baseline and candidate models on identical chronological holdout rows using MAE, RMSE and WAPE where defined.
- Provide traceable flagged episodes, scenario costs and qualified recommendations.
- Demonstrate consistent totals and filters across analytical outputs and the dashboard. No numerical accuracy or savings target is assumed.

## 8. Assumptions and limitations

- BDG2 and a target cohort of 10–20 comparable non-residential buildings are provisional pending source, license and quality review.
- Confirm meter units, floor area, weather coverage, timestamps, time zones, keys and join cardinality before analysis.
- Define sustained episodes and thresholds using validation data only, then evaluate on held-out periods. Missing data must not be treated as zero.
- Weather associations are not causal. Occupancy, schedules and equipment changes may be unobserved.
- No live monitoring, confirmed fault diagnosis, guaranteed savings or Saudi-specific performance claims are in scope.

## 9. Acceptance criteria

- Owner reviews the business problem, stakeholder decisions, questions, scope and assumptions.
- All nine KPIs specify formula, unit, inputs, interpretation and limitations.
- Electrical and thermal quantities remain separate, and tariff scenarios are labeled hypothetical.
- Data availability and future validation gates are explicit; no results or accuracy targets are invented.
- P01 remains pending review until the owner approves it. Source acquisition requires separate assignment.

